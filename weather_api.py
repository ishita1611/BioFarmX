import httpx
from fastapi import HTTPException

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


async def get_weather(lat: float, lon: float):
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "current_weather": True,
        "timezone": "auto",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(OPEN_METEO_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    current = data.get("current_weather", {})
    hourly = data.get("hourly", {})

    weather = {
        "temperature": current.get("temperature"),
        "wind_speed": current.get("windspeed"),
        "humidity": None,
        "rainfall": None,
        "raw": data,
    }

    # Take last hourly values for humidity & rainfall if available
    rh = hourly.get("relative_humidity_2m")
    pr = hourly.get("precipitation")
    if rh:
        weather["humidity"] = rh[-1]
    if pr:
        weather["rainfall"] = pr[-1]

    if weather["temperature"] is None:
        raise HTTPException(status_code=500, detail="Weather data unavailable")

    return weather
