from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ReminderIn(BaseModel):
    pet_id: int
    type: str = "vaccine"
    title: str = Field(min_length=1, max_length=100)
    content: Optional[str] = Field(default=None, max_length=500)
    remind_date: date


class ReminderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pet_id: int
    user_id: int
    type: str
    title: str
    content: Optional[str] = None
    remind_date: date
    status: int
    source: str
    source_id: Optional[int] = None
    pet_name: Optional[str] = None
