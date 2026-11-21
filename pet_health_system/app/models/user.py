from sqlalchemy import Column, DateTime, Index, Integer, SmallInteger, String
from sqlalchemy.sql import func

from app.database import Base


class User(Base):
    __tablename__ = "sys_user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)  # 存带盐 PBKDF2，兼容旧版 SHA-256
    real_name = Column(String(50))
    phone = Column(String(20))
    role = Column(String(20), nullable=False, default="owner")  # owner / doctor / admin
    enable = Column(SmallInteger, nullable=False, default=1)  # 1 启用 0 禁用
    create_time = Column(DateTime, server_default=func.now())

    __table_args__ = (Index("idx_user_role", "role"),)
