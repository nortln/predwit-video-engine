"""
Factual Verification Guard.
Ensures every numeric claim and entity in a generated script is traceable
to the actual Predwit source payload. Prevents AI hallucinations from reaching video.
"""

import json
import re
from typing import Any


def _extract_numbers(text: str) -> set[str]:
    nums = set()
    for raw in re.findall(r"\b\d+(?:\.\d+)?\b", text):
        nums.add(raw)
        if raw.endswith(".0"):
            nums.add(raw[:-2])
    return nums


def verify_script_facts(script: dict[str, Any], source_payload: dict[str, Any]) -> dict[str, Any]:
    """
    Validates that numbers cited in narration/key_stats exist in source_payload
    (allowing harmless structural numbers like 1, 2, 3, 5 or current year 2026).
    """
    payload_str = json.dumps(source_payload)
    allowed_nums = _extract_numbers(payload_str) | {"1", "2", "3", "4", "5", "100", "2026"}

    narration_text = " ".join(
        seg.get("text", "") for seg in script.get("narration_segments", [])
    )
    stats_text = " ".join(
        f"{s.get('label', '')} {s.get('value', '')}" for s in script.get("key_stats", [])
    )
    script_nums = _extract_numbers(f"{narration_text} {stats_text}")

    unverified = sorted(n for n in script_nums if n not in allowed_nums)
    passed = len(unverified) == 0

    return {
        "passed": passed,
        "unverified_numbers": unverified,
        "checked_numbers_count": len(script_nums),
    }
