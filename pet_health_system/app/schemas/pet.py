from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PetIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    species: str = "猫"
    breed: Optional[str] = None
    sex: str = "未知"
    birthday: Optional[date] = None
    weight: Optional[float] = Field(default=None, ge=0, le=200)
    doctor_id: Optional[int] = None
    remark: Optional[str] = None


class PetOut(PetIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    photo: Optional[str] = None
    doctor_name: Optional[str] = None
    owner_name: Optional[str] = None
    vaccine_count: int = 0
    next_vaccine_date: Optional[str] = None
    weight_tracked: bool = False
