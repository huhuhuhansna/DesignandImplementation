from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MedicalIn(BaseModel):
    pet_id: int
    visit_date: date
    symptom: Optional[str] = Field(default=None, max_length=500)
    diagnosis: Optional[str] = Field(default=None, max_length=500)
    treatment: Optional[str] = None
    medicine: Optional[str] = Field(default=None, max_length=500)
    cost: Optional[float] = Field(default=0, ge=0, le=99999999.99, allow_inf_nan=False)


class MedicalOut(MedicalIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doctor_id: Optional[int] = None
    doctor_name: Optional[str] = None
    ai_summary: Optional[str] = None
