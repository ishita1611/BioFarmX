from typing import Dict, Any, List

from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi import HTTPException
from pydantic import BaseModel

from geo_api import geocode_city
from weather_api import get_weather
from soil_api import get_soil
from ai_models import (
    analyze_leaf_disease,
    analyze_compost_quality,
    predict_yield_from_features,
)
from utils import build_dashboard_insights, get_crop_recommendations

app = FastAPI(title="BioFarmX – Global AI Smart Farming & Compost Intelligence System")

# CORS for React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for dev; tighten later if needed
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EnvData(BaseModel):
    weather: Dict[str, Any]
    soil: Dict[str, Any]


class CompostRequest(BaseModel):
    temperature: float
    moisture: float


class YieldRequest(BaseModel):
    crop: str
    compost_grade: str
    weather: Dict[str, Any]
    soil: Dict[str, Any]


@app.get("/geo")
async def geo(city: str):
    """
    Geocode city → lat, lon
    """
    return await geocode_city(city)


@app.get("/weather")
async def weather(lat: float, lon: float):
    """
    Get current weather for given lat/lon.
    """
    return await get_weather(lat, lon)


@app.get("/soil")
async def soil(lat: float, lon: float):
    """
    Get basic soil properties for given lat/lon.
    """
    return await get_soil(lat, lon)


@app.get("/dashboard-data")
async def dashboard_data(city: str):
    """
    One-shot endpoint:
    city → geo + weather + soil + high-level insights
    """
    geo = await geocode_city(city)
    weather = await get_weather(geo["lat"], geo["lon"])
    soil = await get_soil(geo["lat"], geo["lon"])
    insights = build_dashboard_insights(weather, soil)

    return {
        "geo": geo,
        "weather": weather,
        "soil": soil,
        "insights": insights,
    }


@app.post("/crop-recommend")
async def crop_recommend(env: EnvData):
    """
    Use soil + weather to recommend crops.
    """
    crops = get_crop_recommendations(env.weather, env.soil)
    return {"crops": crops}


@app.post("/compost-analysis")
async def compost_analysis(req: CompostRequest):
    """
    Analyze compost quality using simple AI model.
    """
    res = analyze_compost_quality(req.temperature, req.moisture)
    return res


@app.post("/disease-detect")
async def disease_detect(file: UploadFile = File(...)):
    """
    Detect leaf disease using MobileNetV2-based model.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    file_bytes = await file.read()
    result = await analyze_leaf_disease(file_bytes)
    return result


@app.post("/yield-predict")
async def yield_predict(req: YieldRequest):
    """
    Predict yield using soil, weather, crop, and compost grade.
    """
    result = predict_yield_from_features(
        soil=req.soil,
        weather=req.weather,
        crop=req.crop,
        compost_grade=req.compost_grade,
    )
    return result

