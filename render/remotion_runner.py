"""
Remotion CLI Runner.
Executes Remotion renders via cmd /c npx remotion render with hardware-friendly
concurrency=1, structured JSON props, and automatic temp cleanup.
"""

import json
import logging
import platform
import subprocess
from pathlib import Path
from typing import Any
import config

logger = logging.getLogger(__name__)

FORMAT_TO_COMPOSITION = {
    "sports_intelligence": "SportsIntelligence",
    "statistical_discovery": "StatisticalDiscovery",
    "sports_storytelling": "SportsStorytelling",
    "product_demo": "ProductDemo",
    "daily_briefing": "DailyBriefing",
}


def render_remotion_video(
    format_type: str,
    props: dict[str, Any],
    out_mp4: Path,
    work_dir: Path,
) -> Path:
    comp_id = FORMAT_TO_COMPOSITION.get(format_type, "SportsIntelligence")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    props_file = work_dir / "remotion_props.json"
    props_file.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")

    npx_bin = "npx.cmd" if platform.system() == "Windows" else "npx"
    cmd = [
        npx_bin,
        "remotion",
        "render",
        "src/index.ts",
        comp_id,
        str(out_mp4),
        f"--props={props_file}",
        f"--concurrency={config.REMOTION_CONCURRENCY}",
        f"--gl={config.REMOTION_GL}",
        "--log=error",
    ]

    logger.info("Rendering Remotion composition %s -> %s", comp_id, out_mp4)
    res = subprocess.run(
        cmd,
        cwd=str(config.REMOTION_DIR),
        capture_output=True,
        text=True,
        timeout=600,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Remotion render failed ({res.returncode}): {res.stderr or res.stdout}")
    if not out_mp4.exists() or out_mp4.stat().st_size < 10_000:
        raise RuntimeError(f"Remotion output missing or too small: {out_mp4}")
    return out_mp4
