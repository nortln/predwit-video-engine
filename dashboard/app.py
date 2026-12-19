"""
Predwit Viral Content Engine — Review, Analytics & Configuration Dashboard API.
"""

import logging
from pathlib import Path
from typing import Any, Optional
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import config
from db.store import EngineStore
from analytics.learner import PerformanceLearner
from pipeline.orchestrator import ProductionOrchestrator
from publish.tiktok_publisher import TikTokPublisher

logger = logging.getLogger(__name__)

app = FastAPI(title="Predwit Viral Content Engine", version="1.0.0")
store = EngineStore()
learner = PerformanceLearner(store)
orchestrator = ProductionOrchestrator(store)
tiktok_pub = TikTokPublisher(store)

STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class ReviewAction(BaseModel):
    review_status: str  # APPROVED | REJECTED | PENDING
    tiktok_title: Optional[str] = None
    tiktok_hashtags: Optional[list[str]] = None
    youtube_title: Optional[str] = None
    youtube_description: Optional[str] = None


class SettingsUpdate(BaseModel):
    daily_limit: Optional[int] = None
    enabled_sports: Optional[list[str]] = None
    enabled_formats: Optional[list[str]] = None
    active_templates: Optional[dict[str, bool]] = None
    auto_publish_tiktok: Optional[bool] = None
    tiktok_publish_mode: Optional[str] = None
    tiktok_privacy_level: Optional[str] = None


class AnalyticsEntry(BaseModel):
    job_id: int
    platform: str
    views: int = 0
    avg_watch_duration: float = 0.0
    retention_pct: float = 0.0
    completion_rate: float = 0.0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    new_followers: int = 0


@app.get("/", response_class=HTMLResponse)
def index():
    html_file = STATIC_DIR / "index.html"
    return html_file.read_text(encoding="utf-8")


@app.get("/api/jobs")
def list_jobs(run_date: Optional[str] = None, status: Optional[str] = None, limit: int = 100):
    return {"jobs": store.list_jobs(run_date=run_date, status=status, limit=limit)}


@app.get("/api/jobs/{job_id}/video")
def stream_video(job_id: int):
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    path_str = job.get("video_shorts_path") or job.get("video_tiktok_path")
    if not path_str or not Path(path_str).exists():
        raise HTTPException(status_code=404, detail="Video file not found")
    return FileResponse(path_str, media_type="video/mp4", filename=Path(path_str).name)


@app.post("/api/jobs/{job_id}/review")
def review_job(job_id: int, body: ReviewAction):
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    metadata = job.get("metadata") or {}
    if body.tiktok_title is not None:
        metadata.setdefault("tiktok", {})["title"] = body.tiktok_title
    if body.tiktok_hashtags is not None:
        metadata.setdefault("tiktok", {})["hashtags"] = body.tiktok_hashtags
    if body.youtube_title is not None:
        metadata.setdefault("youtube_shorts", {})["title"] = body.youtube_title
    if body.youtube_description is not None:
        metadata.setdefault("youtube_shorts", {})["description"] = body.youtube_description

    store.update_job(job_id, review_status=body.review_status, metadata=metadata)
    store.log("REVIEW", f"Job #{job_id} marked {body.review_status}", job_id=job_id)
    return {"job": store.get_job(job_id)}


@app.post("/api/jobs/{job_id}/regenerate")
def regenerate_job(job_id: int):
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    store.update_job(job_id, status="DISCOVERED", script=None, error_message=None, retry_count=0)
    updated = orchestrator.process_job(job_id)
    return {"job": updated}


@app.post("/api/run-daily")
def trigger_daily(limit: Optional[int] = None):
    return orchestrator.run_daily(limit_override=limit)


@app.get("/api/settings")
def get_settings():
    return store.get_all_settings()


@app.post("/api/settings")
def update_settings(body: SettingsUpdate):
    if body.daily_limit is not None:
        store.set_setting("daily_limit", max(1, min(20, body.daily_limit)))
    if body.enabled_sports is not None:
        store.set_setting("enabled_sports", body.enabled_sports)
    if body.enabled_formats is not None:
        store.set_setting("enabled_formats", body.enabled_formats)
    if body.active_templates is not None:
        store.set_setting("active_templates", body.active_templates)
    if body.auto_publish_tiktok is not None:
        store.set_setting("auto_publish_tiktok", body.auto_publish_tiktok)
    if body.tiktok_publish_mode is not None:
        store.set_setting("tiktok_publish_mode", body.tiktok_publish_mode)
    if body.tiktok_privacy_level is not None:
        store.set_setting("tiktok_privacy_level", body.tiktok_privacy_level)
    return store.get_all_settings()


@app.get("/api/analytics")
def get_analytics():
    return {
        "insights": learner.compute_insights(),
        "records": store.list_analytics(limit=100),
    }


@app.post("/api/analytics")
def add_analytics(entry: AnalyticsEntry):
    rec_id = store.record_analytics(entry.job_id, entry.platform, entry.model_dump())
    return {"id": rec_id, "insights": learner.compute_insights()}


@app.post("/api/analytics/import-csv")
async def import_analytics_csv(file: UploadFile = File(...)):
    text = (await file.read()).decode("utf-8")
    count = learner.import_csv(text)
    return {"imported": count, "insights": learner.compute_insights()}


@app.get("/api/logs")
def get_logs(level: Optional[str] = None, limit: int = 120):
    return {"logs": store.list_logs(limit=limit, level=level)}


@app.get("/api/tiktok/status")
def tiktok_status():
    return {
        "configured": tiktok_pub.is_configured,
        "connected": tiktok_pub.is_connected,
        "default_mode": config.TIKTOK_DEFAULT_PUBLISH_MODE,
        "redirect_uri": config.TIKTOK_REDIRECT_URI,
    }


@app.get("/api/tiktok/auth")
def tiktok_auth():
    try:
        return RedirectResponse(tiktok_pub.get_auth_url())
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/tiktok/callback")
def tiktok_callback(code: Optional[str] = None, error: Optional[str] = None):
    if error or not code:
        raise HTTPException(status_code=400, detail=f"TikTok OAuth failed: {error or 'missing code'}")
    tiktok_pub.exchange_code(code)
    store.log("TIKTOK_OAUTH", "Connected official TikTok account via OAuth 2.0.")
    return RedirectResponse("/")


class TikTokPublishRequest(BaseModel):
    mode: str = "inbox"  # inbox | direct
    privacy_level: str = "SELF_ONLY"


@app.post("/api/jobs/{job_id}/publish-tiktok")
def publish_to_tiktok(job_id: int, body: TikTokPublishRequest):
    try:
        return tiktok_pub.publish_job(job_id, mode=body.mode, privacy_level=body.privacy_level)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
