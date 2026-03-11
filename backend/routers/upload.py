"""
upload.py — Upload & Analysis Router
Handles CSV file upload, runs all analysis services, and returns results.
Also provides a report download endpoint.
"""

import io
import uuid
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse

from services.anomaly import detect_anomalies
from services.charts import generate_charts
from services.profiler import profile_dataset
from services.reporter import build_report
from services.summarizer import generate_summary

router = APIRouter()

# In-memory session store (keyed by session_id → HTML report string)
# For production, replace with Redis or a database.
_report_store: dict[str, str] = {}

MAX_FILE_SIZE_MB = 50


@router.post("/upload")
async def upload_csv(file: UploadFile = File(...)) -> JSONResponse:
    """
    Accept a CSV file, run full EDA pipeline, return JSON results.

    Response shape:
    {
        "session_id": str,
        "filename": str,
        "profile": {...},
        "anomalies": [...],
        "charts": {"chart_name": "<base64 png>", ...},
        "summary": str,
    }
    """
    # ── Validate file type ────────────────────────────────────────────────
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    contents = await file.read()

    # ── Validate file size ────────────────────────────────────────────────
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size_mb:.1f} MB). Maximum allowed: {MAX_FILE_SIZE_MB} MB.",
        )

    # ── Parse CSV ─────────────────────────────────────────────────────────
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not parse CSV: {exc}")

    if df.empty:
        raise HTTPException(status_code=422, detail="Uploaded CSV is empty.")

    # ── Run Analysis Pipeline ─────────────────────────────────────────────
    try:
        profile = profile_dataset(df)
        anomalies = detect_anomalies(df)
        charts = generate_charts(df)
        summary = generate_summary(profile, anomalies)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")

    # ── Build & Cache HTML Report ─────────────────────────────────────────
    session_id = str(uuid.uuid4())
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    html_report = build_report(
        filename=file.filename,
        profile=profile,
        anomalies=anomalies,
        charts=charts,
        summary=summary,
        generated_at=generated_at,
    )
    _report_store[session_id] = html_report

    return JSONResponse(content={
        "session_id": session_id,
        "filename": file.filename,
        "profile": profile,
        "anomalies": anomalies,
        "charts": charts,
        "summary": summary,
        "generated_at": generated_at,
    })


@router.get("/report/{session_id}", response_class=HTMLResponse)
def download_report(session_id: str) -> HTMLResponse:
    """
    Return the cached HTML report for a given session ID.
    The browser will download it as a .html file.
    """
    html = _report_store.get(session_id)
    if not html:
        raise HTTPException(status_code=404, detail="Report not found. Upload a CSV first.")

    filename = f"datadetective_report_{session_id[:8]}.html"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return HTMLResponse(content=html, headers=headers)
