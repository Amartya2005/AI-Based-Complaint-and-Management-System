from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.auth.dependencies import require_roles
from app.dependencies import get_db
from app.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models.complaint import Complaint
from app.models.department import Department
from app.models.user import User, UserRole

router = APIRouter(prefix="/departments", tags=["Departments"])
admin_router = APIRouter(prefix="/admin/departments", tags=["Admin: Departments"])


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str
    description: Optional[str] = None
    head_staff_id: Optional[int] = None
    created_at: datetime


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    code: str = Field(min_length=1, max_length=50)
    description: Optional[str] = Field(default=None, max_length=2000)
    head_staff_id: Optional[int] = None


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    code: Optional[str] = Field(default=None, min_length=1, max_length=50)
    description: Optional[str] = Field(default=None, max_length=2000)
    head_staff_id: Optional[int] = None


@router.get("/", response_model=List[DepartmentOut], summary="List all departments")
def list_departments(db: Session = Depends(get_db)):
    """Return all departments. No authentication required — used to populate dropdowns."""
    return db.query(Department).order_by(Department.name).all()


def _validate_head(db: Session, head_staff_id: Optional[int]) -> None:
    if head_staff_id is None:
        return
    head = db.query(User).filter(User.id == head_staff_id, User.role == UserRole.STAFF).first()
    if head is None:
        raise BadRequestException("head_staff_id must reference a STAFF user", "INVALID_HEAD_STAFF")


def _ensure_unique(db: Session, name: Optional[str], code: Optional[str], exclude_id: Optional[int] = None) -> None:
    for column, value in ((Department.name, name), (Department.code, code)):
        if value is None:
            continue
        query = db.query(Department).filter(column == value)
        if exclude_id is not None:
            query = query.filter(Department.id != exclude_id)
        if query.first():
            raise ConflictException(f"A department with {column.key} '{value}' already exists", "DEPARTMENT_EXISTS")


@admin_router.post("/", response_model=DepartmentOut, status_code=201, summary="Create a department (ADMIN only)")
def create_department(
    data: DepartmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
):
    name, code = data.name.strip(), data.code.strip().upper()
    _ensure_unique(db, name, code)
    _validate_head(db, data.head_staff_id)
    department = Department(name=name, code=code, description=data.description, head_staff_id=data.head_staff_id)
    db.add(department)
    db.commit()
    db.refresh(department)
    return department


@admin_router.patch("/{department_id}", response_model=DepartmentOut, summary="Update a department (ADMIN only)")
def update_department(
    department_id: int,
    data: DepartmentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
):
    department = db.query(Department).filter(Department.id == department_id).first()
    if department is None:
        raise NotFoundException("Department not found", "DEPARTMENT_NOT_FOUND")
    changes = data.model_dump(exclude_unset=True)
    if "name" in changes:
        changes["name"] = changes["name"].strip()
    if "code" in changes:
        changes["code"] = changes["code"].strip().upper()
    _ensure_unique(db, changes.get("name"), changes.get("code"), exclude_id=department_id)
    if "head_staff_id" in changes:
        _validate_head(db, changes["head_staff_id"])
    for field, value in changes.items():
        setattr(department, field, value)
    db.commit()
    db.refresh(department)
    return department


@admin_router.delete("/{department_id}", status_code=204, summary="Delete an unused department (ADMIN only)")
def delete_department(
    department_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
):
    department = db.query(Department).filter(Department.id == department_id).first()
    if department is None:
        raise NotFoundException("Department not found", "DEPARTMENT_NOT_FOUND")
    in_use = (
        db.query(Complaint.id).filter(Complaint.department_id == department_id).first()
        or db.query(User.id).filter(User.department_id == department_id).first()
    )
    if in_use:
        raise ConflictException(
            "Department is referenced by users or complaints and cannot be deleted",
            "DEPARTMENT_IN_USE",
        )
    db.delete(department)
    db.commit()
    return None
