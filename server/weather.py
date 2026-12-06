"""Weather via Open-Meteo (free, no API key). Fetched by the PC and cached for 10 minutes."""
import ssl
import time

import httpx

_client = httpx.AsyncClient(timeout=6, verify=ssl.create_default_context())  # Windows trust store
_cache: dict[tuple, tuple[float, dict]] = {}
TTL = 600


async def forecast(lat: float, lon: float) -> dict:
    key = (round(lat, 2), round(lon, 2))
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < TTL:
        return hit[1]
    r = await _client.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": key[0], "longitude": key[1], "timezone": "auto", "forecast_days": 5,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,is_day,wind_speed_10m",
        "hourly": "temperature_2m,weather_code,precipitation_probability,is_day",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
    })
    r.raise_for_status()
    d = r.json()
    cur, hourly, daily = d["current"], d["hourly"], d["daily"]
    now = cur["time"][:13]
    start = next((i for i, t in enumerate(hourly["time"]) if t[:13] > now), 0)
    data = {
        "temp": cur["temperature_2m"], "feels": cur["apparent_temperature"], "humidity": cur["relative_humidity_2m"],
        "code": cur["weather_code"], "is_day": bool(cur["is_day"]), "wind": cur["wind_speed_10m"],
        "max": daily["temperature_2m_max"][0], "min": daily["temperature_2m_min"][0],
        "rain": daily["precipitation_probability_max"][0],
        "hours": [{"time": hourly["time"][i][11:16], "temp": hourly["temperature_2m"][i], "code": hourly["weather_code"][i],
                   "is_day": bool(hourly["is_day"][i]), "rain": hourly["precipitation_probability"][i]}
                  for i in range(start, min(start + 6, len(hourly["time"])))],
        # next days (tall widget): date, max/min, weather and rain chance
        "days": [{"date": daily["time"][i], "max": daily["temperature_2m_max"][i], "min": daily["temperature_2m_min"][i],
                  "code": daily["weather_code"][i], "rain": daily["precipitation_probability_max"][i]}
                 for i in range(1, min(5, len(daily["time"])))],
        "updated": time.time(),
    }
    _cache[key] = (time.time(), data)
    return data


async def geocode(q: str, lang: str = "es") -> list[dict]:
    r = await _client.get("https://geocoding-api.open-meteo.com/v1/search",
                          params={"name": q, "count": 6, "language": lang, "format": "json"})
    r.raise_for_status()
    return [{"name": x["name"], "region": ", ".join(v for v in (x.get("admin1"), x.get("country")) if v),
             "lat": x["latitude"], "lon": x["longitude"]} for x in r.json().get("results", [])]
