from sqlalchemy import Column, Date, DateTime, ForeignKey, Index, Integer, SmallInteger, String
from sqlalchemy.sql import func

from app.database import Base


class Reminder(Base):
    __tablename__ = "reminder"

    id = Column(Integer, primary_key=True, autoincrement=True)
    # pet 删除时提醒跟着删，不留孤儿数据
    pet_id = Column(Integer, ForeignKey("pet.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("sys_user.id"), nullable=False)  # 提醒发给谁
    type = Column(String(20), nullable=False, default="vaccine")  # vaccine / checkup / other
    title = Column(String(100), nullable=False)
    content = Column(String(500))
    remind_date = Column(Date, nullable=False)
    status = Column(SmallInteger, nullable=False, default=0)  # 0 未读 1 已读
    source = Column(String(20), nullable=False, default="manual")  # manual 手动 / auto 定时生成
    source_id = Column(Integer)  # 定时提醒对应的疫苗记录 id，用来去重
    create_time = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_rem_user", "user_id"),
        Index("idx_rem_date_status", "remind_date", "status"),
        Index("idx_rem_source_id", "source_id"),
    )
