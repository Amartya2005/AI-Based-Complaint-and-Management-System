"""Loads the trained department classifier (if any) and serves predictions.

The model is optional: when no trained file exists the app keeps working and
department routing uses the local LLM / keyword fallback instead.
"""
from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any, Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


class DepartmentPredictor:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._bundle: Optional[dict[str, Any]] = None

    @property
    def model_path(self) -> Path:
        return Path(get_settings().ML_MODEL_PATH)

    @property
    def is_loaded(self) -> bool:
        return self._bundle is not None

    @property
    def metadata(self) -> dict[str, Any]:
        if self._bundle is None:
            return {}
        return dict(self._bundle.get("metadata", {}))

    def load(self) -> bool:
        """Load the model from ML_MODEL_PATH. Returns False if unavailable."""
        path = self.model_path
        if not path.is_file():
            return False
        try:
            import joblib

            bundle = joblib.load(path)
            if not isinstance(bundle, dict) or "pipeline" not in bundle:
                logger.warning("Ignoring ML model at %s: unexpected format", path)
                return False
        except Exception as exc:
            logger.warning("Could not load ML model at %s (%s)", path, type(exc).__name__)
            return False
        with self._lock:
            self._bundle = bundle
        return True

    def predict(self, title: str, description: str) -> Optional[tuple[int, float]]:
        """Return (department_id, confidence) or None when no model is loaded."""
        with self._lock:
            bundle = self._bundle
        if bundle is None:
            return None
        pipeline = bundle["pipeline"]
        probabilities = pipeline.predict_proba([f"{title} {description}"])[0]
        best = int(probabilities.argmax())
        return int(pipeline.classes_[best]), float(probabilities[best])


_predictor = DepartmentPredictor()


def get_predictor() -> DepartmentPredictor:
    return _predictor
