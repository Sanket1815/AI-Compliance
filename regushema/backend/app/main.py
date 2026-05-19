from __future__ import annotations

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import documents, rulebooks, violations, stream
from app.config import settings

log = structlog.get_logger()

SEC_10K_RULES = [
    {
        "id": "SEC-001", "name": "Risk Factor Disclosure", "severity": "critical",
        "rule_type": "must_contain", "applies_to_sections": ["risk_factors", "*"],
        "description": "10-K filings must include a comprehensive Risk Factors section disclosing material risks.",
        "detection_prompt": "Check if this text adequately discloses material risks to investors. Flag if risks are vague, omitted, or use boilerplate without substance.",
        "auto_remediation_hint": "Add specific, material risk factors with quantitative data where possible.",
        "tags": ["SEC", "10-K", "disclosure"],
    },
    {
        "id": "SEC-002", "name": "MD&A Forward-Looking Statements", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["mda", "*"],
        "description": "Management Discussion & Analysis must include forward-looking statement safe harbor language.",
        "detection_prompt": "Check for required Safe Harbor disclaimer for forward-looking statements. Flag if forward-looking language is used without the safe harbor disclaimer.",
        "auto_remediation_hint": "Add the standard Safe Harbor disclaimer before any forward-looking statements.",
        "tags": ["SEC", "10-K", "MDA"],
    },
    {
        "id": "SEC-003", "name": "Auditor Independence", "severity": "critical",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Must disclose auditor independence and any non-audit services fees.",
        "detection_prompt": "Flag if auditor fees section omits non-audit service fee breakdown or independence statement.",
        "auto_remediation_hint": "Include complete fee table: audit fees, audit-related fees, tax fees, all other fees.",
        "tags": ["SEC", "10-K", "audit"],
    },
    {
        "id": "SEC-004", "name": "Internal Controls Assessment", "severity": "critical",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "SOX Section 404 requires management assessment of internal controls over financial reporting.",
        "detection_prompt": "Check for management's conclusion on effectiveness of internal controls. Flag if ICFR assessment is missing or does not reference the COSO framework.",
        "auto_remediation_hint": "Add management's assessment of ICFR effectiveness referencing COSO 2013 framework.",
        "tags": ["SEC", "SOX", "internal-controls"],
    },
    {
        "id": "SEC-005", "name": "Earnings Per Share Disclosure", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["financial_statements", "*"],
        "description": "EPS must be disclosed for both basic and diluted shares, per ASC 260.",
        "detection_prompt": "Check for both basic and diluted EPS calculations. Flag if only one is reported or if EPS disclosure does not follow ASC 260.",
        "auto_remediation_hint": "Disclose both basic and diluted EPS with reconciliation of share counts.",
        "tags": ["SEC", "GAAP", "EPS"],
    },
    {
        "id": "SEC-006", "name": "Related Party Transactions", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "All material related party transactions must be disclosed per ASC 850.",
        "detection_prompt": "Check if all transactions with officers, directors, or major shareholders are disclosed with terms and amounts. Flag incomplete or missing related party disclosures.",
        "auto_remediation_hint": "Disclose all related party transactions, identify parties, and describe terms.",
        "tags": ["SEC", "related-party", "ASC850"],
    },
    {
        "id": "SEC-007", "name": "Going Concern Disclosure", "severity": "critical",
        "rule_type": "completeness", "applies_to_sections": ["*"],
        "description": "Substantial doubt about ability to continue as going concern must be disclosed per ASU 2014-15.",
        "detection_prompt": "If the document contains indicators of financial distress (net losses, negative cash flow, debt covenant violations), check for going concern disclosure. Flag if financial distress indicators are present but no going concern analysis appears.",
        "auto_remediation_hint": "Add going concern assessment and management's plans to address the conditions.",
        "tags": ["SEC", "going-concern", "ASU2014-15"],
    },
    {
        "id": "SEC-008", "name": "Segment Reporting", "severity": "medium",
        "rule_type": "must_contain", "applies_to_sections": ["financial_statements", "*"],
        "description": "Operating segments must be identified and reported per ASC 280.",
        "detection_prompt": "Check for segment information. Flag if the company appears to have multiple business lines but no segment reporting is provided.",
        "auto_remediation_hint": "Apply ASC 280 management approach to identify and disclose operating segments.",
        "tags": ["SEC", "GAAP", "segments"],
    },
    {
        "id": "SEC-009", "name": "Cybersecurity Risk Disclosure", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["risk_factors", "*"],
        "description": "Material cybersecurity risks and incident disclosures required per SEC Rule 10b-5.",
        "detection_prompt": "Check for cybersecurity risk factors. Flag if no cybersecurity risks are mentioned in a technology-oriented or data-handling company.",
        "auto_remediation_hint": "Add specific cybersecurity risk factors including data breach exposure and mitigation strategies.",
        "tags": ["SEC", "cybersecurity", "10b-5"],
    },
    {
        "id": "SEC-010", "name": "Executive Compensation Tables", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Named executive officer compensation must be disclosed in Summary Compensation Table.",
        "detection_prompt": "Check for Summary Compensation Table with salary, bonus, stock awards, option awards for NEOs. Flag if compensation table is incomplete.",
        "auto_remediation_hint": "Complete SCT with all required columns per Item 402 of Regulation S-K.",
        "tags": ["SEC", "executive-compensation", "proxy"],
    },
    {
        "id": "SEC-011", "name": "Liquidity and Capital Resources", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["mda", "*"],
        "description": "MD&A must discuss liquidity sources, capital needs, and cash flow trends.",
        "detection_prompt": "Check for comprehensive liquidity discussion including cash position, credit facilities, capital expenditure plans. Flag if discussion is generic without specific figures.",
        "auto_remediation_hint": "Add specific liquidity metrics, unused credit lines, and 12-month cash flow projections.",
        "tags": ["SEC", "MDA", "liquidity"],
    },
    {
        "id": "SEC-012", "name": "Material Contracts Exhibit List", "severity": "medium",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Material contracts must be filed as exhibits per Item 601 of Regulation S-K.",
        "detection_prompt": "Check the exhibit index for required contracts including material agreements, credit agreements, and equity plans. Flag if major contracts are referenced in text but not listed as exhibits.",
        "auto_remediation_hint": "Review all referenced contracts and ensure each is listed in Exhibit 10 series.",
        "tags": ["SEC", "exhibits", "Reg-SK"],
    },
]

FINRA_RULES = [
    {
        "id": "FINRA-001", "name": "Suitability Obligation", "severity": "critical",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "FINRA Rule 2111 requires reasonable basis, customer-specific, and quantitative suitability.",
        "detection_prompt": "Check if investment recommendations are made without documented customer profile, risk tolerance, or suitability analysis. Flag recommendations lacking customer-specific basis.",
        "auto_remediation_hint": "Document customer investment profile, financial situation, and how recommendation meets needs.",
        "tags": ["FINRA", "suitability", "Rule2111"],
    },
    {
        "id": "FINRA-002", "name": "Best Interest Obligation", "severity": "critical",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Reg BI requires brokers to act in the customer's best interest at the time of a recommendation.",
        "detection_prompt": "Flag if compensation incentives are not disclosed or if there is no documentation of how conflicts of interest are mitigated in the best interest standard.",
        "auto_remediation_hint": "Add explicit conflict of interest disclosures and documentation of best interest analysis.",
        "tags": ["FINRA", "Reg-BI", "best-interest"],
    },
    {
        "id": "FINRA-003", "name": "Disclosure of Conflicts", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Material conflicts of interest must be fully disclosed to customers.",
        "detection_prompt": "Check for undisclosed conflicts of interest including revenue sharing, proprietary products, or referral fees. Flag if conflicts exist but are not disclosed.",
        "auto_remediation_hint": "Enumerate all material conflicts with specific dollar amounts or percentage disclosures.",
        "tags": ["FINRA", "conflicts", "disclosure"],
    },
    {
        "id": "FINRA-004", "name": "Supervision Procedures", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "FINRA Rule 3110 requires written supervisory procedures for all business activities.",
        "detection_prompt": "Check if supervisory procedures are documented for each line of business. Flag if supervision is mentioned but written procedures are not referenced.",
        "auto_remediation_hint": "Reference specific WSPs for each business line with designation of responsible principals.",
        "tags": ["FINRA", "supervision", "Rule3110"],
    },
    {
        "id": "FINRA-005", "name": "Customer Account Documentation", "severity": "high",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Account opening documentation must include customer identification and KYC information.",
        "detection_prompt": "Check for Customer Identification Program (CIP) compliance and KYC documentation requirements. Flag if account opening procedures omit required identification verification.",
        "auto_remediation_hint": "Add CIP procedures including identity verification, beneficial ownership for entities.",
        "tags": ["FINRA", "KYC", "CIP", "AML"],
    },
    {
        "id": "FINRA-006", "name": "Communications with Public", "severity": "medium",
        "rule_type": "must_not_contain", "applies_to_sections": ["*"],
        "description": "FINRA Rule 2210 prohibits misleading statements in communications.",
        "detection_prompt": "Flag any claims of guaranteed returns, promissory language about performance, or statements that omit material risks in customer-facing communications.",
        "auto_remediation_hint": "Remove performance guarantees and add balanced disclosure of risks alongside any benefit claims.",
        "tags": ["FINRA", "communications", "Rule2210"],
    },
    {
        "id": "FINRA-007", "name": "Anti-Money Laundering Program", "severity": "critical",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "BSA/AML program must include policies, procedures, and designated compliance officer.",
        "detection_prompt": "Check for comprehensive AML program with: written policies, designated AML officer, training program, independent testing. Flag if any component is missing.",
        "auto_remediation_hint": "Document all four pillars of AML program with named AML compliance officer.",
        "tags": ["FINRA", "AML", "BSA"],
    },
    {
        "id": "FINRA-008", "name": "Fee Disclosure Completeness", "severity": "high",
        "rule_type": "completeness", "applies_to_sections": ["*"],
        "description": "All fees, commissions, and charges must be disclosed in customer agreements.",
        "detection_prompt": "Check for complete fee schedule. Flag if markup/markdown, transaction charges, or account maintenance fees are not disclosed or are buried in fine print.",
        "auto_remediation_hint": "Provide clear, plain-English fee table upfront in customer agreement.",
        "tags": ["FINRA", "fees", "disclosure"],
    },
]

GENERIC_RULES = [
    {
        "id": "GEN-001", "name": "Contact Information Completeness", "severity": "low",
        "rule_type": "completeness", "applies_to_sections": ["*"],
        "description": "Document should contain complete contact information for the issuing organization.",
        "detection_prompt": "Check if the document provides complete contact information including address, phone, email, and website. Flag if contact information is missing or incomplete.",
        "auto_remediation_hint": "Add complete contact information block with physical address, phone number, email, and website.",
        "tags": ["general", "completeness"],
    },
    {
        "id": "GEN-002", "name": "Date and Version Control", "severity": "info",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Document must include effective date, version number, and review/approval information.",
        "detection_prompt": "Check for document version number, effective date, and approval signature. Flag if document lacks version control information.",
        "auto_remediation_hint": "Add a document header with version, effective date, and approver signature line.",
        "tags": ["general", "version-control"],
    },
    {
        "id": "GEN-003", "name": "Confidentiality Classification", "severity": "medium",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Documents containing sensitive information must carry appropriate confidentiality classification.",
        "detection_prompt": "Check if the document contains sensitive business information without a confidentiality marking. Flag documents that appear sensitive but lack classification stamps.",
        "auto_remediation_hint": "Add appropriate confidentiality classification (Confidential, Internal Use Only, etc.) on cover page and page headers.",
        "tags": ["general", "confidentiality"],
    },
    {
        "id": "GEN-004", "name": "Legal Disclaimer Presence", "severity": "medium",
        "rule_type": "must_contain", "applies_to_sections": ["*"],
        "description": "Documents distributed externally must include appropriate legal disclaimers.",
        "detection_prompt": "Check for standard legal disclaimer language including limitation of liability and jurisdiction. Flag external documents that lack any disclaimer.",
        "auto_remediation_hint": "Add standard legal disclaimer reviewed by legal counsel appropriate for the document type.",
        "tags": ["general", "legal", "disclaimer"],
    },
    {
        "id": "GEN-005", "name": "Personally Identifiable Information", "severity": "critical",
        "rule_type": "must_not_contain", "applies_to_sections": ["*"],
        "description": "Documents must not contain unprotected PII such as SSNs, full account numbers, or passwords.",
        "detection_prompt": "Scan for patterns that look like Social Security Numbers (XXX-XX-XXXX), full credit card numbers, passwords, or unmasked account numbers. Flag any unprotected PII.",
        "auto_remediation_hint": "Redact or mask all PII. Use last-4 digits for account numbers, never include SSNs in full.",
        "tags": ["general", "PII", "privacy", "GDPR"],
    },
    {
        "id": "GEN-006", "name": "Accessibility Language Level", "severity": "info",
        "rule_type": "format_check", "applies_to_sections": ["*"],
        "description": "Customer-facing documents should use plain language accessible to general public (Flesch-Kincaid grade 12 or lower).",
        "detection_prompt": "Check for overly complex language including excessive jargon, very long sentences (>40 words), and nested clauses. Flag sections that are unnecessarily complex for a general audience.",
        "auto_remediation_hint": "Simplify language, use active voice, and break long sentences into shorter ones.",
        "tags": ["general", "accessibility", "plain-language"],
    },
]


def create_app() -> FastAPI:
    app = FastAPI(
        title="ReguSchema API",
        description="Deterministic Agentic Compliance Parser & Schema Engine",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(documents.router)
    app.include_router(rulebooks.router)
    app.include_router(violations.router)
    app.include_router(stream.router)

    @app.on_event("startup")
    async def seed_default_rulebooks() -> None:
        import uuid as uuid_mod
        from app.database import AsyncSessionLocal
        from app.models.schema_rulebook import SchemaRulebook
        from sqlalchemy import select

        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SchemaRulebook).limit(1))
            if result.scalar_one_or_none():
                return

            for name, description, rules, is_default in [
                ("SEC 10-K Compliance", "Standard SEC 10-K annual report compliance rules", SEC_10K_RULES, True),
                ("FINRA Suitability", "FINRA suitability and compliance rules for broker-dealers", FINRA_RULES, False),
                ("Generic Compliance", "General-purpose compliance starter template", GENERIC_RULES, False),
            ]:
                rb = SchemaRulebook(
                    id=uuid_mod.uuid4(),
                    name=name,
                    description=description,
                    rules=rules,
                    version=1,
                    is_default=is_default,
                )
                session.add(rb)
            await session.commit()
            log.info("seeded_default_rulebooks")

    @app.get("/api/health")
    async def health_check() -> JSONResponse:
        from app.database import engine
        import redis.asyncio as aioredis

        db_status = "ok"
        redis_status = "ok"

        try:
            async with engine.connect() as conn:
                from sqlalchemy import text
                await conn.execute(text("SELECT 1"))
        except Exception as exc:
            log.error("health_db_error", error=str(exc))
            db_status = "error"

        try:
            r = aioredis.from_url(settings.REDIS_URL)
            await r.ping()
            await r.aclose()
        except Exception as exc:
            log.error("health_redis_error", error=str(exc))
            redis_status = "error"

        overall = "ok" if db_status == "ok" and redis_status == "ok" else "degraded"
        return JSONResponse(
            content={"status": overall, "db": db_status, "redis": redis_status},
            status_code=200 if overall == "ok" else 503,
        )

    return app


app = create_app()
