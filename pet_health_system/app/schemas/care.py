from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


TaskKind = Literal["medicine", "followup"]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class WeightIn(BaseModel):
    measured_date: date
    weight: Decimal = Field(ge=Decimal("0.01"), le=200, decimal_places=2, allow_inf_nan=False)
    note: Notes = ""


class TaskIn(BaseModel):
    kind: TaskKind
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    instruction: Annotated[Notes, StringConstraints(min_length=1)]
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("结束日期不能早于开始日期")
        if self.kind == "followup" and self.end_date != self.start_date:
            raise ValueError("复诊任务请选择同一天")
        return self


class CheckinIn(BaseModel):
    note: Notes = ""


class ReviewIn(BaseModel):
    note: Annotated[Notes, StringConstraints(min_length=1)]


class CarePetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    species: str
    photo: Optional[str] = None
    birthday: Optional[date]
    weight: Optional[float]


class WeightOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pet_id: int
    measured_date: date
    weight: float
    note: str


class CheckinOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    check_date: date
    note: str


class CareTaskOut(BaseModel):
    id: int
    doctor_id: Optional[int]
    kind: TaskKind
    title: str
    instruction: str
    start_date: date
    end_date: date
    status: Literal["active", "reviewed"]
    review_note: Optional[str]
    reviewed_at: Optional[datetime]
    checkins: list[CheckinOut]
    expected: int
    overdue: bool
    can_checkin: bool
    can_review: bool


class CareOverview(BaseModel):
    today: date
    weights: list[WeightOut]
    tasks: list[CareTaskOut]
