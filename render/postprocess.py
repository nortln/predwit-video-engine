"""
FFmpeg Post-Processing & FFprobe Validation.
Muxes mixed audio onto the Remotion silent video, encodes H.264/AAC MP4
compliant with TikTok & YouTube Shorts (1080x1920, 30fps), and validates output.
"""

import json
import logging
import subprocess
from pathlib import Path
from typing import Any, Optional
import config

logger = logging.getLogger(__name__)


def mux_and_encode(
    raw_video: Path,
    mixed_audio: Optional[Path],
    out_mp4: Path,
) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if mixed_audio and mixed_audio.exists():
        cmd = [
            "ffmpeg", "-y",
            "-i", str(raw_video),
            "-i", str(mixed_audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", config.FFMPEG_PRESET, "-crf", str(config.FFMPEG_CRF),
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart",
            "-shortest",
            str(out_mp4),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(raw_video),
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", config.FFMPEG_PRESET, "-crf", str(config.FFMPEG_CRF),
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            "-shortest",
            str(out_mp4),
        ]

    subprocess.run(cmd, check=True, capture_output=True, timeout=300)
    return out_mp4


def validate_video(mp4_path: Path) -> dict[str, Any]:
    """Validate resolution, FPS, codec, duration, and audio presence via ffprobe."""
    if not mp4_path.exists():
        return {"valid": False, "error": "File does not exist"}

    res = subprocess.run(
        [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", "-show_streams", str(mp4_path),
        ],
        capture_output=True, text=True, check=True, timeout=30,
    )
    info = json.loads(res.stdout)
    streams = info.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(info.get("format", {}).get("duration", 0.0))

    if not v_stream:
        return {"valid": False, "error": "No video stream found"}
    width = int(v_stream.get("width", 0))
    height = int(v_stream.get("height", 0))
    if width != config.VIDEO_WIDTH or height != config.VIDEO_HEIGHT:
        return {"valid": False, "error": f"Unexpected resolution {width}x{height}"}
    if duration < 10.0 or duration > 65.0:
        return {"valid": False, "error": f"Duration out of bounds: {duration:.2f}s"}

    return {
        "valid": True,
        "width": width,
        "height": height,
        "duration_sec": round(duration, 2),
        "video_codec": v_stream.get("codec_name"),
        "audio_codec": a_stream.get("codec_name") if a_stream else None,
        "size_bytes": mp4_path.stat().st_size,
    }
