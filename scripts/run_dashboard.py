"""CLI entry point to start the Predwit Viral Content Engine Review Dashboard."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    import static_ffmpeg
    static_ffmpeg.add_paths()
except ImportError:
    pass

import uvicorn
import config


if __name__ == "__main__":
    uvicorn.run("dashboard.app:app", host=config.DASHBOARD_HOST, port=config.DASHBOARD_PORT, reload=False)
