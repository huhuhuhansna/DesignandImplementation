from sqlalchemy import Column, Date, DateTime, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.sql import func

from app.database import Base


class Pet(Base):
    __tablename__ = "pet"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    species = Column(String(20), nullable=False, default="猫")
    breed = Column(String(50))
    sex = Column(String(10), default="未知")
    birthday = Column(Date)
    weight = Column(Numeric(5, 2))
    photo = Column(String(255))  # 存 /static/photos/xxx.jpg 这种相对路径
    owner_id = Column(Integer, ForeignKey("sys_user.id"), nullable=False)  # 所属主人
    doctor_id = Column(Integer, ForeignKey("sys_user.id"))  # 接诊医生，可能还没分配
    doctor_assigned_time = Column(DateTime)  # 接诊医生分配时间
    remark = Column(String(500))
    create_time = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_pet_owner", "owner_id"),
        Index("idx_pet_doctor", "doctor_id"),
    )
