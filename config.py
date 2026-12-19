"""
Central configuration for the Predwit Viral Content Engine.
Loads environment variables from video_engine/.env (if present) and provides typed settings.
Zero-cost architecture: Groq API (free tier / multi-key pool), Piper TTS / Edge TTS,
Remotion (local), FFmpeg (local), SQLite (local), Predwit backend API / DB.
"""

import os
import platform
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent

load_dotenv(BASE_DIR / ".env", override=False)
# Also allow inheriting GROQ_API_KEYS from email-scout/.env if not set in video_engine/.env
if not os.getenv("GROQ_API_KEYS") and not os.getenv("GROQ_API_KEY"):
    email_scout_env = REPO_ROOT / "email-scout" / ".env"
    if email_scout_env.exists():
        load_dotenv(email_scout_env, override=False)


def _parse_list(val: str, default: list[str]) -> list[str]:
    if not val:
        return default
    return [x.strip() for x in val.split(",") if x.strip()]


# ---------------------------------------------------------------------------
# Groq AI Configuration (No local LLM required)
# ---------------------------------------------------------------------------
_raw_keys = os.getenv("GROQ_API_KEYS", "") or os.getenv("GROQ_API_KEY", "")
GROQ_API_KEYS: list[str] = _parse_list(_raw_keys, [])
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
FALLBACK_GROQ_MODELS: list[str] = _parse_list(
    os.getenv("FALLBACK_GROQ_MODELS", ""),
    ["openai/gpt-oss-120b", "openai/gpt-oss-20b"],
)

# ---------------------------------------------------------------------------
# Predwit Backend Integration
# ---------------------------------------------------------------------------
PREDWIT_API_BASE: str = os.getenv("PREDWIT_API_BASE", "https://predwit.xyz/api").rstrip("/")
PREDWIT_API_TOKEN: str = os.getenv("PREDWIT_API_TOKEN", "")
PREDWIT_USE_DJANGO_ORM: bool = os.getenv("PREDWIT_USE_DJANGO_ORM", "false").lower() == "true"
PREDWIT_BACKEND_DIR: Path = Path(os.getenv("PREDWIT_BACKEND_DIR", str(REPO_ROOT / "predwit_backend")))
API_SPORTS_KEY: str = os.getenv("API_SPORTS_KEY", "")

# ---------------------------------------------------------------------------
# Paths & Assets
# ---------------------------------------------------------------------------
REMOTION_DIR: Path = BASE_DIR / "remotion"
_local_audio_dir = BASE_DIR / "assets" / "audio"
_default_audio_dir = _local_audio_dir if _local_audio_dir.exists() else (REPO_ROOT / "public" / "audio")
AUDIO_ASSETS_DIR: Path = Path(os.getenv("AUDIO_ASSETS_DIR", str(_default_audio_dir)))
OUTPUT_DIR: Path = Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "output")))
VIDEOS_DIR: Path = OUTPUT_DIR / "videos"
TEMP_DIR: Path = OUTPUT_DIR / "temp"
LOGS_DIR: Path = OUTPUT_DIR / "logs"
DB_PATH: Path = Path(os.getenv("VIDEO_ENGINE_DB", str(OUTPUT_DIR / "predwit_video_engine.db")))
PIPER_MODELS_DIR: Path = BASE_DIR / "models" / "piper"

for _d in (OUTPUT_DIR, VIDEOS_DIR, TEMP_DIR, LOGS_DIR, PIPER_MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Ensure bundled Remotion FFmpeg/FFprobe binaries are on PATH if system FFmpeg is absent
_is_windows = platform.system() == "Windows"
_compositor_pkg = "compositor-win32-x64-msvc" if _is_windows else "compositor-linux-x64-gnu"
_remotion_ffmpeg_dir = REMOTION_DIR / "node_modules" / "@remotion" / _compositor_pkg
if _remotion_ffmpeg_dir.exists() and str(_remotion_ffmpeg_dir) not in os.environ.get("PATH", ""):
    os.environ["PATH"] = str(_remotion_ffmpeg_dir) + os.pathsep + os.environ.get("PATH", "")

# ---------------------------------------------------------------------------
# TTS & Audio Configuration
# ---------------------------------------------------------------------------
TTS_PRIMARY: str = os.getenv("TTS_PRIMARY", "piper")  # piper | edge | silent
PIPER_VOICE_MODEL: str = os.getenv("PIPER_VOICE_MODEL", "en_US-lessac-medium.onnx")
EDGE_TTS_VOICE: str = os.getenv("EDGE_TTS_VOICE", "en-US-AndrewNeural")
TARGET_LUFS: float = float(os.getenv("TARGET_LUFS", "-14.0"))

# ---------------------------------------------------------------------------
# Video & Hardware Optimization (2-core / 8GB RAM friendly)
# ---------------------------------------------------------------------------
VIDEO_WIDTH: int = 1080
VIDEO_HEIGHT: int = 1920
VIDEO_FPS: int = 30
MIN_DURATION_SEC: int = 15
MAX_DURATION_SEC: int = 60
REMOTION_CONCURRENCY: int = int(os.getenv("REMOTION_CONCURRENCY", "1"))
REMOTION_GL: str = os.getenv("REMOTION_GL", "angle" if _is_windows else "swangle")
FFMPEG_PRESET: str = os.getenv("FFMPEG_PRESET", "veryfast")
FFMPEG_CRF: int = int(os.getenv("FFMPEG_CRF", "22"))
EXPORT_PLATFORMS: list[str] = _parse_list(
    os.getenv("EXPORT_PLATFORMS", ""),
    ["tiktok", "youtube_shorts"],
)

# ---------------------------------------------------------------------------
# Automation & Governance Defaults
# ---------------------------------------------------------------------------
DAILY_GENERATION_LIMIT: int = int(os.getenv("DAILY_GENERATION_LIMIT", "4"))
ENABLED_SPORTS: list[str] = _parse_list(
    os.getenv("ENABLED_SPORTS", ""),
    ["football", "basketball", "tennis", "baseball"],
)
ENABLED_FORMATS: list[str] = _parse_list(
    os.getenv("ENABLED_FORMATS", ""),
    [
        "sports_intelligence",
        "statistical_discovery",
        "sports_storytelling",
        "product_demo",
        "daily_briefing",
    ],
)
DASHBOARD_HOST: str = os.getenv("DASHBOARD_HOST", "127.0.0.1")
DASHBOARD_PORT: int = int(os.getenv("DASHBOARD_PORT", "8765"))

# ---------------------------------------------------------------------------
# Official TikTok Content Posting API v2 (Free via developers.tiktok.com)
# ---------------------------------------------------------------------------
TIKTOK_CLIENT_KEY: str = os.getenv("TIKTOK_CLIENT_KEY", "")
TIKTOK_CLIENT_SECRET: str = os.getenv("TIKTOK_CLIENT_SECRET", "")
TIKTOK_REDIRECT_URI: str = os.getenv(
    "TIKTOK_REDIRECT_URI",
    f"http://{DASHBOARD_HOST}:{DASHBOARD_PORT}/api/tiktok/callback",
)
TIKTOK_DEFAULT_PUBLISH_MODE: str = os.getenv("TIKTOK_DEFAULT_PUBLISH_MODE", "inbox")  # inbox | direct

# ---------------------------------------------------------------------------
# Telegram Bot Delivery (100% Free — sends finished MP4 + copy-paste caption)
# ---------------------------------------------------------------------------
TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")
TELEGRAM_AUTO_SEND: bool = os.getenv("TELEGRAM_AUTO_SEND", "true").lower() == "true"
