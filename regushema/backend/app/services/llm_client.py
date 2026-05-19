from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from dataclasses import dataclass
from typing import Optional

import structlog

from app.config import settings
from app.services.chunker import Chunk

log = structlog.get_logger()

SYSTEM_PROMPT = (
    "You are a deterministic regulatory compliance auditor. "
    "You evaluate text chunks against specific compliance rules. "
    "You MUST respond in valid JSON only. No markdown, no preamble.\n"
    'Response format: {"violated": bool, "confidence": float (0-1), '
    '"explanation": str, "offending_phrase": str}\n'
    "Be conservative: only flag clear violations with confidence > 0.7.\n"
    "offending_phrase must be an exact substring from the provided text."
)

USER_PROMPT_TEMPLATE = """\
RULE: {rule_name}
RULE DESCRIPTION: {rule_description}
DETECTION CRITERIA: {detection_prompt}
SEVERITY: {severity}
DOCUMENT CONTEXT: {document_context}
TEXT CHUNK (section: {section_label}, page: {page_number}):
---
{chunk_text}
---
Does this chunk violate the rule? Respond in JSON only."""


@dataclass
class EvaluationResult:
    violated: bool
    confidence: float
    explanation: str
    offending_phrase: str


def _cache_key(chunk_text: str, rule_id: str) -> str:
    h = hashlib.sha256(f"{chunk_text}:{rule_id}".encode()).hexdigest()
    return f"eval:{h}"


class LLMClient:
    def __init__(self) -> None:
        self._redis_client: Optional[object] = None

    async def _get_redis(self):  # type: ignore[return]
        if self._redis_client is None:
            import redis.asyncio as aioredis
            self._redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        return self._redis_client

    async def evaluate_chunk(
        self,
        chunk: Chunk,
        rule: "RuleDefinition",  # type: ignore[name-defined]  # noqa: F821
        document_context: str,
    ) -> EvaluationResult:
        cache_key = _cache_key(chunk.text, rule.id)
        try:
            redis = await self._get_redis()
            cached = await redis.get(cache_key)
            if cached:
                data = json.loads(cached)
                return EvaluationResult(**data)
        except Exception as exc:
            log.warning("redis_cache_miss", error=str(exc))

        prompt = USER_PROMPT_TEMPLATE.format(
            rule_name=rule.name,
            rule_description=rule.description,
            detection_prompt=rule.detection_prompt,
            severity=rule.severity,
            document_context=document_context[:500],
            section_label=chunk.section_label,
            page_number=chunk.page_number,
            chunk_text=chunk.text[:3000],
        )

        result = await self._call_with_retry(prompt)

        try:
            redis = await self._get_redis()
            await redis.setex(cache_key, 3600, json.dumps(result.__dict__))
        except Exception as exc:
            log.warning("redis_cache_set_error", error=str(exc))

        return result

    async def _call_with_retry(self, prompt: str, max_retries: int = 3) -> EvaluationResult:
        last_exc: Optional[Exception] = None
        for attempt in range(max_retries):
            try:
                return await self._call_llm(prompt)
            except Exception as exc:
                last_exc = exc
                wait = 2 ** attempt
                log.warning("llm_retry", attempt=attempt, wait=wait, error=str(exc))
                await asyncio.sleep(wait)
        log.error("llm_all_retries_failed", error=str(last_exc))
        return EvaluationResult(
            violated=False, confidence=0.0, explanation="LLM evaluation failed", offending_phrase=""
        )

    async def _call_llm(self, prompt: str) -> EvaluationResult:
        if settings.LLM_PROVIDER == "anthropic":
            return await self._call_anthropic(prompt)
        return await self._call_openai(prompt)

    async def _call_openai(self, prompt: str) -> EvaluationResult:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.0,
            response_format={"type": "json_object"},
            max_tokens=512,
        )
        raw = response.choices[0].message.content or "{}"
        return _parse_llm_response(raw)

    async def _call_anthropic(self, prompt: str) -> EvaluationResult:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        message = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = message.content[0].text if message.content else "{}"
        return _parse_llm_response(raw)


def _parse_llm_response(raw: str) -> EvaluationResult:
    try:
        data = json.loads(raw)
        return EvaluationResult(
            violated=bool(data.get("violated", False)),
            confidence=float(data.get("confidence", 0.0)),
            explanation=str(data.get("explanation", "")),
            offending_phrase=str(data.get("offending_phrase", "")),
        )
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        log.error("llm_response_parse_error", raw=raw[:200], error=str(exc))
        return EvaluationResult(
            violated=False, confidence=0.0, explanation="Parse error", offending_phrase=""
        )
