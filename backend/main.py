from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import httpx

from .regions import REGIONS
from .climate import get_climate_analysis

BASE_DIR = Path(__file__).resolve().parent.parent
app = FastAPI(title="DRYAD Next API", version="1.0.0",
              description="Climate-based drought screening with transparent data provenance.")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=False,
    allow_methods=["*"], allow_headers=["*"]
)

@app.get("/api/health")
async def health():
    return {"status": "ok", "app": "DRYAD Next", "version": "1.0.0"}

@app.get("/api/regions")
async def regions():
    return [{"name": name, **coords} for name, coords in REGIONS.items()]

@app.get("/api/analyze")
async def analyze(region: str = Query(..., min_length=2)):
    if region not in REGIONS:
        raise HTTPException(status_code=404, detail="Unknown region. Choose one of the listed Oman governorates.")
    coords = REGIONS[region]
    try:
        result = await get_climate_analysis(coords["lat"], coords["lon"])
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Climate data provider unavailable: {exc.__class__.__name__}")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"region": region, "coordinates": coords, **result}

@app.get("/api/ndvi-status")
async def ndvi_status():
    return {
        "available": False,
        "message": "NDVI processing is not enabled in this build. Configure a Google Earth Engine service account and project before enabling it.",
        "note": "The legacy DRYAD2 code used a fixed 2023 date range and hard-coded example values; those outputs are intentionally not presented as live measurements."
    }

app.mount("/", StaticFiles(directory=str(BASE_DIR / "frontend"), html=True), name="frontend")
