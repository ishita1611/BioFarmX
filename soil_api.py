import httpx
from fastapi import HTTPException

SOILGRIDS_URL = "https://rest.isric.org/soilgrids/v2.0/properties/query"


def _fallback_soil(lat: float, lon: float, reason: str = "timeout"):
    """
    Fallback soil profile if SoilGrids API is unavailable or too slow.
    Still uses generic, realistic values – no manual dataset table,
    just hard-coded defaults.
    """
    return {
        "clay": 25.0,
        "sand": 40.0,
        "silt": 35.0,
        "texture": "Loam",
        "ph": 6.5,
        "organic_carbon": 1.2,
        "raw": {"fallback": True, "reason": reason},
    }


async def get_soil(lat: float, lon: float):
    """
    Uses SoilGrids v2.0 API to approximate top-soil properties.
    If the API times out or fails, we return a safe fallback profile
    instead of crashing the whole dashboard.
    """
    params = {
        "lat": lat,
        "lon": lon,
        "property": ["clay", "sand", "silt", "phh2o", "soc"],
        "depth": "0-5cm",
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(SOILGRIDS_URL, params=params)
            resp.raise_for_status()
            data = resp.json()
    except httpx.ReadTimeout:
        return _fallback_soil(lat, lon, reason="read_timeout")
    except httpx.HTTPError as e:
        return _fallback_soil(lat, lon, reason=f"http_error: {e}")
    except Exception as e:
        return _fallback_soil(lat, lon, reason=f"other_error: {e}")

    try:
        layers = {l["name"]: l for l in data["properties"]["layers"]}
    except Exception:
        return _fallback_soil(lat, lon, reason="parse_error")

    def _get_mean(prop: str, default=None):
        layer = layers.get(prop)
        if not layer:
            return default
        depths = layer.get("depths", [])
        if not depths:
            return default
        values = depths[0].get("values", {})
        return values.get("mean", default)

    # Raw values (may be None)
    clay = _get_mean("clay", None)
    sand = _get_mean("sand", None)
    silt = _get_mean("silt", None)
    ph = _get_mean("phh2o", None)
    oc = _get_mean("soc", None)

    # ✅ Force safe defaults if API returns None
    if clay is None:
        clay = 25.0
    if sand is None:
        sand = 40.0
    if silt is None:
        silt = 35.0
    if ph is None:
        ph = 6.5
    if oc is None:
        oc = 1.2

    # Very rough texture classification (now all are floats for sure)
    texture = "Loam"
    try:
        if sand > 60 and clay < 20:
            texture = "Sandy"
        elif clay > 40:
            texture = "Clayey"
        elif silt > 50:
            texture = "Silty"
    except TypeError:
        # In case ANYTHING still goes weird, keep it Loam
        texture = "Loam"

    return {
        "clay": float(clay),
        "sand": float(sand),
        "silt": float(silt),
        "texture": texture,
        "ph": float(ph),
        "organic_carbon": float(oc),
        "raw": data,
    }
