from sqlalchemy import Column, Date, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.sql import func

from app.database import Base


class VaccineRecord(Base):
    __tablename__ = "vaccine_record"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pet_id = Column(Integer, ForeignKey("pet.id", ondelete="CASCADE"), nullable=False)
    vaccine_name = Column(String(100), nullable=False)
    vaccinate_date = Column(Date, nullable=False)
    next_date = Column(Date)  # 下次接种日期，定时任务就扫这个字段
    hospital = Column(String(100))
    batch_no = Column(String(50))
    operator_id = Column(Integer)  # 谁登记的
    remark = Column(String(500))
    create_time = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_vac_pet", "pet_id"),
        Index("idx_vac_next_date", "next_date"),
    )
