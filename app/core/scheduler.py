"""
APScheduler jobs for CCMS, including weekly ML retrain.

Jobs are registered from the FastAPI lifespan. Under `uvicorn --reload` the
reloader parent never imports the app, so only the worker process runs them.
When running several API workers, set SCHEDULER_ENABLED=false on all but one.
"""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.ml.trainer import train as train_model

logger = logging.getLogger(__name__)


def retrain_model_if_sufficient() -> dict:
    """Weekly job: retrain the department classifier if >=50 complaints with dept.
    Called by APScheduler.
    """
    db: Session = SessionLocal()
    try:
        # Count complaints with dept assigned
        from app.models.complaint import Complaint
        count = db.query(Complaint).filter(Complaint.department_id.isnot(None)).count()
        if count >= get_settings().ML_MIN_TRAINING_SAMPLES:
            logger.info("Weekly ML retrain: sufficient data (%s), starting train", count)
            result = train_model(db)
            logger.info("Weekly ML retrain result: %s", result)
            return result
        else:
            logger.info("Weekly ML retrain skipped: only %s samples with department", count)
            return {"status": "skipped", "count": count, "reason": "insufficient_data"}
    except Exception as exc:
        logger.error("Weekly ML retrain failed", exc_info=exc)
        return {"status": "error", "error": str(exc)}
    finally:
        db.close()


def start_scheduler(scheduler: BackgroundScheduler) -> None:
    """Register the weekly Sunday 2am ML retrain job."""

    scheduler.add_job(
        retrain_model_if_sufficient,
        "cron",
        day_of_week="sun",
        hour=2,
        minute=0,
        id="weekly_ml_retrain",
        replace_existing=True,
    )
    logger.info("Registered weekly ML retrain job (Sundays 02:00)")
