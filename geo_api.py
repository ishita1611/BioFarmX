import httpx
from fastapi import HTTPException

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OPEN_METEO_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"


async def geocode_city(city: str):
    """
    Primary: Nominatim (OpenStreetMap) – as per requirement.
    Fallback: Open-Meteo Geocoding if Nominatim blocks us (403/429/timeout).
    """
    city = city.strip()
    if not city:
        raise HTTPException(status_code=400, detail="City is required")

    # --- 1️⃣ Try Nominatim first ---
    params_nom = {
        "q": city,
        "format": "json",
        "limit": 1,
    }
    headers = {
        # Nominatim needs a proper User-Agent with contact info
        "User-Agent": "BioFarmX-StudentProject/1.0 (https://biofarmx.local/contact)"
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(NOMINATIM_URL, params=params_nom, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        if data:
            first = data[0]
            return {
                "lat": float(first["lat"]),
                "lon": float(first["lon"]),
                "display_name": first.get("display_name", city),
                "source": "nominatim",
            }

    except httpx.HTTPStatusError as e:
        # If Nominatim says 403 / 429, we’ll fallback instead of dying
        status = e.response.status_code
        if status not in (403, 429):
            # for other http errors, we still try fallback below
            pass
    except httpx.RequestError:
        # Network/timeout etc – we’ll fallback
        pass

    # --- 2️⃣ Fallback: Open-Meteo Geocoding (still free, global, no key) ---
    params_om = {
        "name": city,
        "count": 1,
        "language": "en",
        "format": "json",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(OPEN_METEO_GEOCODING_URL, params=params_om)
            resp.raise_for_status()
            data = resp.json()
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=502,
            detail=f"Geocoding services unavailable: {e}",
        )

    results = data.get("results") or []
    if not results:
        raise HTTPException(status_code=404, detail="City not found by any geocoder")

    first = results[0]
    name_parts = [
        first.get("name"),
        first.get("admin1"),
        first.get("country"),
    ]
    display_name = ", ".join([p for p in name_parts if p])

    return {
        "lat": float(first["latitude"]),
        "lon": float(first["longitude"]),
        "display_name": display_name or city,
        "source": "open-meteo-geocoding",
    }
