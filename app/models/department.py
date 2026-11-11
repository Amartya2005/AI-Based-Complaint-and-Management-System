from sqlalchemy import Column, BigInteger, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database import Base, BigIntPK


class Department(Base):
    __tablename__ = "departments"

    id = Column(BigIntPK, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    # users.department_id -> departments.id and this column form a cycle, so the
    # constraint is added with ALTER TABLE after both tables exist.
    head_staff_id = Column(
        BigInteger,
        ForeignKey("users.id", use_alter=True, name="fk_departments_head_staff_id"),
        nullable=True,
    )
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
