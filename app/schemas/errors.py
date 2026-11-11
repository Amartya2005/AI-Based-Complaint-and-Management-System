"""Standard error envelope returned by every CCMS error handler."""
from pydantic import BaseModel


class ErrorDetail(BaseModel):
    code: str
    message: str
    status: int
    path: str
    timestamp: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
