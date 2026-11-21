from datetime import datetime, timedelta
from functools import lru_cache
from time import monotonic

import httpx

from app.schemas.outing import CurrentWeather, OutingForecast, OutingPeriod, OutingPlace


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# 市中心坐标。常用城市可以在地址查询服务不可用时直接选中。
POPULAR_PLACES = [
    ("beijing", "北京", "北京", 39.904, 116.407),
    ("shanghai", "上海", "上海", 31.230, 121.474),
    ("guangzhou", "广州", "广东", 23.129, 113.264),
    ("shenzhen", "深圳", "广东", 22.543, 114.057),
    ("hangzhou", "杭州", "浙江", 30.274, 120.155),
    ("chengdu", "成都", "四川", 30.572, 104.067),
    ("nanjing", "南京", "江苏", 32.060, 118.797),
    ("wuhan", "武汉", "湖北", 30.593, 114.305),
    ("chongqing", "重庆", "重庆", 29.563, 106.552),
    ("xian", "西安", "陕西", 34.341, 108.940),
    ("tianjin", "天津", "天津", 39.084, 117.201),
    ("suzhou", "苏州", "江苏", 31.299, 120.585),
    ("changsha", "长沙", "湖南", 28.228, 112.939),
    ("zhengzhou", "郑州", "河南", 34.746, 113.625),
    ("qingdao", "青岛", "山东", 36.067, 120.382),
    ("hefei", "合肥", "安徽", 31.820, 117.227),
    ("fuzhou", "福州", "福建", 26.075, 119.297),
    ("kunming", "昆明", "云南", 24.880, 102.833),
    ("shenyang", "沈阳", "辽宁", 41.805, 123.432),
    ("harbin", "哈尔滨", "黑龙江", 45.757, 126.642),
]

CURRENT = "temperature_2m,apparent_temperature,weather_code,wind_speed_10m"
HOURLY = CURRENT + ",precipitation_probability,wind_gusts_10m,is_day"

WEATHER_LABELS = {
    0: "晴", 1: "大部晴朗", 2: "多云", 3: "阴",
    45: "雾", 48: "雾", 51: "毛毛雨", 53: "毛毛雨", 55: "毛毛雨",
    56: "冻毛毛雨", 57: "冻毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨",
    66: "冻雨", 67: "冻雨", 71: "小雪", 73: "中雪", 75: "大雪", 77: "雪粒",
    80: "小阵雨", 81: "中阵雨", 82: "强阵雨", 85: "阵雪", 86: "强阵雪",
    95: "雷雨", 96: "雷雨伴冰雹", 97: "强雷雨", 99: "雷雨伴冰雹",
}
STATUS_PRIORITY = {"suitable": 0, "caution": 1, "avoid": 2}


class WeatherUnavailable(Exception):
    pass


def _weather_request(url, params):
    try:
        response = httpx.get(url, params=params, timeout=httpx.Timeout(5, connect=3))
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or data.get("error"):
            raise WeatherUnavailable
        return data
    except (httpx.HTTPError, ValueError) as exc:
        raise WeatherUnavailable from exc


@lru_cache(maxsize=128)
def _remote_places(query, cache_window):
    return _weather_request(GEOCODING_URL, {"name": query, "count": 8, "language": "zh"})


def search_places(query):
    query = query.strip()
    normalized = query.removesuffix("市").strip()
    matches = [
        OutingPlace(id=f"cn-{key}", name=name, region=region, country="中国", latitude=latitude,
                    longitude=longitude, timezone="Asia/Shanghai")
        for key, name, region, latitude, longitude in POPULAR_PLACES
        if not normalized or normalized in name or normalized.lower() in key
    ]
    if not normalized or len(normalized) < 2 or any(normalized in (p.name, p.id[3:]) for p in matches):
        return matches[:8]
    try:
        response = _remote_places(normalized, int(monotonic() // 3600))
        for result in response.get("results", []):
            if not isinstance(result, dict) or not result.get("timezone"):
                continue
            place = OutingPlace(
                id=str(result["id"]), name=result["name"], region=result.get("admin1", ""),
                country=result.get("country", ""), latitude=result["latitude"],
                longitude=result["longitude"], timezone=result["timezone"],
            )
            if not any(abs(place.latitude - p.latitude) < 0.15 and abs(place.longitude - p.longitude) < 0.15 for p in matches):
                matches.append(place)
    except (WeatherUnavailable, ValueError, TypeError, KeyError) as exc:
        if not matches:
            raise WeatherUnavailable from exc
    return matches[:8]


@lru_cache(maxsize=128)
def _raw_forecast(latitude, longitude, cache_window):
    return _weather_request(FORECAST_URL, {
        "latitude": latitude, "longitude": longitude, "timezone": "auto",
        "forecast_days": 1, "current": CURRENT, "hourly": HOURLY,
        "temperature_unit": "celsius", "wind_speed_unit": "kmh",
    })


def _classify(temperature, feels_like, rain_probability, wind, gust, code, daylight):
    # 应用内用于筛选出门时段的保守规则，不是宠物耐受温度的临床判断。
    if code >= 95:
        return "avoid", "有雷雨风险，今天这段时间留在室内。"
    if code in (56, 57, 65, 66, 67, 75, 82, 86) or rain_probability is not None and rain_probability >= 70:
        return "avoid", "这段时间降水可能较强，建议改在室内活动。"
    if max(temperature, feels_like) >= 29:
        return "avoid", "气温或体感偏热，留在室内，避开热地面。"
    if min(temperature, feels_like) <= 0:
        return "avoid", "气温或体感接近冰点，推迟户外玩耍。"
    if wind >= 40 or gust >= 55:
        return "avoid", "风力或阵风较强，今天这段时间留在室内。"
    if 45 <= code or rain_probability is None or rain_probability >= 35:
        return "caution", "有低能见度或降水风险，出门前再看一眼天气。"
    if max(temperature, feels_like) >= 25 or min(temperature, feels_like) <= 7:
        return "caution", "气温偏热或偏冷，如需出门，先观察宠物状态。"
    if wind >= 25 or gust >= 40:
        return "caution", "风比平时大，如需出门，优先选避风路线。"
    if not daylight:
        return "caution", "光线偏暗，如需出门，请选有照明的熟悉路线。"
    return "suitable", "体感较温和，降水和风力较低，熟悉户外的狗狗可以考虑短时散步。"


def _outing_periods(data, now):
    hourly = data["hourly"]
    slots = []
    times = hourly["time"]
    plan_start = max(now, now.replace(hour=6, minute=0, second=0, microsecond=0))
    plan_end = now.replace(hour=21, minute=0, second=0, microsecond=0)
    for idx, timestamp in enumerate(times):
        hour = datetime.fromisoformat(timestamp)
        end = hour + timedelta(hours=1)
        if hour.date() != now.date() or end <= plan_start or hour >= plan_end or idx + 1 == len(times):
            continue
        # Open-Meteo 的整点降水概率对应前一小时。
        rain = hourly["precipitation_probability"][idx + 1]
        fields = ("temperature_2m", "apparent_temperature", "wind_speed_10m", "wind_gusts_10m", "weather_code", "is_day")
        start_values, end_values = (tuple(hourly[field][point] for field in fields) for point in (idx, idx + 1))
        if None in start_values or None in end_values:
            continue

        classifications = []
        for temperature, feels_like, wind, gust, code, daylight in (start_values, end_values):
            classifications.append(_classify(temperature, feels_like, rain, wind, gust, code, daylight))
        status, reason = max(classifications, key=lambda result: STATUS_PRIORITY[result[0]])
        slots.append(OutingPeriod(start=max(hour, plan_start).strftime("%H:%M"), end=end.strftime("%H:%M"),
                                  temperature=round((start_values[0] + end_values[0]) / 2, 1),
                                  feels_like=round((start_values[1] + end_values[1]) / 2, 1),
                                  rain_probability=rain, wind_speed=max(start_values[2], end_values[2]),
                                  status=status, reason=reason))
    return _merge_periods(slots)


def _merge_periods(slots):
    groups = []
    for slot in slots:
        previous = groups[-1][-1] if groups else None
        if previous and previous.end == slot.start and previous.status == slot.status and previous.reason == slot.reason:
            groups[-1].append(slot)
        else:
            groups.append([slot])
    periods = []
    for group in groups:
        probabilities = [slot.rain_probability for slot in group if slot.rain_probability is not None]
        periods.append(group[0].model_copy(update={
            "end": group[-1].end,
            "temperature": round(sum(slot.temperature for slot in group) / len(group), 1),
            "feels_like": round(sum(slot.feels_like for slot in group) / len(group), 1),
            "wind_speed": max(slot.wind_speed for slot in group),
            "rain_probability": max(probabilities, default=None),
        }))
    return periods


def get_forecast(latitude, longitude, species):
    species = species.strip() or "其他"
    try:
        # 坐标只用于天气查询，不会提交宠物资料或账号信息给天气服务。
        data = _raw_forecast(round(latitude, 3), round(longitude, 3), int(monotonic() // 600))
        current = data["current"]
        now = datetime.fromisoformat(current["time"])
        conditions = CurrentWeather(temperature=current["temperature_2m"], feels_like=current["apparent_temperature"],
                                    weather_code=current["weather_code"], wind_speed=current["wind_speed_10m"],
                                    weather_label=WEATHER_LABELS.get(current["weather_code"], "天气情况未知"))
        walk = species.lower() in ("狗", "犬", "狗狗", "dog")
        periods = _outing_periods(data, now) if walk else []
        if walk and any(period.status == "suitable" for period in periods):
            message = "出门前再看看路面和天气。选阴凉熟悉的路线，带上水；幼年、老年、短鼻或身体不适的狗狗需要更谨慎。"
        elif walk:
            message = "今天剩余时段暂未找到较合适的户外时段，可以改玩室内互动游戏。"
        elif species in ("猫", "猫咪"):
            message = "猫咪可以在熟悉的室内玩逗猫棒或探索纸箱。是否外出，还要看它是否早已习惯并且有安全防护。"
        elif species in ("兔", "兔子"):
            message = "兔子可以在熟悉、通风的室内探索或觅食。是否使用室外围栏需要考虑温差、遮阴和防护。"
        else:
            message = "优先在宠物熟悉的环境活动，是否外出需要结合它的物种、习惯和身体状态。"
        return OutingForecast(timezone=data["timezone"], local_date=now.date(), updated_at=now, species=species,
                              activity="walk" if walk else "indoor", message=message, current=conditions, periods=periods)
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        raise WeatherUnavailable from exc
