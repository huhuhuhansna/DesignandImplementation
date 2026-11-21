from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.outing import OutingForecast, OutingPlace
from app.services import outing_weather
from app.utils.security import get_current_user


router = APIRouter(prefix="/api/outing", tags=["出门看看"], dependencies=[Depends(get_current_user)])


@router.get("/places", response_model=list[OutingPlace])
def places(q: str = Query(default="", max_length=60)):
    try:
        return outing_weather.search_places(q)
    except outing_weather.WeatherUnavailable as exc:
        raise HTTPException(503, "城市查询暂时不可用，可以先从常用城市里选择。") from exc


@router.get("/forecast", response_model=OutingForecast)
def forecast(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    species: str = Query(default="其他", max_length=20),
):
    try:
        return outing_weather.get_forecast(latitude, longitude, species)
    except outing_weather.WeatherUnavailable as exc:
        raise HTTPException(503, "暂时拿不到天气预报，稍后再试。") from exc
