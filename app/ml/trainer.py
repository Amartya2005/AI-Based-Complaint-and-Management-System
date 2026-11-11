"""Trains the department classifier from complaints that have a department."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.complaint import Complaint

logger = logging.getLogger(__name__)


def train(db: Session) -> dict[str, Any]:
    """Fit TF-IDF + logistic regression and save it to ML_MODEL_PATH."""
    import joblib
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline

    from app.ml.predictor import get_predictor

    settings = get_settings()
    rows = (
        db.query(Complaint.title, Complaint.description, Complaint.department_id)
        .filter(Complaint.department_id.isnot(None))
        .all()
    )
    texts = [f"{title} {description}" for title, description, _ in rows]
    labels = [int(department_id) for _, _, department_id in rows]

    if len(texts) < settings.ML_MIN_TRAINING_SAMPLES:
        return {
            "status": "skipped",
            "reason": "insufficient_data",
            "samples": len(texts),
            "required": settings.ML_MIN_TRAINING_SAMPLES,
        }
    if len(set(labels)) < 2:
        return {"status": "skipped", "reason": "need_at_least_two_departments", "samples": len(texts)}

    pipeline = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
        ]
    )
    pipeline.fit(texts, labels)
    train_accuracy = float(pipeline.score(texts, labels))

    metadata = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "samples": len(texts),
        "classes": sorted(set(labels)),
        "train_accuracy": round(train_accuracy, 4),
    }
    path = Path(settings.ML_MODEL_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "metadata": metadata}, path)
    get_predictor().load()

    logger.info("Trained department classifier on %s samples", len(texts))
    return {"status": "trained", **metadata}
