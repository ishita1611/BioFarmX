from typing import Dict, Any
import numpy as np
from PIL import Image
import io

import tensorflow as tf
from tensorflow.keras.applications.mobilenet_v2 import (
    MobileNetV2,
    preprocess_input,
)

# Cache global model
_mobilenet_model = None

DISEASE_CLASSES = [
    "Healthy Leaf",
    "Blight",
    "Rust",
    "Powdery Mildew",
    "Leaf Spot",
]


def _get_mobilenet_model():
    global _mobilenet_model
    if _mobilenet_model is None:
        base_model = MobileNetV2(weights="imagenet", include_top=True)
        # We will just reuse ImageNet head and map prediction to our disease classes
        _mobilenet_model = base_model
    return _mobilenet_model


def _preprocess_leaf_image(image_bytes: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = img.resize((224, 224))
    arr = np.array(img).astype("float32")
    arr = np.expand_dims(arr, axis=0)
    arr = preprocess_input(arr)
    return arr


async def analyze_leaf_disease(file_bytes: bytes) -> Dict[str, Any]:
    """
    Uses pretrained MobileNetV2 as a feature extractor and maps predictions to
    a small custom disease label set (demo-friendly, not medically accurate).
    """
    model = _get_mobilenet_model()
    img_arr = _preprocess_leaf_image(file_bytes)
    preds = model.predict(img_arr)
    top_idx = int(np.argmax(preds))
    confidence = float(np.max(preds))

    mapped_idx = top_idx % len(DISEASE_CLASSES)
    disease = DISEASE_CLASSES[mapped_idx]
    severity = round(confidence * 100, 1)

    treatment = "Apply balanced fungicide and remove heavily affected leaves."
    prevention = (
        "Avoid overhead irrigation, ensure good airflow, and rotate crops."
    )
    if disease == "Healthy Leaf":
        treatment = "No treatment needed."
        prevention = "Maintain good hygiene, proper watering, and soil health."

    return {
        "disease": disease,
        "severity": severity,
        "treatment": treatment,
        "prevention": prevention,
    }


def analyze_compost_quality(temperature: float, moisture: float) -> Dict[str, Any]:
    """
    Simple rule-based compost grading model.
    """
    grade = "C"
    recommendation = []
    speed = "Slow"

    if 45 <= temperature <= 65 and 50 <= moisture <= 60:
        grade = "A"
        speed = "Fast"
        recommendation.append("Maintain current conditions; compost is in optimal range.")
    elif 35 <= temperature <= 70 and 40 <= moisture <= 70:
        grade = "B"
        speed = "Moderate"
        recommendation.append("Slightly adjust moisture or turn pile for better aeration.")
    else:
        grade = "C"
        speed = "Very Slow"
        if temperature < 35:
            recommendation.append("Increase nitrogen sources (green material) to raise temperature.")
        if temperature > 70:
            recommendation.append("Turn the pile and add dry carbon (browns) to cool down.")
        if moisture < 40:
            recommendation.append("Add water and moist greens to increase moisture.")
        if moisture > 70:
            recommendation.append("Add dry carbon (leaves, straw) to absorb excess water.")

    if not recommendation:
        recommendation.append("Monitor pile weekly and adjust if temperature or moisture drifts.")

    # Basic directional suggestions
    action = []
    if moisture < 45:
        action.append("add water")
    elif moisture > 65:
        action.append("add carbon")
    if 40 <= temperature <= 65:
        action.append("turn compost occasionally")
    else:
        action.append("turn compost more frequently")

    return {
        "grade": grade,
        "recommendation": " | ".join(recommendation),
        "decomposition_speed": speed,
        "actions": ", ".join(action),
    }


def predict_yield_from_features(
    soil: Dict[str, Any],
    weather: Dict[str, Any],
    crop: str,
    compost_grade: str,
) -> Dict[str, Any]:
    """
    Simple hand-crafted 'regression-style' logic to estimate relative yield.
    """
    ph = soil.get("ph", 6.5)
    texture = soil.get("texture", "Loam").lower()
    oc = soil.get("organic_carbon", 1.0)
    temp = weather.get("temperature", 25.0)
    rainfall = weather.get("rainfall", 2.0)

    base_yield = 2.5  # tons/acre baseline

    # pH contribution (ideal 6-7.5)
    if 6.0 <= ph <= 7.5:
        base_yield += 0.7
    elif 5.5 <= ph <= 8.0:
        base_yield += 0.3
    else:
        base_yield -= 0.4

    # organic carbon contribution
    if oc >= 1.5:
        base_yield += 0.5
    elif oc >= 1.0:
        base_yield += 0.2
    else:
        base_yield -= 0.2

    # texture
    if "loam" in texture:
        base_yield += 0.4
    elif "sandy" in texture:
        base_yield -= 0.3
    elif "clay" in texture:
        base_yield -= 0.1

    # rainfall (very rough)
    if 1.0 <= rainfall <= 5.0:
        base_yield += 0.3
    elif rainfall < 0.5:
        base_yield -= 0.5
    elif rainfall > 10.0:
        base_yield -= 0.4

    # temperature
    if 18 <= temp <= 30:
        base_yield += 0.4
    elif temp > 35 or temp < 10:
        base_yield -= 0.4

    # compost grade multiplier
    grade_factor = {"A": 1.25, "B": 1.1, "C": 0.9}.get(compost_grade.upper(), 1.0)
    yield_value = max(0.5, base_yield * grade_factor)

    # water requirement & difficulty (qualitative)
    if rainfall < 1.0:
        water_req = "High (low rainfall, irrigation needed)"
    elif 1.0 <= rainfall <= 5.0:
        water_req = "Moderate"
    else:
        water_req = "Low (rain-fed possible)"

    if yield_value >= 3.5:
        difficulty = "Easy–Moderate"
    elif yield_value >= 2.0:
        difficulty = "Moderate"
    else:
        difficulty = "Challenging"

    # Fertilizer savings based on compost grade
    fert_savings = {"A": 40, "B": 25, "C": 10}.get(compost_grade.upper(), 15)

    return {
        "crop": crop,
        "expected_yield_t_per_acre": round(yield_value, 2),
        "yield_range_t_per_acre": [
            round(yield_value * 0.9, 2),
            round(yield_value * 1.1, 2),
        ],
        "water_requirement": water_req,
        "fertilizer_savings_percent": fert_savings,
        "growth_difficulty": difficulty,
    }
