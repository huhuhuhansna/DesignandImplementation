from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.sql import func

from app.database import Base


class OperationLog(Base):
    """操作日志：记录关键事件（授权、接诊、病历、疫苗）"""
    __tablename__ = "operation_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("sys_user.id", ondelete="CASCADE"), nullable=False)  # 执行者
    action = Column(String(50), nullable=False)  # 操作类型
    # 如：auth_generate / auth_use / medical_create / vaccine_create / reminder_generate

    resource_type = Column(String(30), nullable=False)  # 资源类型
    # 如：pet / medical_record / vaccine_record / reminder

    resource_id = Column(Integer)  # 关联的资源 id
    pet_id = Column(Integer, ForeignKey("pet.id", ondelete="SET NULL"))  # 涉及的宠物 id，便于查询

    details = Column(Text)  # 变更详情（JSON格式）如 {"code": "ABC123", "pet_name": "团子"}
    status = Column(String(20), default="success")  # success / failed
    reason = Column(String(200))  # 失败原因

    create_time = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_log_user", "user_id"),
        Index("idx_log_pet", "pet_id"),
        Index("idx_log_action", "action"),
        Index("idx_log_time", "create_time"),
    )
