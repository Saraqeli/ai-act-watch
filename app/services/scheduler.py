
import logging
import os

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.services.monitoring import check_for_updates


# Configure logging.
logger = logging.getLogger(__name__)


# Monitoring interval in hours.
MONITOR_INTERVAL_HOURS = int(
    os.getenv("MONITOR_INTERVAL_HOURS", "24")
)


# Create the asynchronous scheduler.
scheduler = AsyncIOScheduler(
    timezone="UTC"
)


async def run_scheduled_monitoring():
    """Execute an automated EU AI Act monitoring check."""

    logger.info(
        "Starting scheduled EU AI Act monitoring check."
    )

    try:
        result = await check_for_updates()

        if result["has_changes"]:
            logger.warning(
                "EU AI Act update detected. "
                "Previous checksum: %s | Latest checksum: %s",
                result["previous_checksum"],
                result["latest_checksum"],
            )

        else:
            logger.info(
                "EU AI Act is up to date. "
                "Checksum: %s",
                result["latest_checksum"],
            )

    except Exception:
        logger.exception(
            "Scheduled EU AI Act monitoring failed."
        )


def start_scheduler():
    """Configure and start the monitoring scheduler."""

    if scheduler.running:
        logger.warning(
            "Monitoring scheduler is already running."
        )
        return

    if MONITOR_INTERVAL_HOURS <= 0:
        raise ValueError(
            "MONITOR_INTERVAL_HOURS must be greater than zero."
        )

    scheduler.add_job(
        run_scheduled_monitoring,
        trigger="interval",
        hours=MONITOR_INTERVAL_HOURS,
        id="eu_ai_act_monitoring",
        name="EU AI Act monitoring",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600,
    )

    scheduler.start()

    logger.info(
        "Monitoring scheduler started. "
        "Checks will run every %s hours.",
        MONITOR_INTERVAL_HOURS,
    )


def stop_scheduler():
    """Stop the monitoring scheduler."""

    if scheduler.running:
        scheduler.shutdown(wait=False)

        logger.info(
            "Monitoring scheduler stopped."
        )
