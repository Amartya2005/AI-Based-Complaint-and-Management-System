"""Admin endpoints for the optional department classifier."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.dependencies import require_roles
from app.dependencies import get_db
from app.ml.predictor import get_predictor
from app.ml.trainer import train
from app.models.department import Department
from app.models.user import User, UserRole

router = APIRouter(prefix="/admin/ml", tags=["Admin: ML"])


class PredictRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str = Field(min_length=1, max_length=10000)


@router.get("/status", summary="Classifier status (ADMIN only)")
def ml_status(_: User = Depends(require_roles(UserRole.ADMIN))):
    predictor = get_predictor()
    return {
        "loaded": predictor.is_loaded,
        "model_path": str(predictor.model_path),
        "metadata": predictor.metadata,
    }


@router.post("/retrain", summary="Retrain the department classifier now (ADMIN only)")
def ml_retrain(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
):
    return train(db)


@router.post("/predict", summary="Predict a department for some text (ADMIN only)")
def ml_predict(
    data: PredictRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
):
    prediction = get_predictor().predict(data.title, data.description)
    if prediction is None:
        return {"available": False, "department_id": None, "department_name": None, "confidence": None}
    department_id, confidence = prediction
    department = db.query(Department).filter(Department.id == department_id).first()
    return {
        "available": True,
        "department_id": department_id,
        "department_name": department.name if department else None,
        "confidence": round(confidence, 4),
    }
