# Predwit Viral Content Engine

Automated, zero-operating-cost daily sports video production studio for **Predwit** (TikTok & YouTube Shorts, 1080×1920 9:16, 30 FPS).

## Architecture Overview

- **Backend Data Bridge (`data/predwit_client.py`)**: Reads real fixtures, predictions, probabilities, odds, and stats from `https://predwit.xyz/api/` (and optionally `predwit_backend` Django ORM / `real_stats_service.py`). Never fabricates data.
- **Discovery & Scoring (`data/discovery.py`)**: Scores opportunities and rotates across 5 reusable formats:
  - `sports_intelligence` (Format A)
  - `statistical_discovery` (Format B)
  - `sports_storytelling` (Format C)
  - `product_demo` (Format D)
  - `daily_briefing` (Format E)
- **AI Scriptwriter (`ai/scriptwriter.py`, `ai/groq_client.py`)**: Multi-key Groq API pool (`llama-3.3-70b-versatile` + fallback models) with deterministic factual fallback.
- **Fact & Compliance Guards (`ai/fact_verifier.py`, `ai/compliance.py`)**: Verifies every number against source data and applies separate TikTok / YouTube Shorts compliance rules.
- **Voice & Sound Design (`audio/tts.py`, `audio/mixer.py`)**: Piper TTS (offline ONNX) → Edge TTS fallback → silent caption fallback, plus FFmpeg music/SFX mixing (`public/audio/`) and `-14 LUFS` normalization.
- **Remotion Video Studio (`remotion/`)**: Props-driven React/TypeScript/SVG compositions with Predwit dark charcoal & `#00E676` green identity, kinetic subtitles, progress bar, and platform safe zones.
- **Dashboard & Learning (`dashboard/app.py`, `analytics/learner.py`)**: Preview MP4s, edit captions/titles, approve/reject/regenerate, import CSV analytics, and learn from retention/completion/follower growth.

## Hardware Requirements & Optimization

Tested on:
- **CPU**: Intel Core i5-4210U (2 cores / 4 threads)
- **RAM**: 8 GB (7.71 GB usable)
- **GPU**: Integrated Intel HD Graphics

To run reliably on 2-core / 8 GB hardware:
- `REMOTION_CONCURRENCY=1` (sequential rendering)
- `FFMPEG_PRESET=veryfast`
- Temporary render artifacts are automatically deleted after FFmpeg validation.

## Installation

1. **Python dependencies**:
   ```powershell
   cd video_engine
   pip install -r requirements.txt
   pip install static-ffmpeg
   ```
2. **Remotion dependencies**:
   ```powershell
   cd video_engine\remotion
   cmd /c "npm install"
   ```
3. **Environment config**:
   Copy `.env.example` to `.env` and set `GROQ_API_KEYS` (or inherit from `email-scout/.env`).

## Running

- **Run daily pipeline once (e.g., 1 video test)**:
  ```powershell
  python video_engine/scripts/run_daily.py --limit 1
  ```
- **Start the Review & Analytics Dashboard**:
  ```powershell
  python video_engine/scripts/run_dashboard.py
  ```
  Open `http://127.0.0.1:8765`.
- **Install Windows Task Scheduler job** (runs daily at 08:00, resumes missed jobs on startup):
  ```powershell
  powershell -ExecutionPolicy Bypass -File video_engine/scripts/install_task_scheduler.ps1
  ```

## Troubleshooting

- **PowerShell blocks `npm`**: Use `cmd /c "npm ..."` (handled automatically by `remotion_runner.py`).
- **Piper voice model missing**: Place `.onnx` + `.onnx.json` in `video_engine/models/piper/`; otherwise the engine automatically uses `edge-tts`.
- **PostgreSQL `10.1.0.3` unreachable locally**: Keep `PREDWIT_USE_DJANGO_ORM=false` to use `https://predwit.xyz/api/` directly.
"# predwit-video-engine" 
