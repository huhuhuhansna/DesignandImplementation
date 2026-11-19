from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LoginIn(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    real_name: Optional[str] = None
    role: str
    phone: Optional[str] = None


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=64)
    real_name: Optional[str] = None
    phone: Optional[str] = None
    role: str = "owner"


class UserAdminOut(UserOut):
    """管理员列表多带两个字段"""
    enable: int = 1
    create_time: Optional[str] = None


class UserUpdate(BaseModel):
    real_name: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[str] = None
    enable: Optional[int] = None
    password: Optional[str] = None


class ProfileIn(BaseModel):
    real_name: Optional[str] = None
    phone: Optional[str] = None


class ChangePwdIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, max_length=64)
