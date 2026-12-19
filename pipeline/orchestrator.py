"""
End-to-End Daily Video Production Orchestrator.
Implements the 16-step resilient production pipeline:
  1-3. Fetch Predwit backend data & discover/score opportunities
  4-5. Generate Groq script
  6-7. Verify factual claims & apply platform compliance checks
  8-9. Synthesize TTS narration & mix audio/SFX
  10-12. Render Remotion MP4, mux/encode via FFmpeg, validate via FFprobe
  13-16. Save metadata, route to review queue, log & clean up temp files.
"""

import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
import config
from db.store import EngineStore
from data.predwit_client import PredwitDataClient
from data.discovery import ContentDiscoveryEngine
from ai.groq_client import GroqClientPool
from ai.scriptwriter import ScriptWriter
from ai.fact_verifier import verify_script_facts
from ai.compliance import check_compliance
from audio.tts import synthesize_segments
from audio.mixer import mix_audio_track
from render.remotion_runner import render_remotion_video
from render.postprocess import mux_and_encode, validate_video
from analytics.learner import PerformanceLearner
from publish.tiktok_publisher import TikTokPublisher
from publish.telegram_notifier import TelegramNotifier

logger = logging.getLogger(__name__)


class ProductionOrchestrator:
    def __init__(self, store: Optional[EngineStore] = None):
        self.store = store or EngineStore()
        self.predwit = PredwitDataClient()
        self.discovery = ContentDiscoveryEngine(self.store)
        self.groq = GroqClientPool()
        self.scriptwriter = ScriptWriter(self.groq)
        self.learner = PerformanceLearner(self.store)
        self.tiktok = TikTokPublisher(self.store)
        self.telegram = TelegramNotifier()

    def run_daily(self, limit_override: Optional[int] = None) -> dict[str, Any]:
        run_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.store.log("ORCHESTRATOR", f"Starting daily production run for {run_date}")

        # 1. Resume any interrupted/failed jobs first
        resumed = self.resume_pending_jobs()

        daily_limit = int(limit_override or self.store.get_setting("daily_limit", config.DAILY_GENERATION_LIMIT))
        already_today = self.store.count_jobs_for_date(run_date)
        remaining = max(0, daily_limit - already_today)

        created_ids: list[int] = []
        if remaining > 0:
            snapshot = self.predwit.collect_daily_snapshot()
            learned = self.learner.compute_insights()
            opportunities = self.discovery.discover(
                snapshot=snapshot,
                run_date=run_date,
                limit=remaining,
                learned_weights=learned,
            )
            self.store.log("DISCOVERY", f"Discovered {len(opportunities)} opportunities (remaining quota: {remaining}).")

            for opp in opportunities:
                job_id = self.store.create_job(
                    job_key=opp["job_key"],
                    run_date=opp["run_date"],
                    format_type=opp["format_type"],
                    sport=opp["sport"],
                    title=opp["title"],
                    score=opp["score"],
                    source_payload=opp["payload"],
                )
                created_ids.append(job_id)
                self.process_job(job_id)
        else:
            self.store.log("ORCHESTRATOR", f"Daily limit ({daily_limit}) already reached for {run_date}.")

        return {
            "run_date": run_date,
            "resumed_count": len(resumed),
            "created_job_ids": created_ids,
        }

    def resume_pending_jobs(self) -> list[int]:
        jobs = self.store.get_resumable_jobs(max_retries=3)
        resumed = []
        for j in jobs:
            self.store.log("RESUME", f"Resuming job #{j['id']} from status {j['status']}", job_id=j["id"])
            self.process_job(j["id"])
            resumed.append(j["id"])
        return resumed

    def process_job(self, job_id: int) -> dict[str, Any]:
        job = self.store.get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        work_dir = config.TEMP_DIR / f"job_{job_id}"
        work_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Step A: Script generation
            script = job.get("script")
            if not script or job["status"] in ("DISCOVERED", "FAILED"):
                learned = self.learner.compute_insights()
                script = self.scriptwriter.generate_script(
                    format_type=job["format_type"],
                    title=job["title"],
                    payload=job["source_payload"],
                    learned_hints={
                        "best_narration_style": learned.get("best_narration_style"),
                        "ideal_duration_sec": learned.get("ideal_duration_sec"),
                    },
                )
                self.store.update_job(job_id, script=script, status="SCRIPTED", error_message=None)
                self.store.log("SCRIPT", f"Script generated ({script.get('generated_by')}).", job_id=job_id)

            # Step B: Fact verification & Compliance
            fact_report = verify_script_facts(script, job["source_payload"])
            compliance = check_compliance(script, job["format_type"])
            self.store.update_job(job_id, fact_report=fact_report, compliance=compliance)

            if not fact_report["passed"]:
                self.store.log(
                    "FACT_CHECK",
                    f"Unverified numbers detected {fact_report['unverified_numbers']}; regenerating with deterministic fallback.",
                    level="WARN",
                    job_id=job_id,
                )
                script = self.scriptwriter._deterministic_fallback(
                    job["format_type"], job["title"], job["source_payload"]
                )
                fact_report = verify_script_facts(script, job["source_payload"])
                compliance = check_compliance(script, job["format_type"])
                self.store.update_job(job_id, script=script, fact_report=fact_report, compliance=compliance)

            if compliance["status"] == "REJECTED":
                self.store.update_job(job_id, status="REJECTED_COMPLIANCE", review_status="REJECTED")
                self.store.log("COMPLIANCE", f"Rejected: {compliance['reasons']}", level="WARN", job_id=job_id)
                return self.store.get_job(job_id)

            self.store.update_job(job_id, status="VERIFIED")

            # Step C: TTS Narration & Audio Mixing
            tts_res = synthesize_segments(
                segments=script.get("narration_segments", []),
                out_dir=work_dir / "audio",
                style=script.get("narration_style", "analytical"),
            )
            mixed_wav = mix_audio_track(
                narration_wav=tts_res["combined_audio_path"],
                timed_segments=tts_res["timed_segments"],
                total_duration_sec=tts_res["total_duration_sec"],
                out_wav=work_dir / "mixed_audio.wav",
            )
            self.store.update_job(
                job_id,
                status="NARRATED",
                narration_path=tts_res["combined_audio_path"],
                audio_mix_path=str(mixed_wav) if mixed_wav else None,
                duration_sec=tts_res["total_duration_sec"],
            )
            self.store.log("AUDIO", f"Narration via {tts_res['provider_used']} ({tts_res['total_duration_sec']}s).", job_id=job_id)

            # Step D & E: Render & Mux platform-specific exports (configurable via EXPORT_PLATFORMS)
            date_dir = config.VIDEOS_DIR / job["run_date"]
            date_dir.mkdir(parents=True, exist_ok=True)

            base_props = {
                "title": job["title"],
                "hook": script.get("hook", job["title"]),
                "formatType": job["format_type"],
                "sport": job["sport"],
                "durationSec": tts_res["total_duration_sec"],
                "timedSegments": tts_res["timed_segments"],
                "keyStats": script.get("key_stats", []),
                "payload": job["source_payload"],
            }

            export_platforms = {p.lower() for p in config.EXPORT_PLATFORMS}
            want_shorts = "youtube_shorts" in export_platforms
            want_tiktok = "tiktok" in export_platforms

            final_shorts = None
            final_tiktok = None
            validation: dict[str, Any] = {}

            if want_shorts:
                raw_shorts = work_dir / "remotion_shorts.mp4"
                render_remotion_video(job["format_type"], {**base_props, "platformVariant": "youtube_shorts"}, raw_shorts, work_dir)
                self.store.update_job(job_id, status="RENDERED")

                final_shorts = date_dir / f"predwit_job_{job_id}_{job['format_type']}_shorts.mp4"
                mux_and_encode(raw_shorts, mixed_wav, final_shorts)
                validation = validate_video(final_shorts)
                if not validation.get("valid"):
                    raise RuntimeError(f"YouTube Shorts validation failed: {validation.get('error')}")

            if want_tiktok and (compliance.get("tiktok_eligible") or not want_shorts):
                raw_tt = work_dir / "remotion_tiktok.mp4"
                render_remotion_video(job["format_type"], {**base_props, "platformVariant": "tiktok"}, raw_tt, work_dir)
                self.store.update_job(job_id, status="RENDERED")

                final_tiktok = date_dir / f"predwit_job_{job_id}_{job['format_type']}_tiktok.mp4"
                mux_and_encode(raw_tt, mixed_wav, final_tiktok)
                tt_val = validate_video(final_tiktok)
                if not tt_val.get("valid"):
                    raise RuntimeError(f"TikTok export validation failed: {tt_val.get('error')}")
                if not validation:
                    validation = tt_val

            review_status = "PENDING"
            metadata = {
                "validation": validation,
                "tiktok": {
                    "eligible": compliance.get("tiktok_eligible", False),
                    "title": script.get("tiktok_title", job["title"]),
                    "hashtags": script.get("tiktok_hashtags", []),
                },
                "youtube_shorts": {
                    "eligible": compliance.get("youtube_eligible", True),
                    "title": script.get("youtube_title", job["title"]),
                    "description": script.get("youtube_description", ""),
                },
            }

            self.store.update_job(
                job_id,
                status="COMPLETED",
                review_status=review_status,
                video_tiktok_path=str(final_tiktok) if final_tiktok else None,
                video_shorts_path=str(final_shorts) if final_shorts else None,
                metadata=metadata,
                error_message=None,
            )
            self.store.log("COMPLETED", f"Video ready & validated ({validation.get('duration_sec')}s, {validation.get('size_bytes')} bytes).", job_id=job_id)

            # Cleanup heavy temp artifacts to preserve disk space
            shutil.rmtree(work_dir, ignore_errors=True)

            # Step F1: Automatic Telegram delivery (video + one-tap copy-paste TikTok caption)
            if config.TELEGRAM_AUTO_SEND and self.telegram.is_configured:
                try:
                    fresh_job = self.store.get_job(job_id)
                    tg_res = self.telegram.deliver_job(fresh_job)
                    metadata["telegram"] = tg_res
                    self.store.update_job(job_id, metadata=metadata)
                    self.store.log(
                        "TELEGRAM",
                        f"Sent video & caption to Telegram (msg_id={tg_res.get('video_message_id')}).",
                        job_id=job_id,
                    )
                except Exception as tg_exc:
                    self.store.log(
                        "TELEGRAM",
                        f"Telegram delivery failed (video saved locally): {tg_exc}",
                        level="WARN",
                        job_id=job_id,
                    )

            # Step F2: Optional automatic TikTok publishing (only when explicitly enabled & clean compliance)
            auto_tt = bool(self.store.get_setting("auto_publish_tiktok", False))
            if (
                auto_tt
                and self.tiktok.is_connected
                and compliance.get("status") == "APPROVED_AUTO"
                and compliance.get("tiktok_eligible")
                and final_tiktok
            ):
                try:
                    self.store.update_job(job_id, review_status="APPROVED")
                    mode = str(self.store.get_setting("tiktok_publish_mode", "direct"))
                    privacy = str(self.store.get_setting("tiktok_privacy_level", "PUBLIC_TO_EVERYONE"))
                    self.tiktok.publish_job(job_id, mode=mode, privacy_level=privacy)
                except Exception as pub_exc:
                    self.store.log("TIKTOK_AUTO_PUBLISH", f"Auto-publish failed (video saved in queue): {pub_exc}", level="WARN", job_id=job_id)

            return self.store.get_job(job_id)

        except Exception as exc:
            logger.exception("Job #%s failed", job_id)
            self.store.update_job(
                job_id,
                status="FAILED",
                error_message=str(exc),
                retry_count=int(job.get("retry_count", 0)) + 1,
            )
            self.store.log("ERROR", str(exc), level="ERROR", job_id=job_id)
            return self.store.get_job(job_id)
