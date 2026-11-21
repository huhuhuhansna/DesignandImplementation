from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class WeightRecord(Base):
    __tablename__ = "weight_record"
    id = Column(Integer, primary_key=True)
    pet_id = Column(Integer, ForeignKey("pet.id", ondelete="CASCADE"), nullable=False)
    measured_date = Column(Date, nullable=False)
    weight = Column(Numeric(5, 2), nullable=False)
    note = Column(String(500), nullable=False, default="")
    __table_args__ = (
        UniqueConstraint("pet_id", "measured_date", name="uq_weight_record_pet_date"),
    )


class CareTask(Base):
    __tablename__ = "care_task"
    id = Column(Integer, primary_key=True)
    pet_id = Column(Integer, ForeignKey("pet.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("sys_user.id", ondelete="SET NULL"))
    kind = Column(String(20), nullable=False)
    title = Column(String(100), nullable=False)
    instruction = Column(String(500), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    review_note = Column(String(500))
    reviewed_at = Column(DateTime)
    status = Column(String(20), nullable=False, default="active")
    checkins = relationship("CareCheckin", order_by="CareCheckin.check_date")


class CareCheckin(Base):
    __tablename__ = "care_checkin"
    id = Column(Integer, primary_key=True)
    task_id = Column(Integer, ForeignKey("care_task.id", ondelete="CASCADE"), nullable=False)
    check_date = Column(Date, nullable=False)
    note = Column(String(500), nullable=False, default="")
    __table_args__ = (
        UniqueConstraint("task_id", "check_date", name="uq_care_checkin_task_date"),
    )
