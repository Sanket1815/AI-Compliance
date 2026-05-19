from dataclasses import dataclass
from typing import Optional


@dataclass
class BBox:
    x0: float
    y0: float
    x1: float
    y1: float
    page: int

    def to_dict(self) -> dict:
        return {"x0": self.x0, "y0": self.y0, "x1": self.x1, "y1": self.y1, "page": self.page}

    @classmethod
    def from_dict(cls, d: dict) -> "BBox":
        return cls(x0=d["x0"], y0=d["y0"], x1=d["x1"], y1=d["y1"], page=d["page"])

    def union(self, other: "BBox") -> "BBox":
        return BBox(
            x0=min(self.x0, other.x0),
            y0=min(self.y0, other.y0),
            x1=max(self.x1, other.x1),
            y1=max(self.y1, other.y1),
            page=self.page,
        )


def find_phrase_bbox(phrase: str, text_blocks: list) -> Optional[BBox]:
    """
    Scan text_blocks to find the best bounding box for a phrase.
    Returns union of all blocks whose text contains (or is contained in) the phrase.
    """
    phrase_lower = phrase.lower().strip()
    if not phrase_lower:
        return None

    matching_bboxes: list[BBox] = []

    for block in text_blocks:
        block_text = block.get("text", "").lower()
        if phrase_lower in block_text or block_text in phrase_lower:
            raw = block.get("bbox", {})
            if raw:
                matching_bboxes.append(
                    BBox(
                        x0=raw.get("x0", 0),
                        y0=raw.get("y0", 0),
                        x1=raw.get("x1", 0),
                        y1=raw.get("y1", 0),
                        page=block.get("page_number", 1),
                    )
                )

    if not matching_bboxes:
        return None

    result = matching_bboxes[0]
    for b in matching_bboxes[1:]:
        result = result.union(b)
    return result
