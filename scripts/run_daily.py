"""CLI entry point to run the Predwit daily video production pipeline."""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    import static_ffmpeg
    static_ffmpeg.add_paths()
except ImportError:
    pass

import config
from pipeline.orchestrator import ProductionOrchestrator
from pipeline.scheduler import start_blocking_scheduler
from publish.telegram_notifier import TelegramNotifier


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    parser = argparse.ArgumentParser(description="Predwit Viral Content Engine")
    parser.add_argument("--limit", type=int, default=None, help="Override daily video limit")
    parser.add_argument("--platforms", type=str, default=None, help="Comma-separated export platforms (e.g. tiktok)")
    parser.add_argument("--no-telegram", action="store_true", help="Disable Telegram delivery for this run")
    parser.add_argument("--test-telegram", action="store_true", help="Send a test Telegram message and exit")
    parser.add_argument("--schedule", action="store_true", help="Run continuously on daily schedule")
    parser.add_argument("--hour", type=int, default=8, help="Scheduled UTC hour (default: 8)")
    parser.add_argument("--minute", type=int, default=0, help="Scheduled UTC minute (default: 0)")
    args = parser.parse_args()

    if args.test_telegram:
        notifier = TelegramNotifier()
        res = notifier.send_message(
            "✅ Predwit Video Engine is connected! Your daily TikTok videos + copy-paste captions will arrive here."
        )
        print(json.dumps({"ok": True, "message_id": res["result"]["message_id"]}, indent=2))
        return

    if args.platforms:
        config.EXPORT_PLATFORMS = [p.strip() for p in args.platforms.split(",") if p.strip()]
    if args.no_telegram:
        config.TELEGRAM_AUTO_SEND = False

    if args.schedule:
        start_blocking_scheduler(hour=args.hour, minute=args.minute)
    else:
        orch = ProductionOrchestrator()
        result = orch.run_daily(limit_override=args.limit)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
