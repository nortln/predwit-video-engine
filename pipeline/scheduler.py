"""
Automated Daily Scheduler (APScheduler + Windows Task Scheduler support).
"""

import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from pipeline.orchestrator import ProductionOrchestrator

logger = logging.getLogger(__name__)


def start_blocking_scheduler(hour: int = 8, minute: int = 0) -> None:
    orchestrator = ProductionOrchestrator()
    # Resume any missed/interrupted jobs immediately on startup
    orchestrator.resume_pending_jobs()

    scheduler = BlockingScheduler()
    scheduler.add_job(orchestrator.run_daily, "cron", hour=hour, minute=minute, id="predwit_daily_video")
    logger.info("Predwit Video Scheduler running daily at %02d:%02d UTC.", hour, minute)
    scheduler.start()
