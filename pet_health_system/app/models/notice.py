from sqlalchemy import Column, DateTime, Index, Integer, SmallInteger, String, Text
from sqlalchemy.sql import func

from app.database import Base


class Notice(Base):
    __tablename__ = "notice"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)
    publisher_id = Column(Integer, nullable=False)
    status = Column(SmallInteger, nullable=False, default=1)  # 1 发布 0 草稿
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (Index("idx_notice_status", "status"),)
