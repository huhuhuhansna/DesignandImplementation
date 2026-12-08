from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ChatTurn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    answer: str = Field(min_length=1, max_length=1500)


class AskIn(BaseModel):
    question: str
    pet_type: Optional[str] = "猫"
    history: list[ChatTurn] = Field(default_factory=list, max_length=2)


CompanionIntent = Literal["weight", "care", "vaccine", "visit", "reminders", "outing"]


class CompanionIn(BaseModel):
    pet_id: int = Field(gt=0)
    question: str = Field(min_length=1, max_length=500)
    intent: Optional[CompanionIntent] = None
    history: list[ChatTurn] = Field(default_factory=list, max_length=2)

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value):
        return value.strip() if isinstance(value, str) else value


class CompanionLink(BaseModel):
    label: str
    path: str
    query: dict[str, str] = Field(default_factory=dict)


class CompanionOut(BaseModel):
    ok: bool = True
    answer: str
    source: Literal["records", "guide", "model", "unavailable"]
    links: list[CompanionLink] = Field(default_factory=list)


class SummaryIn(BaseModel):
    record_id: int


class VaccineAdviceIn(BaseModel):
    pet_id: int
    vaccine_name: Optional[str] = None
