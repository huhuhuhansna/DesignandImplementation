from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MedicalIn(BaseModel):
    pet_id: int
    visit_date: date
    symptom: Optional[str] = None
    diagnosis: Optional[str] = None
    treatment: Optional[str] = None
    medicine: Optional[str] = None
    cost: Optional[float] = Field(default=0, ge=0)


class MedicalOut(MedicalIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doctor_id: Optional[int] = None
    doctor_name: Optional[str] = None
    ai_summary: Optional[str] = None
