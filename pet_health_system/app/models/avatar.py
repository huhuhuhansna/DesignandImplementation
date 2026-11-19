from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.sql import func

from app.database import Base


class PetAvatarConfig(Base):
    """宠物头像配置：3D 形象参数"""
    __tablename__ = "pet_avatar_config"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pet_id = Column(Integer, ForeignKey("pet.id", ondelete="CASCADE"), unique=True, nullable=False)

    # 基础选择
    template = Column(String(20), default="cat")  # cat / dog / default
    photo_path = Column(String(255))  # 保存裁剪后的宠物照片路径

    # 毛色和配件
    fur_color = Column(String(20), default="default")  # 毛色代码
    ear_style = Column(String(20), default="default")  # 耳朵样式
    collar_color = Column(String(20), default="default")  # 项圈颜色

    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("idx_avatar_pet", "pet_id"),
    )
