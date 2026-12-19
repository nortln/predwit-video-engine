"""
Platform Compliance Filter (TikTok & YouTube Shorts).
Enforces sustainable audience growth policies:
  - Rejects guaranteed win/profit claims, deceptive CTAs, booking codes, or direct gambling instructions.
  - Routes uncertain/borderline betting-adjacent content to REVIEW_REQUIRED.
"""

import re
from typing import Any

HARD_BLOCK_PATTERNS = [
    r"\bguaranteed\s+(win|profit|money|return|cash)\b",
    r"\b100%\s+(sure|safe|guaranteed|lock)\b",
    r"\bcan'?t\s+lose\b",
    r"\bfree\s+money\b",
    r"\bbooking\s+code\b",
    r"\bbet\s+now\b",
    r"\bstake\s+your\b",
    r"\bdeposit\s+now\b",
    r"\brisk[- ]free\b",
]

REVIEW_TRIGGER_PATTERNS = [
    r"\bodds\b",
    r"\bbetting\b",
    r"\bwager\b",
    r"\bslip\b",
    r"\baccumulator\b",
    r"\bparlay\b",
    r"\bover\s+\d+\.\d+\b",
    r"\bbtts\b",
]


def check_compliance(script: dict[str, Any], format_type: str) -> dict[str, Any]:
    full_text = " ".join([
        script.get("hook", ""),
        " ".join(s.get("text", "") for s in script.get("narration_segments", [])),
        script.get("tiktok_title", ""),
        script.get("youtube_title", ""),
        script.get("youtube_description", ""),
    ]).lower()

    hard_hits = [p for p in HARD_BLOCK_PATTERNS if re.search(p, full_text)]
    review_hits = [p for p in REVIEW_TRIGGER_PATTERNS if re.search(p, full_text)]

    if hard_hits:
        return {
            "status": "REJECTED",
            "tiktok_eligible": False,
            "youtube_eligible": False,
            "reasons": [f"Hard policy violation matched: {h}" for h in hard_hits],
        }

    # TikTok is stricter on betting-adjacent terms than YouTube educational sports analysis
    tiktok_ok = len(review_hits) == 0
    youtube_ok = True
    needs_review = len(review_hits) > 0 or format_type == "product_demo"

    return {
        "status": "REVIEW_REQUIRED" if needs_review else "APPROVED_AUTO",
        "tiktok_eligible": tiktok_ok,
        "youtube_eligible": youtube_ok,
        "review_flags": review_hits,
        "reasons": (
            ["Contains betting-adjacent terminology; routed to human review queue."]
            if needs_review
            else ["Clean sports intelligence content."]
        ),
    }
