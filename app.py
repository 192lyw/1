from pathlib import Path
from typing import Any
import sys

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "engines"))

import weather_engine
import energy_engine
import task_engine
import payload_engine

app = FastAPI(title="无人机风险评估演示系统", version="1.0.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

class WeatherInput(BaseModel):
    drone_model: str = "M350 RTK"
    wind: float = Field(5, ge=0, le=100)
    visibility: float = Field(10, ge=0, le=100)
    rain: float = Field(0, ge=0, le=500)
    temperature: float = Field(25, ge=-100, le=100)
    humidity: float = Field(50, ge=0, le=100)

class EnergyInput(BaseModel):
    drone_model: str = "M350 RTK"
    scenario: str = "测绘"
    battery_percent: float = Field(80, ge=0, le=100)

class TaskInput(BaseModel):
    drone_model: str = "DJI M350 RTK"
    scenario: str = "场区测绘"

class PayloadInput(BaseModel):
    drone_model: str = "DJI M350 RTK"
    actual_weight_g: float = Field(1000, ge=0)
    scenario: str | None = None

@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")

@app.get("/api/options")
def options():
    return {
        "weather_models": list(weather_engine.DRONE_MODELS),
        "energy_models": list(energy_engine.MAX_FLIGHT_DISTANCE_KM),
        "energy_scenarios": list(energy_engine.ROUTE_DISTANCES_KM),
        "task_models": list(task_engine.SUPPORTED_DRONES),
        "task_scenarios": list(task_engine.SUPPORTED_SCENARIOS),
        "payload_models": list(payload_engine.MAX_PAYLOADS_G),
        "payload_max": payload_engine.MAX_PAYLOADS_G,
    }

@app.post("/api/weather")
def weather(data: WeatherInput):
    try:
        return weather_engine.assess_weather_risk({
            "平均风速": data.wind, "能见度": data.visibility,
            "降雨量": data.rain, "气温": data.temperature,
            "相对湿度": data.humidity
        }, data.drone_model)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.post("/api/energy")
def energy(data: EnergyInput):
    try:
        return energy_engine.evaluate_energy_risk(
            data.drone_model, data.scenario, data.battery_percent
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.post("/api/task")
def task(data: TaskInput):
    try:
        return task_engine.evaluate_task(data.drone_model, data.scenario)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.post("/api/payload")
def payload(data: PayloadInput):
    try:
        return payload_engine.evaluate_payload(
            data.drone_model, data.actual_weight_g, data.scenario
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
