from __future__ import annotations
from datetime import date, timedelta
from typing import Any
import httpx
import math

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = 35.0

async def _get_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": "DRYAD-Next/1.0"}) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()

def _safe_mean(values):
    vals = [float(v) for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None

def _sum(values):
    return sum(float(v) for v in values if v is not None)

async def get_climate_analysis(lat: float, lon: float) -> dict[str, Any]:
    """Build a transparent 90-day rainfall/temperature anomaly from Open-Meteo archive data.
    Archive availability can lag by several days; the response states its actual end date.
    """
    today = date.today()
    end = today - timedelta(days=5)
    start = end - timedelta(days=365 * 5 + 110)
    params = {
        "latitude": lat, "longitude": lon,
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "daily": "precipitation_sum,temperature_2m_mean",
        "timezone": "UTC"
    }
    data = await _get_json(ARCHIVE_URL, params)
    daily = data.get("daily") or {}
    times = daily.get("time") or []
    rain = daily.get("precipitation_sum") or []
    temp = daily.get("temperature_2m_mean") or []
    by_day = {d: (rain[i], temp[i]) for i, d in enumerate(times) if i < len(rain) and i < len(temp)}
    end_day = date.fromisoformat(times[-1]) if times else end
    window_start = end_day - timedelta(days=89)
    current_dates = [(window_start + timedelta(days=i)).isoformat() for i in range(90)]
    current_rain = [by_day.get(d, (None, None))[0] for d in current_dates]
    current_temp = [by_day.get(d, (None, None))[1] for d in current_dates]
    current_rain_total = _sum(current_rain)
    current_temp_mean = _safe_mean(current_temp)

    historical_rain, historical_temp = [], []
    for years_back in range(1, 6):
        try:
            period_end = end_day.replace(year=end_day.year - years_back)
            period_start = period_end - timedelta(days=89)
        except ValueError:
            period_end = end_day.replace(year=end_day.year - years_back, day=28)
            period_start = period_end - timedelta(days=89)
        keys = [(period_start + timedelta(days=i)).isoformat() for i in range(90)]
        vals = [by_day.get(d, (None, None)) for d in keys]
        rvals = [v[0] for v in vals]
        tvals = [v[1] for v in vals]
        if sum(v is not None for v in rvals) >= 75:
            historical_rain.append(_sum(rvals))
        mean_t = _safe_mean(tvals)
        if mean_t is not None:
            historical_temp.append(mean_t)

    baseline_rain = _safe_mean(historical_rain)
    baseline_temp = _safe_mean(historical_temp)
    if baseline_rain is None or current_temp_mean is None:
        raise ValueError("The climate provider returned insufficient daily observations for this location.")

    if baseline_rain < 1.0:
        rainfall_anomaly_pct = None
        rainfall_ratio = None
    else:
        rainfall_ratio = current_rain_total / baseline_rain
        rainfall_anomaly_pct = (rainfall_ratio - 1.0) * 100.0

    temp_anomaly = current_temp_mean - baseline_temp if baseline_temp is not None else None

    # Transparent screening heuristic, not a calibrated drought index or official warning.
    if rainfall_ratio is None:
        risk = "Insufficient rainfall baseline"
        score = None
    else:
        deficit = max(0.0, 1.0 - rainfall_ratio)
        heat = max(0.0, (temp_anomaly or 0.0) / 5.0)
        score = round(min(100.0, 70.0 * deficit + 30.0 * min(heat, 1.0)), 1)
        if score >= 70:
            risk = "High"
        elif score >= 40:
            risk = "Elevated"
        else:
            risk = "Low"

    forecast_params = {
        "latitude": lat, "longitude": lon,
        "daily": "precipitation_sum,temperature_2m_max,temperature_2m_mean",
        "forecast_days": 7, "timezone": "UTC"
    }
    forecast = await _get_json(FORECAST_URL, forecast_params)
    fd = forecast.get("daily") or {}
    forecast_rows = []
    for i, day in enumerate(fd.get("time", [])):
        forecast_rows.append({
            "date": day,
            "rain_mm": (fd.get("precipitation_sum") or [None] * 7)[i],
            "max_temp_c": (fd.get("temperature_2m_max") or [None] * 7)[i],
            "mean_temp_c": (fd.get("temperature_2m_mean") or [None] * 7)[i],
        })

    return {
        "source": "Open-Meteo Historical Weather API + Forecast API",
        "retrieved_for": end_day.isoformat(),
        "period_days": 90,
        "current_rainfall_mm": round(current_rain_total, 1),
        "baseline_rainfall_mm": round(baseline_rain, 1),
        "rainfall_anomaly_pct": round(rainfall_anomaly_pct, 1) if rainfall_anomaly_pct is not None else None,
        "current_mean_temp_c": round(current_temp_mean, 1),
        "baseline_mean_temp_c": round(baseline_temp, 1) if baseline_temp is not None else None,
        "temperature_anomaly_c": round(temp_anomaly, 1) if temp_anomaly is not None else None,
        "risk_score": score,
        "risk_level": risk,
        "forecast_7_days": forecast_rows,
        "methodology": "90-day accumulated rainfall and mean temperature compared with the same 90-day calendar window in up to five previous years. Screening heuristic only; not an official drought index."
    }
