from sqlalchemy import Column, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.sql import func

from app.database import Base


class MedicalRecord(Base):
    __tablename__ = "medical_record"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pet_id = Column(Integer, ForeignKey("pet.id", ondelete="CASCADE"), nullable=False)
    doctor_id = Column(Integer)  # 接诊医生
    visit_date = Column(Date, nullable=False)
    symptom = Column(String(500))
    diagnosis = Column(String(500))
    treatment = Column(Text)
    medicine = Column(String(500))
    cost = Column(Numeric(10, 2), default=0)
    ai_summary = Column(Text)  # 生成过一次就存下来，不用每次都调模型
    create_time = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_med_pet", "pet_id"),
        Index("idx_med_doctor", "doctor_id"),
    )
