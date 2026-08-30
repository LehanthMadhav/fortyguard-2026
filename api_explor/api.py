import json
import logging
import os
from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from analysis.reusable_pipeline import (
    InsufficientObservationsError,
    process_live_history,
)
from services.fortyguard_client import (
    FortyGuardClientError,
    FortyGuardProcessingFailed,
    FortyGuardProcessingTimeout,
    FortyGuardResponseError,
    FortyGuardUpstreamError,
    submit_heatmap,
    wait_for_result,
)
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware


# ============================================================
# FORTYGUARD API
# ============================================================

app = FastAPI(
    title="FortyGuard API",
    description="Thermal Risk and Anomaly Detection API",
    version="1.0.0"
)

LOGGER = logging.getLogger(__name__)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# PATH CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

RESULTS_FILE = os.path.join(
    BASE_DIR,
    "analysis",
    "risk_decision_results.json"
)


# ============================================================
# LOAD RESULTS
# ============================================================

def load_results():

    if not os.path.exists(RESULTS_FILE):
        raise HTTPException(
            status_code=404,
            detail="Risk decision results not found."
        )

    try:

        with open(
            RESULTS_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except json.JSONDecodeError:

        raise HTTPException(
            status_code=500,
            detail="Risk decision JSON is invalid."
        )


def load_heatmap_geojson():

    heatmap_file = os.path.join(
        BASE_DIR,
        "heatmap_result.json"
    )

    if not os.path.exists(heatmap_file):
        raise HTTPException(
            status_code=404,
            detail="heatmap_result.json not found."
        )

    try:
        with open(
            heatmap_file,
            "r",
            encoding="utf-8"
        ) as file:
            data = json.load(file)

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="heatmap_result.json contains invalid JSON."
        )

    # FortyGuard status-response structure
    activity_data = data.get("data", {})
    result = activity_data.get("result", {})
    map_data = result.get("map_data", {})

    if not map_data:
        raise HTTPException(
            status_code=404,
            detail="GeoJSON map data not found in heatmap_result.json."
        )

    return map_data
# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "system": "FortyGuard",
        "status": "online",
        "message": "FortyGuard Risk Monitoring API"
    }


# ============================================================
# LIVE ANALYSIS REQUEST
# ============================================================

class AnalysisRequest(BaseModel):

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{
                "polygon_aoi": [
                    [-74.0158, 40.7057],
                    [-74.0033, 40.7057],
                    [-74.0033, 40.7181],
                    [-74.0158, 40.7181],
                    [-74.0158, 40.7057],
                ],
                "start_date": "2024-07-15",
                "start_time": "17:00:00",
                "analytic_type": "tcm",
                "granularity": 100,
            }]
        }
    )

    polygon_aoi: list[list[float]] = Field(min_length=4)

    start_date: date

    start_time: time

    # This endpoint's request model contains the fields required for a TCM heatmap.
    # Other FortyGuard analytics need additional, analytic-specific parameters.
    analytic_type: Literal["tcm"] = "tcm"

    granularity: int = Field(default=100, ge=1)

    @field_validator("polygon_aoi")
    @classmethod
    def validate_polygon(cls, polygon: list[list[float]]) -> list[list[float]]:
        if any(len(point) != 2 for point in polygon):
            raise ValueError("polygon_aoi points must contain exactly longitude and latitude.")
        if polygon[0] != polygon[-1]:
            raise ValueError("polygon_aoi must be closed: its first and last points must match.")
        for longitude, latitude in polygon:
            if not -180 <= longitude <= 180 or not -90 <= latitude <= 90:
                raise ValueError("polygon_aoi contains an out-of-range longitude or latitude.")
        return polygon

# ============================================================
# LIVE FORTYGUARD ANALYSIS
# ============================================================

@app.post("/analyze")
def analyze(request: AnalysisRequest):

    try:

        activity_id = submit_heatmap(
            polygon_aoi=request.polygon_aoi,
            start_date=request.start_date.isoformat(),
            # Successful FortyGuard submissions in this project use HH:MM,
            # not the seconds-bearing ISO form emitted by Pydantic.
            start_time=request.start_time.strftime("%H:%M"),
            analytic_type=request.analytic_type,
            granularity=request.granularity,
        )


        status_response = wait_for_result(activity_id)
        activity_data = status_response.get("data", {})
        observation_label = request.start_time.strftime("%H:%M")
        try:
            live_analysis = process_live_history({observation_label: status_response})
        except InsufficientObservationsError as error:
            # A single heatmap has one temperature per tile.  Do not invent
            # temporal change/risk values that the validated methodology needs.
            live_analysis = {"available": False, "reason": str(error)}
        return {
            "success": True,
            "activity_id": activity_id,
            "status": activity_data.get("status"),
            "result": activity_data.get("result"),
            "analysis": live_analysis,
        }

    except FortyGuardProcessingTimeout as error:
        raise HTTPException(
            status_code=504,
            detail=str(error)
        ) from error
    except FortyGuardProcessingFailed as error:
        raise HTTPException(
            status_code=502,
            detail=str(error)
        ) from error
    except FortyGuardUpstreamError as error:
        status_code = 400 if error.status_code and 400 <= error.status_code < 500 else 502
        raise HTTPException(status_code=status_code, detail=str(error)) from error
    except FortyGuardResponseError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except FortyGuardClientError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    except Exception:
        LOGGER.exception("Unexpected error while processing /analyze")
        raise HTTPException(
            status_code=500,
            detail="Unexpected local error while processing the analysis request. Check server logs."
        )
# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "FortyGuard API"
    }


# ============================================================
# RISK SUMMARY
# ============================================================

@app.get("/risk-summary")
def risk_summary():

    data = load_results()

    distribution = data.get(
        "decision_distribution",
        {}
    )

    dataset_summary = data.get(
        "dataset_summary",
        {}
    )

    return {
        "tiles_processed": dataset_summary.get(
            "tiles_processed",
            0
        ),

        "immediate_alerts": distribution.get(
            "IMMEDIATE_ALERT",
            0
        ),

        "high_priority": distribution.get(
            "HIGH_PRIORITY_MONITORING",
            0
        ),

        "enhanced_monitoring": distribution.get(
            "ENHANCED_MONITORING",
            0
        ),

        "normal_monitoring": distribution.get(
            "NORMAL_MONITORING",
            0
        )
    }


# ============================================================
# TOP RISK AREAS
# ============================================================

@app.get("/top-risk")
def top_risk():

    data = load_results()

    return {
        "top_risk_tiles": data.get(
            "top_risk_tiles",
            []
        )
    }


# ============================================================
# ALL TILE DECISIONS
# ============================================================

@app.get("/tiles")
def all_tiles():

    data = load_results()

    return {
        "tiles": data.get(
            "all_decisions",
            []
        )
    }


# ============================================================
# SINGLE TILE
# ============================================================

@app.get("/tiles/{tile_id}")
def tile_details(tile_id: int):

    data = load_results()

    tiles = data.get(
        "all_decisions",
        []
    )

    for tile in tiles:

        if tile.get("tile_id") == tile_id:

            return tile

    raise HTTPException(
        status_code=404,
        detail=f"Tile {tile_id} not found."
    )


# ============================================================
# CRITICAL ALERTS
# ============================================================

@app.get("/alerts")
def alerts():

    data = load_results()

    tiles = data.get(
        "all_decisions",
        []
    )

    critical_tiles = [
        tile
        for tile in tiles
        if tile.get("priority") == "CRITICAL"
    ]

    return {
        "alert_count": len(critical_tiles),
        "alerts": critical_tiles
    }


# ============================================================
# RISK MAP
# ============================================================

@app.get("/risk-map")
def risk_map():

    map_data = load_heatmap_geojson()
    risk_data = load_results()

    decisions = risk_data.get(
        "all_decisions",
        []
    )

    risk_lookup = {
        str(tile.get("tile_id")): tile
        for tile in decisions
        if tile.get("tile_id") is not None
    }

    enriched_features = []

    for feature in map_data.get("features", []):

        properties = feature.get(
            "properties",
            {}
        )

        tile_id = properties.get("tile_id")
        decision = risk_lookup.get(str(tile_id), {})

        enriched_properties = {
            **properties,
            "risk_level": decision.get("risk_level", "LOW"),
            "risk_score": decision.get("risk_score", 0),
            "peak_temperature": decision.get("peak_temperature", 0),
            "temperature_change": decision.get("temperature_change", 0),
            "decision": decision.get("decision", "NORMAL_MONITORING"),
            "priority": decision.get("priority", "LOW"),
            "recommended_action": decision.get(
                "recommended_action",
                "Continue normal monitoring."
            )
        }

        enriched_features.append({
            "type": "Feature",
            "geometry": feature.get("geometry"),
            "properties": enriched_properties
        })

    return {
        "type": "FeatureCollection",
        "features": enriched_features
    }


# ============================================================
# API INFORMATION
# ============================================================

@app.get("/info")
def info():

    return {
        "system": "FortyGuard",
        "version": "1.0.0",
        "purpose": "Thermal risk and anomaly detection",
        "data_source": "8-hour temperature dataset",
        "analysis_pipeline": [
            "Temperature Analysis",
            "Risk & Anomaly Detection",
            "Risk Decision Engine"
        ]
    }
