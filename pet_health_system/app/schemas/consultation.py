import json
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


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
    template: Literal["cat", "dog", "rabbit", "default"] = "default"
    fur_color: str = Field(default="default", pattern=r"^(default|#[0-9a-fA-F]{6})$")
    ear_style: Literal["default", "long", "short", "floppy"] = "default"
    collar_color: str = Field(default="default", pattern=r"^(default|#[0-9a-fA-F]{6})$")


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
    model_config = ConfigDict(from_attributes=True)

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

    @field_validator("details", mode="before")
    @classmethod
    def decode_details(cls, value):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                return None
        return value if isinstance(value, dict) else None


class OperationLogPage(BaseModel):
    items: list[OperationLogOut]
    total: int


class PetTimelineItemOut(BaseModel):
    """健康时间轴项目"""
    id: int
    type: str  # vaccination / medical / deworming / weight
    title: str
    date: datetime
    source: str  # owner_record / doctor_record
    content: Optional[str]
    next_reminder: Optional[str] = None  # 仅疫苗类显示下次提醒
