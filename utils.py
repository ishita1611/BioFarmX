from typing import Dict, Any, List
import math


def build_dashboard_insights(weather: Dict[str, Any], soil: Dict[str, Any]) -> Dict[str, Any]:
    temp = weather.get("temperature", 25.0)
    humidity = weather.get("humidity", 60.0)
    rainfall = weather.get("rainfall", 2.0)
    wind = weather.get("wind_speed", 3.0)

    ph = soil.get("ph", 6.5)
    texture = soil.get("texture", "Loam")
    oc = soil.get("organic_carbon", 1.0)

    fungal_risk = "Low"
    drought_prob = "Low"
    compost_benefit = "Moderate"
    irrigation = "Normal irrigation recommended."

    if humidity > 80 and rainfall > 2.0:
        fungal_risk = "High"
    elif humidity > 65:
        fungal_risk = "Medium"

    if rainfall < 0.5 and temp > 32:
        drought_prob = "High"
        irrigation = "Increase irrigation frequency; consider mulching."
    elif rainfall < 1.0:
        drought_prob = "Medium"

    if oc < 1.0:
        compost_benefit = "Very High"
    elif oc < 1.5:
        compost_benefit = "High"

    return {
        "fungal_disease_risk": fungal_risk,
        "drought_probability": drought_prob,
        "compost_benefit": compost_benefit,
        "irrigation_suggestion": irrigation,
        "summary": f"Soil texture is {texture.lower()}, pH {ph:.1f}, OC {oc:.2f}. Temp {temp:.1f}°C, humidity {humidity:.0f}%.",
    }


def get_crop_recommendations(
    weather: Dict[str, Any],
    soil: Dict[str, Any],
) -> List[Dict[str, Any]]:
    temp = weather.get("temperature", 25.0)
    rainfall = weather.get("rainfall", 2.0)
    ph = soil.get("ph", 6.5)
    texture = soil.get("texture", "Loam").lower()

    candidates = [
        {
            "name": "Wheat",
            "ideal_temp": (10, 25),
            "ideal_rain": (1.5, 3.0),
            "ideal_ph": (6.0, 7.5),
            "pref_texture": ["loam", "clay"],
            "water_need": "Moderate",
            "compost_need": "Medium",
            "yield_category": "Medium–High",
        },
        {
            "name": "Rice",
            "ideal_temp": (20, 35),
            "ideal_rain": (3.0, 8.0),
            "ideal_ph": (5.5, 7.0),
            "pref_texture": ["clay", "loam"],
            "water_need": "High",
            "compost_need": "High",
            "yield_category": "High",
        },
        {
            "name": "Maize",
            "ideal_temp": (18, 32),
            "ideal_rain": (2.0, 5.0),
            "ideal_ph": (5.8, 7.5),
            "pref_texture": ["loam", "sandy"],
            "water_need": "Moderate",
            "compost_need": "Medium",
            "yield_category": "Medium",
        },
        {
            "name": "Soybean",
            "ideal_temp": (20, 30),
            "ideal_rain": (2.0, 4.0),
            "ideal_ph": (6.0, 7.5),
            "pref_texture": ["loam"],
            "water_need": "Moderate",
            "compost_need": "High",
            "yield_category": "Medium–High",
        },
        {
            "name": "Potato",
            "ideal_temp": (15, 22),
            "ideal_rain": (1.0, 3.0),
            "ideal_ph": (5.0, 6.5),
            "pref_texture": ["loam", "sandy"],
            "water_need": "Moderate",
            "compost_need": "Medium",
            "yield_category": "High",
        },
    ]

    def score_crop(crop):
        t_min, t_max = crop["ideal_temp"]
        r_min, r_max = crop["ideal_rain"]
        ph_min, ph_max = crop["ideal_ph"]

        def range_score(x, a, b):
            if a <= x <= b:
                return 1.0
            d = min(abs(x - a), abs(x - b))
            return max(0.0, 1.0 - d / (b - a + 0.1))

        s_temp = range_score(temp, t_min, t_max)
        s_rain = range_score(rainfall, r_min, r_max)
        s_ph = range_score(ph, ph_min, ph_max)
        s_tex = 1.0 if texture in crop["pref_texture"] else 0.7

        total = (s_temp * 0.3 + s_rain * 0.3 + s_ph * 0.25 + s_tex * 0.15) * 100
        return round(total, 1)

    recs = []
    for c in candidates:
        score = score_crop(c)
        recs.append(
            {
                "name": c["name"],
                "suitability_score": score,
                "water_need": c["water_need"],
                "compost_need": c["compost_need"],
                "yield_category": c["yield_category"],
            }
        )

    recs.sort(key=lambda x: x["suitability_score"], reverse=True)
    return recs[:5]
