from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ConsultationCodeGenIn(BaseModel):
    """生成接诊码请求"""
    pet_id: int


class ConsultationCodeOut(BaseModel):
    """接诊码响应"""
    id: int
    code: str
    pet_id: int
    expires_at: datetime
    is_valid: bool = True


class ConsultationCodeUseIn(BaseModel):
    """医生使用接诊码请求"""
    code: str


class AvatarConfigIn(BaseModel):
    """头像配置请求"""
    template: str = Field(default="cat", description="cat/dog/default")
    photo_path: Optional[str] = None
    fur_color: str = Field(default="default")
    ear_style: str = Field(default="default")
    collar_color: str = Field(default="default")


class AvatarConfigOut(BaseModel):
    """头像配置响应"""
    id: int
    pet_id: int
    template: str
    photo_path: Optional[str]
    fur_color: str
    ear_style: str
    collar_color: str
    update_time: datetime

    class Config:
        from_attributes = True


class OperationLogOut(BaseModel):
    """操作日志响应"""
    id: int
    user_id: int
    action: str
    resource_type: str
    resource_id: Optional[int]
    pet_id: Optional[int]
    details: Optional[dict]
    status: str
    reason: Optional[str]
    create_time: datetime

    class Config:
        from_attributes = True


class PetTimelineItemOut(BaseModel):
    """健康时间轴项目"""
    id: int
    type: str  # vaccination / medical / deworming / weight
    title: str
    date: datetime
    source: str  # owner_record / doctor_record
    content: Optional[str]
    next_reminder: Optional[str] = None  # 仅疫苗类显示下次提醒
