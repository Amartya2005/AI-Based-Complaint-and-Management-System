from sqlalchemy import Column, BigInteger, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base, BigIntPK


class Attachment(Base):
    __tablename__ = "attachments"

    id = Column(BigIntPK, primary_key=True, autoincrement=True)
    complaint_id = Column(BigInteger, ForeignKey("complaints.id"), nullable=False)
    filename = Column(String(255), nullable=False)          # stored (uuid) name on disk
    original_name = Column(String(255), nullable=False)     # name as uploaded
    size_bytes = Column(Integer, nullable=False, default=0)
    mime_type = Column(String(255), nullable=False, default="application/octet-stream")
    uploaded_by = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    file_url = Column(String(1000), nullable=False)          # kept for backwards compatibility
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    uploaded_at = Column(DateTime, server_default=func.now(), nullable=False)

    # Relationships
    complaint = relationship("Complaint", back_populates="attachments")
    uploaded_by_user = relationship("User", foreign_keys=[uploaded_by])
