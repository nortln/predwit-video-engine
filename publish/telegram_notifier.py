"""
Telegram Bot Video & Caption Delivery for Predwit Viral Content Engine.
Sends rendered 9:16 TikTok MP4s directly to your Telegram chat (up to 50 MB,
100% free via Telegram Bot API) along with a clean, one-tap copy-paste caption
+ hashtags ready for TikTok.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import Any, Optional

import requests

# Allow running directly as a script: python -m publish.telegram_notifier --test
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"
MAX_VIDEO_BYTES = 49 * 1024 * 1024  # Telegram Bot API sendVideo limit is 50 MB
MAX_CAPTION_CHARS = 1024


def build_tiktok_caption(job: dict[str, Any]) -> str:
    """Build a clean, copy-paste-ready TikTok caption with hashtags."""
    meta = job.get("metadata") or {}
    script = job.get("script") or {}
    tt_meta = meta.get("tiktok") or {}

    title = (tt_meta.get("title") or script.get("tiktok_title") or job.get("title") or "").strip()
    hashtags = tt_meta.get("hashtags") or script.get("tiktok_hashtags") or ["#predwit", "#sportsanalytics"]

    clean_tags: list[str] = []
    seen: set[str] = set()
    for tag in hashtags:
        t = str(tag).strip()
        if not t:
            continue
        if not t.startswith("#"):
            t = f"#{t}"
        low = t.lower()
        if low not in seen:
            seen.add(low)
            clean_tags.append(t)

    # Avoid duplicating hashtags already inside the title
    missing_tags = [t for t in clean_tags if t.lower() not in title.lower()]
    if missing_tags:
        caption = f"{title}\n\n{' '.join(missing_tags)}"
    else:
        caption = title

    return caption.strip()[:MAX_CAPTION_CHARS]


def build_video_summary_caption(job: dict[str, Any]) -> str:
    """Short header attached to the video itself so you know what each clip is."""
    fmt = (job.get("format_type") or "video").replace("_", " ").title()
    sport = (job.get("sport") or "sports").title()
    dur = job.get("duration_sec")
    dur_str = f" • {dur:.1f}s" if isinstance(dur, (int, float)) else ""
    header = f"🎬 Predwit Daily TikTok | {sport} • {fmt}{dur_str}"
    tt_caption = build_tiktok_caption(job)
    combined = f"{header}\n\n{tt_caption}"
    return combined[:MAX_CAPTION_CHARS]


class TelegramNotifier:
    """Zero-cost Telegram Bot API client for sending finished videos + captions."""

    def __init__(
        self,
        bot_token: Optional[str] = None,
        chat_id: Optional[str] = None,
        timeout: int = 120,
    ):
        self.bot_token = (bot_token if bot_token is not None else config.TELEGRAM_BOT_TOKEN).strip()
        self.chat_id = (chat_id if chat_id is not None else config.TELEGRAM_CHAT_ID).strip()
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    def _url(self, method: str) -> str:
        return f"{TELEGRAM_API_BASE}/bot{self.bot_token}/{method}"

    def send_message(self, text: str, disable_preview: bool = True) -> dict[str, Any]:
        if not self.is_configured:
            raise RuntimeError("Telegram is not configured (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID).")
        payload = {
            "chat_id": self.chat_id,
            "text": text[:4096],
            "disable_web_page_preview": disable_preview,
        }
        resp = requests.post(self._url("sendMessage"), json=payload, timeout=30)
        data = resp.json()
        if not resp.ok or not data.get("ok"):
            raise RuntimeError(f"Telegram sendMessage failed ({resp.status_code}): {data}")
        return data

    def send_video(
        self,
        video_path: Path | str,
        caption: str = "",
        duration_sec: Optional[float] = None,
        width: int = config.VIDEO_WIDTH,
        height: int = config.VIDEO_HEIGHT,
        retries: int = 2,
    ) -> dict[str, Any]:
        if not self.is_configured:
            raise RuntimeError("Telegram is not configured (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID).")

        path = Path(video_path)
        if not path.exists():
            raise FileNotFoundError(f"Video file not found: {path}")

        size_bytes = path.stat().st_size
        if size_bytes > MAX_VIDEO_BYTES:
            raise RuntimeError(
                f"Video {path.name} is {size_bytes / (1024 * 1024):.1f} MB, exceeding Telegram's 50 MB Bot API limit."
            )

        form_data: dict[str, Any] = {
            "chat_id": self.chat_id,
            "supports_streaming": "true",
            "width": str(width),
            "height": str(height),
        }
        if caption:
            form_data["caption"] = caption[:MAX_CAPTION_CHARS]
        if duration_sec:
            form_data["duration"] = str(int(round(duration_sec)))

        last_err: Optional[Exception] = None
        for attempt in range(1, retries + 2):
            try:
                with path.open("rb") as fh:
                    files = {"video": (path.name, fh, "video/mp4")}
                    resp = requests.post(
                        self._url("sendVideo"),
                        data=form_data,
                        files=files,
                        timeout=self.timeout,
                    )
                data = resp.json()
                if resp.ok and data.get("ok"):
                    return data
                last_err = RuntimeError(f"Telegram sendVideo failed ({resp.status_code}): {data}")
            except Exception as exc:
                last_err = exc
            if attempt <= retries:
                wait = attempt * 3
                logger.warning("Telegram sendVideo attempt %s failed (%s); retrying in %ss...", attempt, last_err, wait)
                time.sleep(wait)

        raise RuntimeError(f"Telegram sendVideo failed after retries: {last_err}")

    def deliver_job(self, job: dict[str, Any]) -> dict[str, Any]:
        """
        Send a completed video job to Telegram:
          1. Sends the MP4 video (prefers TikTok export, falls back to Shorts export)
          2. Sends a standalone copy-pasteable TikTok caption message right below it
        """
        video_path_str = job.get("video_tiktok_path") or job.get("video_shorts_path")
        if not video_path_str:
            raise RuntimeError(f"Job #{job.get('id')} has no rendered video path to send.")

        video_path = Path(video_path_str)
        video_caption = build_video_summary_caption(job)
        copy_caption = build_tiktok_caption(job)

        video_resp = self.send_video(
            video_path=video_path,
            caption=video_caption,
            duration_sec=job.get("duration_sec"),
        )
        # Send the pure TikTok caption as its own message so one tap copies it cleanly
        caption_resp = self.send_message(copy_caption)

        msg_id = (video_resp.get("result") or {}).get("message_id")
        cap_msg_id = (caption_resp.get("result") or {}).get("message_id")
        logger.info("Delivered job #%s to Telegram (video msg_id=%s, caption msg_id=%s)", job.get("id"), msg_id, cap_msg_id)
        return {
            "delivered": True,
            "video_message_id": msg_id,
            "caption_message_id": cap_msg_id,
            "video_file": video_path.name,
            "caption": copy_caption,
        }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Test Telegram Bot delivery for Predwit Video Engine")
    parser.add_argument("--test", action="store_true", help="Send a test message to verify bot token & chat ID")
    parser.add_argument("--video", type=str, default=None, help="Optional MP4 path to test sending a video")
    parser.add_argument("--caption", type=str, default="Predwit Video Engine test caption #predwit", help="Caption for --video")
    args = parser.parse_args()

    notifier = TelegramNotifier()
    if not notifier.is_configured:
        print("ERROR: Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in video_engine/.env first.")
        sys.exit(1)

    if args.video:
        res = notifier.send_video(args.video, caption=args.caption)
        print(f"Video sent successfully! message_id={res['result']['message_id']}")
    else:
        res = notifier.send_message(
            "✅ Predwit Video Engine is connected! Your daily TikTok videos + copy-paste captions will arrive here."
        )
        print(f"Test message sent successfully! message_id={res['result']['message_id']}")


if __name__ == "__main__":
    main()
