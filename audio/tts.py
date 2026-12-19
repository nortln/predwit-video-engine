"""
Narration & Pronunciation Engine.
Supports:
  1. Piper TTS (local ONNX offline) when model is present in PIPER_MODELS_DIR
  2. Edge TTS (free neural voices) as automatic fallback
  3. Graceful silent/caption-only fallback if TTS is unavailable
Generates per-segment audio + exact segment timings for Remotion kinetic subtitles.
"""

import asyncio
import logging
import re
import subprocess
import wave
from pathlib import Path
from typing import Any
import config

logger = logging.getLogger(__name__)

PRONUNCIATION_MAP = {
    r"\bBTTS\b": "both teams to score",
    r"\bxG\b": "expected goals",
    r"\bH2H\b": "head to head",
    r"\bUEFA\b": "U E F A",
    r"\bNBA\b": "N B A",
    r"\bPSG\b": "P S G",
    r"\b1W\b": "home win",
    r"\b2W\b": "away win",
    r"\b1X\b": "home win or draw",
    r"\bX2\b": "away win or draw",
    r"\b12\b": "either team to win",
    r"\bO/U\b": "over or under",
    r"\bHome Over 1\.5\b": "home team to score at least two goals",
    r"\bHome Over 0\.5\b": "home team to score",
    r"\bAway Over 1\.5\b": "away team to score at least two goals",
    r"\bAway Over 0\.5\b": "away team to score",
    r"\bBeşiktaş\b": "Beshiktash",
    r"\bFenerbahçe\b": "Fenerbahche",
    r"\bAtlético\b": "Atletico",
}

STYLE_VOICES = {
    "analytical": "en-US-AndrewNeural",
    "storyteller": "en-GB-RyanNeural",
    "energetic": "en-US-GuyNeural",
}


def _expand_wdl(match: re.Match) -> str:
    w, d, l = int(match.group(1)), int(match.group(2)), int(match.group(3))
    w_s = "win" if w == 1 else "wins"
    d_s = "draw" if d == 1 else "draws"
    l_s = "loss" if l == 1 else "losses"
    return f"{w} {w_s}, {d} {d_s}, and {l} {l_s}"


def normalize_for_speech(text: str) -> str:
    out = re.sub(r"\b(\d+)W-(\d+)D-(\d+)L\b", _expand_wdl, text, flags=re.IGNORECASE)
    out = re.sub(r"(\d+)\.0%", r"\1%", out)
    for pattern, repl in PRONUNCIATION_MAP.items():
        out = re.sub(pattern, repl, out, flags=re.IGNORECASE)
    return out


def _get_wav_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as wf:
            return wf.getnframes() / float(wf.getframerate())
    except Exception:
        return 0.0


def _probe_duration(path: Path) -> float:
    try:
        res = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(path),
            ],
            capture_output=True, text=True, check=True, timeout=15,
        )
        return float(res.stdout.strip())
    except Exception:
        return _get_wav_duration(path)


def synthesize_segments(
    segments: list[dict[str, Any]],
    out_dir: Path,
    style: str = "analytical",
) -> dict[str, Any]:
    """
    Synthesize each narration segment and return:
      - combined_audio_path (or None if silent fallback)
      - total_duration_sec
      - timed_segments: [{id, text, sfx, visual_beat, start_sec, end_sec, duration_sec}]
      - provider_used: piper | edge_tts | silent_fallback
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    piper_model = config.PIPER_MODELS_DIR / config.PIPER_VOICE_MODEL
    use_piper = config.TTS_PRIMARY == "piper" and piper_model.exists()

    timed_segments: list[dict[str, Any]] = []
    segment_files: list[Path] = []
    provider_used = "silent_fallback"
    cursor = 0.4  # 0.4s intro breath before hook

    for idx, seg in enumerate(segments):
        raw_text = seg.get("text", "").strip()
        spoken = normalize_for_speech(raw_text)
        seg_path = out_dir / f"seg_{idx:02d}.mp3"
        dur = 0.0

        if use_piper and spoken:
            wav_path = out_dir / f"seg_{idx:02d}.wav"
            try:
                _run_piper(spoken, piper_model, wav_path)
                dur = _get_wav_duration(wav_path)
                if dur > 0.2:
                    seg_path = wav_path
                    provider_used = "piper"
            except Exception as exc:
                logger.warning("Piper TTS failed (%s), falling back to Edge TTS.", exc)

        if dur <= 0.2 and spoken:
            try:
                voice = STYLE_VOICES.get(style, config.EDGE_TTS_VOICE)
                asyncio.run(_run_edge_tts(spoken, voice, seg_path))
                dur = _probe_duration(seg_path)
                if dur > 0.2:
                    provider_used = "edge_tts"
            except Exception as exc:
                logger.warning("Edge TTS failed (%s), using timed silent fallback.", exc)

        if dur <= 0.2:
            word_count = max(1, len(raw_text.split()))
            dur = round(max(2.2, word_count / 2.6), 2)
        else:
            segment_files.append(seg_path)

        pause = 0.25 if idx < len(segments) - 1 else 0.6
        timed_segments.append({
            "id": seg.get("id", f"seg_{idx}"),
            "text": raw_text,
            "sfx": seg.get("sfx", "none"),
            "visual_beat": seg.get("visual_beat", "stat_card"),
            "start_sec": round(cursor, 3),
            "end_sec": round(cursor + dur, 3),
            "duration_sec": round(dur, 3),
        })
        cursor += dur + pause

    total_duration = max(float(config.MIN_DURATION_SEC), min(float(config.MAX_DURATION_SEC), round(cursor + 0.5, 2)))

    combined_path = None
    if segment_files:
        combined_path = out_dir / "narration_combined.wav"
        _concat_segments_ffmpeg(timed_segments, segment_files, total_duration, combined_path)

    return {
        "combined_audio_path": str(combined_path) if combined_path and combined_path.exists() else None,
        "total_duration_sec": total_duration,
        "timed_segments": timed_segments,
        "provider_used": provider_used,
    }


def _run_piper(text: str, model_path: Path, out_wav: Path) -> None:
    from piper import PiperVoice
    voice = PiperVoice.load(str(model_path))
    with wave.open(str(out_wav), "wb") as wf:
        voice.synthesize_wav(text, wf)


async def _run_edge_tts(text: str, voice: str, out_mp3: Path) -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate="+4%")
    await comm.save(str(out_mp3))


def _concat_segments_ffmpeg(
    timed_segments: list[dict[str, Any]],
    segment_files: list[Path],
    total_duration: float,
    out_wav: Path,
) -> None:
    """Places each segment at its exact start_sec timestamp on a clean PCM timeline."""
    if len(segment_files) != len(timed_segments):
        # Simple concat fallback
        list_file = out_wav.parent / "concat.txt"
        list_file.write_text("\n".join(f"file '{p.as_posix()}'" for p in segment_files), encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-ar", "44100", "-ac", "2", str(out_wav)],
            check=True, capture_output=True, timeout=60,
        )
        return

    inputs = ["-f", "lavfi", "-t", str(total_duration), "-i", "anullsrc=r=44100:cl=stereo"]
    filter_parts = []
    mix_labels = ["[0:a]"]
    for i, (seg, fpath) in enumerate(zip(timed_segments, segment_files), start=1):
        inputs.extend(["-i", str(fpath)])
        delay_ms = int(seg["start_sec"] * 1000)
        filter_parts.append(f"[{i}:a]aresample=44100,adelay={delay_ms}|{delay_ms}[a{i}]")
        mix_labels.append(f"[a{i}]")

    filter_complex = ";".join(filter_parts) + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[out]"
    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", filter_complex, "-map", "[out]", "-ar", "44100", "-ac", "2", str(out_wav)],
        check=True, capture_output=True, timeout=90,
    )
