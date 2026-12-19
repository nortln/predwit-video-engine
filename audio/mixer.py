"""
FFmpeg Audio Mixer & Sound Design.
Combines narration, looped background music, and timed SFX from public/audio/
with automatic narration ducking and -14 LUFS loudness normalization.
"""

import logging
import subprocess
from pathlib import Path
from typing import Any, Optional
import config

logger = logging.getLogger(__name__)

SFX_FILES = {
    "boom": "sfx_boom.wav",
    "whoosh": "sfx_whoosh.wav",
    "ding": "sfx_ding.wav",
    "shutter": "sfx_shutter.wav",
}


def mix_audio_track(
    narration_wav: Optional[str],
    timed_segments: list[dict[str, Any]],
    total_duration_sec: float,
    out_wav: Path,
) -> Optional[Path]:
    """Build final mixed audio track (narration + ducked music + SFX) normalized to -14 LUFS."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    music_path = config.AUDIO_ASSETS_DIR / "beat_trap.wav"
    has_narration = bool(narration_wav and Path(narration_wav).exists())
    has_music = music_path.exists()

    if not has_narration and not has_music:
        return None

    inputs: list[str] = []
    filters: list[str] = []
    mix_inputs: list[str] = []
    idx = 0

    if has_music:
        inputs.extend(["-stream_loop", "-1", "-t", str(total_duration_sec), "-i", str(music_path)])
        music_idx = idx
        idx += 1
        # Keep music subtle (-18 dB when narration is present, -12 dB otherwise)
        vol = "0.11" if has_narration else "0.25"
        filters.append(f"[{music_idx}:a]aresample=44100,volume={vol}[bg]")
        mix_inputs.append("[bg]")

    if has_narration:
        inputs.extend(["-i", str(narration_wav)])
        narr_idx = idx
        idx += 1
        filters.append(f"[{narr_idx}:a]aresample=44100,volume=1.35[narr]")
        mix_inputs.append("[narr]")

    for seg in timed_segments:
        sfx_name = seg.get("sfx", "none")
        sfx_file = SFX_FILES.get(sfx_name)
        if not sfx_file:
            continue
        sfx_path = config.AUDIO_ASSETS_DIR / sfx_file
        if not sfx_path.exists():
            continue
        inputs.extend(["-i", str(sfx_path)])
        s_idx = idx
        idx += 1
        delay_ms = max(0, int(seg.get("start_sec", 0.0) * 1000))
        filters.append(f"[{s_idx}:a]aresample=44100,volume=0.35,adelay={delay_ms}|{delay_ms}[sfx{s_idx}]")
        mix_inputs.append(f"[sfx{s_idx}]")

    if not mix_inputs:
        return None

    mix_str = "".join(mix_inputs)
    filters.append(
        f"{mix_str}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,"
        f"loudnorm=I={config.TARGET_LUFS}:TP=-1.5:LRA=11[final]"
    )

    try:
        subprocess.run(
            ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[final]", "-ar", "44100", "-ac", "2", str(out_wav)],
            check=True, capture_output=True, timeout=90,
        )
        return out_wav
    except Exception as exc:
        logger.warning("FFmpeg audio mix failed (%s); falling back to raw narration.", exc)
        return Path(narration_wav) if has_narration else None
