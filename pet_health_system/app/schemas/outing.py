from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, FiniteFloat


class OutingPlace(BaseModel):
    id: str
    name: str
    region: str = ""
    country: str = ""
    latitude: FiniteFloat = Field(ge=-90, le=90)
    longitude: FiniteFloat = Field(ge=-180, le=180)
    timezone: str


class CurrentWeather(BaseModel):
    temperature: FiniteFloat
    feels_like: FiniteFloat
    wind_speed: FiniteFloat
    weather_code: int
    weather_label: str


OutingStatus = Literal["suitable", "caution", "avoid"]


class OutingPeriod(BaseModel):
    start: str
    end: str
    temperature: FiniteFloat
    feels_like: FiniteFloat
    rain_probability: Optional[int] = Field(ge=0, le=100)
    wind_speed: FiniteFloat
    status: OutingStatus
    reason: str


class OutingForecast(BaseModel):
    timezone: str
    local_date: date
    updated_at: datetime
    species: str
    activity: Literal["walk", "indoor"]
    message: str
    current: CurrentWeather
    periods: list[OutingPeriod]
