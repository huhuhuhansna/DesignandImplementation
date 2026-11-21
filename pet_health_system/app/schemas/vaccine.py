from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class VaccineIn(BaseModel):
    pet_id: int
    vaccine_name: str = Field(min_length=1, max_length=100)
    vaccinate_date: date
    next_date: Optional[date] = None
    hospital: Optional[str] = Field(default=None, max_length=100)
    batch_no: Optional[str] = Field(default=None, max_length=50)
    remark: Optional[str] = Field(default=None, max_length=500)

    @field_validator("next_date", mode="before")
    @classmethod
    def empty_date_is_optional(cls, value):
        # 兼容旧版接种表单清空下次接种日期时发送的空字符串。
        return None if value == "" else value

    @model_validator(mode="after")
    def check_dates(self):
        if self.next_date and self.next_date < self.vaccinate_date:
            raise ValueError("下次接种日期不能早于接种日期")
        return self


class VaccineOut(BaseModel):
    """出参不继承 VaccineIn，避免校验器在读取历史数据时误拦"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    pet_id: int
    vaccine_name: str
    vaccinate_date: date
    next_date: Optional[date] = None
    hospital: Optional[str] = None
    batch_no: Optional[str] = None
    remark: Optional[str] = None
