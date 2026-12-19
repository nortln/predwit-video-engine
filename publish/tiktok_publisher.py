"""
Official TikTok Content Posting API v2 Integration ($0 / Free).
Supports:
  - OAuth 2.0 authorization URL + code exchange + token refresh
  - Uploading approved TikTok-safe MP4s via FILE_UPLOAD:
      * mode="inbox"  -> /v2/post/publish/inbox/video/init/ (uploads to TikTok Drafts/Inbox)
      * mode="direct" -> /v2/post/publish/video/init/ (direct post; requires audited video.publish scope)
Never uses unofficial browser automation or private APIs.
"""

import logging
import math
import time
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlencode
import requests
import config
from db.store import EngineStore

logger = logging.getLogger(__name__)

TIKTOK_AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"
TIKTOK_TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
TIKTOK_INBOX_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
TIKTOK_DIRECT_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/video/init/"
TIKTOK_STATUS_URL = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"

CHUNK_SIZE = 10 * 1024 * 1024  # 10 MB


class TikTokPublisher:
    def __init__(self, store: EngineStore):
        self.store = store

    @property
    def is_configured(self) -> bool:
        return bool(config.TIKTOK_CLIENT_KEY and config.TIKTOK_CLIENT_SECRET)

    @property
    def is_connected(self) -> bool:
        tokens = self.store.get_setting("tiktok_tokens") or {}
        return bool(tokens.get("access_token") or tokens.get("refresh_token"))

    def get_auth_url(self, state: str = "predwit_tiktok") -> str:
        if not self.is_configured:
            raise RuntimeError("Set TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET in video_engine/.env first.")
        params = {
            "client_key": config.TIKTOK_CLIENT_KEY,
            "scope": "user.info.basic,video.upload,video.publish",
            "response_type": "code",
            "redirect_uri": config.TIKTOK_REDIRECT_URI,
            "state": state,
        }
        return f"{TIKTOK_AUTH_URL}?{urlencode(params)}"

    def exchange_code(self, code: str) -> dict[str, Any]:
        resp = requests.post(
            TIKTOK_TOKEN_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_key": config.TIKTOK_CLIENT_KEY,
                "client_secret": config.TIKTOK_CLIENT_SECRET,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": config.TIKTOK_REDIRECT_URI,
            },
            timeout=20,
        )
        data = resp.json()
        if resp.status_code != 200 or not data.get("access_token"):
            raise RuntimeError(f"TikTok OAuth exchange failed: {data}")
        data["expires_at"] = time.time() + int(data.get("expires_in", 86400)) - 120
        self.store.set_setting("tiktok_tokens", data)
        return data

    def _get_valid_access_token(self) -> str:
        tokens = self.store.get_setting("tiktok_tokens") or {}
        if not tokens:
            raise RuntimeError("TikTok is not connected. Authorize via Dashboard -> Connect TikTok.")

        if time.time() < float(tokens.get("expires_at", 0)) and tokens.get("access_token"):
            return tokens["access_token"]

        refresh_token = tokens.get("refresh_token")
        if not refresh_token:
            raise RuntimeError("TikTok token expired and no refresh_token is available. Re-authorize.")

        resp = requests.post(
            TIKTOK_TOKEN_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_key": config.TIKTOK_CLIENT_KEY,
                "client_secret": config.TIKTOK_CLIENT_SECRET,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            timeout=20,
        )
        new_data = resp.json()
        if resp.status_code != 200 or not new_data.get("access_token"):
            raise RuntimeError(f"TikTok token refresh failed: {new_data}")
        new_data["expires_at"] = time.time() + int(new_data.get("expires_in", 86400)) - 120
        self.store.set_setting("tiktok_tokens", new_data)
        return new_data["access_token"]

    def publish_job(self, job_id: int, mode: str = "inbox", privacy_level: str = "SELF_ONLY") -> dict[str, Any]:
        """
        Upload an approved TikTok-safe MP4 to TikTok via official Content Posting API v2.
        mode='inbox' sends to TikTok Drafts/Inbox (recommended); mode='direct' posts directly.
        """
        job = self.store.get_job(job_id)
        if not job:
            raise ValueError(f"Job #{job_id} not found")
        if job.get("review_status") != "APPROVED":
            raise RuntimeError(f"Job #{job_id} must be APPROVED before publishing (current: {job.get('review_status')}).")
        if job.get("tiktok_publish_status") in ("PUBLISHED", "INBOX_UPLOADED"):
            raise RuntimeError(f"Job #{job_id} was already uploaded to TikTok ({job.get('tiktok_publish_id')}).")

        video_path = Path(job.get("video_tiktok_path") or "")
        if not video_path.exists():
            raise RuntimeError(f"TikTok-safe MP4 not found for Job #{job_id}: {video_path}")

        access_token = self._get_valid_access_token()
        file_size = video_path.stat().st_size
        total_chunks = max(1, math.ceil(file_size / CHUNK_SIZE))
        chunk_size = file_size if total_chunks == 1 else CHUNK_SIZE

        tt_meta = (job.get("metadata") or {}).get("tiktok") or {}
        caption = tt_meta.get("title") or job["title"]

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        }
        source_info = {
            "source": "FILE_UPLOAD",
            "video_size": file_size,
            "chunk_size": chunk_size,
            "total_chunk_count": total_chunks,
        }

        if mode == "direct":
            init_url = TIKTOK_DIRECT_INIT_URL
            body: dict[str, Any] = {
                "post_info": {
                    "title": caption[:2200],
                    "privacy_level": privacy_level,
                    "disable_duet": False,
                    "disable_comment": False,
                    "disable_stitch": False,
                },
                "source_info": source_info,
            }
        else:
            init_url = TIKTOK_INBOX_INIT_URL
            body = {"source_info": source_info}

        init_resp = requests.post(init_url, headers=headers, json=body, timeout=25).json()
        err = init_resp.get("error", {})
        if err.get("code") not in (None, "ok"):
            raise RuntimeError(f"TikTok init failed: {init_resp}")

        data = init_resp.get("data") or {}
        upload_url = data.get("upload_url")
        publish_id = data.get("publish_id")
        if not upload_url or not publish_id:
            raise RuntimeError(f"TikTok init missing upload_url/publish_id: {init_resp}")

        # Upload video chunks
        with video_path.open("rb") as f:
            for idx in range(total_chunks):
                start = idx * chunk_size
                chunk = f.read(chunk_size)
                end = start + len(chunk) - 1
                up_resp = requests.put(
                    upload_url,
                    headers={
                        "Content-Type": "video/mp4",
                        "Content-Range": f"bytes {start}-{end}/{file_size}",
                        "Content-Length": str(len(chunk)),
                    },
                    data=chunk,
                    timeout=120,
                )
                if up_resp.status_code not in (200, 201, 206):
                    raise RuntimeError(f"TikTok chunk upload failed ({up_resp.status_code}): {up_resp.text}")

        status_label = "PUBLISHED" if mode == "direct" else "INBOX_UPLOADED"
        self.store.update_job(
            job_id,
            tiktok_publish_status=status_label,
            tiktok_publish_id=publish_id,
        )
        self.store.log("TIKTOK_PUBLISH", f"Job #{job_id} uploaded via {mode} mode (publish_id={publish_id}).", job_id=job_id)
        return {"job_id": job_id, "mode": mode, "publish_id": publish_id, "status": status_label}

    def fetch_publish_status(self, publish_id: str) -> dict[str, Any]:
        access_token = self._get_valid_access_token()
        resp = requests.post(
            TIKTOK_STATUS_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            json={"publish_id": publish_id},
            timeout=20,
        )
        return resp.json()
