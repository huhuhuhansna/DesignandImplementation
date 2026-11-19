from typing import Optional

from pydantic import BaseModel


class AskIn(BaseModel):
    question: str
    pet_type: Optional[str] = "猫"


class SummaryIn(BaseModel):
    record_id: int


class VaccineAdviceIn(BaseModel):
    pet_id: int
    vaccine_name: Optional[str] = None
