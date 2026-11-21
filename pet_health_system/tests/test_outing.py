import httpx

from app.services import outing_weather


BASE_URL = "/api/outing"
FORECAST_QUERY = "?latitude=31.23&longitude=121.47"


def test_city_lookup_has_offline_defaults_and_sends_only_search_term(client, owner, monkeypatch):
    calls = []

    def search(url, params, timeout):
        calls.append(params)
        assert url == outing_weather.GEOCODING_URL
        return httpx.Response(200, request=httpx.Request("GET", url), json={"results": [{
            "id": 1812545, "name": "福泉", "admin1": "贵州", "country": "中国",
            "latitude": 26.703, "longitude": 107.517, "timezone": "Asia/Shanghai",
        }]})

    monkeypatch.setattr(outing_weather.httpx, "get", search)
    assert client.get(BASE_URL + "/places").status_code == 401
    assert client.get(BASE_URL + "/places", headers=owner).json()[0]["name"] == "北京"
    shanghai = client.get(BASE_URL + "/places", headers=owner, params={"q": " 上海市 "})
    assert shanghai.json()[0]["name"] == "上海"
    assert calls == []
    response = client.get(BASE_URL + "/places", headers=owner, params={"q": "福泉市"})
    assert response.json()[0]["region"] == "贵州"
    assert calls == [{"name": "福泉", "count": 8, "language": "zh"}]


def test_forecast_checks_both_ends_of_an_hour_and_avoids_extreme_weather(client, owner, monkeypatch):
    payload = {
        "timezone": "Asia/Shanghai",
        "current": {"time": "2026-11-20T08:15", "temperature_2m": 18, "apparent_temperature": 16,
                    "weather_code": 0, "wind_speed_10m": 8},
        "hourly": {
            "time": [f"2026-11-20T{hour:02}:00" for hour in range(7, 18)],
            "temperature_2m": [18, 18, 18, 18, 30, 30, 19, 18, 18, 18, 18],
            "apparent_temperature": [17, 17, 17, 17, 31, 31, 17, 17, 17, 17, 17],
            "wind_speed_10m": [8] * 11,
            "wind_gusts_10m": [12] * 11,
            "weather_code": [0, 0, 0, 0, 0, 0, 0, 95, 0, 0, 0],
            "precipitation_probability": [5, 5, 5, 8, 5, 5, 5, 5, 80, 5, 5],
            "is_day": [1] * 10 + [0],
        },
    }
    calls = []

    def forecast(url, params, timeout):
        assert url == outing_weather.FORECAST_URL
        calls.append(params)
        return httpx.Response(200, request=httpx.Request("GET", url), json=payload)

    monkeypatch.setattr(outing_weather.httpx, "get", forecast)
    dog = client.get(BASE_URL + "/forecast" + FORECAST_QUERY + "&species=狗", headers=owner)
    assert dog.status_code == 200, dog.text
    forecast = dog.json()
    assert forecast["local_date"] == "2026-11-20" and forecast["activity"] == "walk"
    assert forecast["current"]["weather_label"] == "晴"
    assert [(period["start"], period["end"], period["status"]) for period in forecast["periods"]] == [
        ("08:15", "10:00", "suitable"), ("10:00", "13:00", "avoid"),
        ("13:00", "15:00", "avoid"), ("15:00", "16:00", "suitable"), ("16:00", "17:00", "caution"),
    ]
    rabbit = client.get(BASE_URL + "/forecast" + FORECAST_QUERY + "&species=兔", headers=owner).json()
    assert rabbit["activity"] == "indoor" and rabbit["periods"] == []
    assert len(calls) == 1  # 同城不同宠物共享天气快照，外部服务只接收坐标及气象参数。
    assert set(calls[0]) == {"latitude", "longitude", "timezone", "forecast_days", "current", "hourly",
                             "temperature_unit", "wind_speed_unit"}


def test_forecast_failure_does_not_invent_weather(client, owner, monkeypatch):
    def unavailable(url, params, timeout):
        raise httpx.ConnectTimeout("天气接口不可用")

    monkeypatch.setattr(outing_weather.httpx, "get", unavailable)
    forecast = client.get(BASE_URL + "/forecast?latitude=30.5&longitude=114.3", headers=owner)
    assert forecast.status_code == 503 and "天气" in forecast.json()["detail"]
    assert client.get(BASE_URL + "/forecast?latitude=95&longitude=114.3", headers=owner).status_code == 422
