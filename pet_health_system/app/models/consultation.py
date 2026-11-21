from datetime import datetime, timedelta
from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.sql import func

from app.database import Base


class ConsultationCode(Base):
    """接诊码：主人生成，兽医使用一次性码建立接诊关系"""
    __tablename__ = "consultation_code"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pet_id = Column(Integer, ForeignKey("pet.id", ondelete="CASCADE"), nullable=False)
    code = Column(String(20), unique=True, nullable=False)  # 6位数字或字母
    used_by = Column(Integer, ForeignKey("sys_user.id", ondelete="SET NULL"))  # 被谁使用过
    used_time = Column(DateTime)  # 使用时间
    expires_at = Column(DateTime, nullable=False)  # 过期时间，生成后30分钟
    create_time = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_cons_code", "code"),
        Index("idx_cons_pet", "pet_id"),
        Index("idx_cons_used", "used_by"),
    )

    def is_valid(self) -> bool:
        """检查是否还有效：未使用 且 未过期"""
        return self.used_time is None and self.used_by is None and datetime.utcnow() < self.expires_at
