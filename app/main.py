"""FastAPI application entrypoint for CloudOps AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
import logging
import time
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.config import settings
from app.metrics import (
    HTTP_ERRORS_TOTAL,
    HTTP_REQUEST_LATENCY_SECONDS,
    HTTP_REQUESTS_TOTAL,
    MODEL_READY,
    PREDICTION_REQUESTS_TOTAL,
    PREDICTION_SCORE_HISTOGRAM,
    render_metrics,
)
from app.model import RiskModelService

logging.basicConfig(
    level=getattr(logging, settings.log_level, logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("cloudops_ai")

model_service = RiskModelService(
    high_threshold=settings.high_risk_threshold,
    medium_threshold=settings.medium_risk_threshold,
)


class PredictionRequest(BaseModel):
    """Input telemetry payload for operational risk prediction."""

    model_config = ConfigDict(extra="forbid")

    temperature: float = Field(
        ...,
        ge=-50.0,
        le=100.0,
        allow_inf_nan=False,
        description="Temperature in degrees Celsius (-50 to 100)",
        json_schema_extra={"example": 32},
    )
    humidity: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        allow_inf_nan=False,
        description="Relative humidity percentage (0 to 100)",
        json_schema_extra={"example": 70},
    )
    traffic: float = Field(
        ...,
        ge=0.0,
        le=100000.0,
        allow_inf_nan=False,
        description="Traffic load count (>= 0)",
        json_schema_extra={"example": 312},
    )


class PredictionResponse(BaseModel):
    """Prediction output returned by /predict."""

    risk: Literal["LOW", "MEDIUM", "HIGH"]
    score: float = Field(..., ge=0.0, le=1.0)


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: Literal["healthy", "unhealthy"]
    service: str
    version: str
    environment: str
    model_loaded: bool


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Train/load the ML model on startup and update readiness metrics."""
    try:
        logger.info("Loading ML risk prediction model...")
        model_service.load()
        MODEL_READY.set(1)
        logger.info("Model loaded and ready for inference.")
    except Exception:
        MODEL_READY.set(0)
        logger.exception("Failed to initialize ML model on startup.")
    yield
    MODEL_READY.set(0)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Production-style ML risk inference API with Prometheus observability.",
    lifespan=lifespan,
)


@app.middleware("http")
async def prometheus_middleware(request: Request, call_next) -> Response:
    """Record request count, latency, and error metrics for every HTTP call."""
    start_time = time.perf_counter()
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    except Exception:
        logger.exception("Unhandled exception while processing %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )
    finally:
        elapsed = time.perf_counter() - start_time
        route = request.scope.get("route")
        endpoint = getattr(route, "path", "unmatched")
        status_str = str(status_code)

        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            endpoint=endpoint,
            status_code=status_str,
        ).inc()
        HTTP_REQUEST_LATENCY_SECONDS.labels(
            method=request.method,
            endpoint=endpoint,
        ).observe(elapsed)

        if status_code >= 400:
            HTTP_ERRORS_TOTAL.labels(
                method=request.method,
                endpoint=endpoint,
                status_code=status_str,
            ).inc()


@app.get("/", tags=["Info"])
def root() -> dict[str, object]:
    """Return service metadata and available endpoints."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "status": "running",
        "endpoints": ["/", "/health", "/predict", "/metrics", "/docs"],
    }


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Operations"],
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthResponse}},
)
def health_check() -> JSONResponse:
    """Report application and model readiness for Docker and deployment checks."""
    ready = model_service.is_ready
    payload = HealthResponse(
        status="healthy" if ready else "unhealthy",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        model_loaded=ready,
    )
    code = status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload.model_dump())


@app.post("/predict", response_model=PredictionResponse, tags=["Inference"])
def predict_risk(payload: PredictionRequest) -> PredictionResponse:
    """Predict operational risk level and probability score from telemetry features."""
    if not model_service.is_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Inference model is not ready",
        )

    try:
        result = model_service.predict(
            temperature=payload.temperature,
            humidity=payload.humidity,
            traffic=payload.traffic,
        )
    except Exception as exc:
        logger.exception("Model inference failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Inference failed",
        ) from exc

    PREDICTION_REQUESTS_TOTAL.labels(risk=result.risk).inc()
    PREDICTION_SCORE_HISTOGRAM.observe(result.score)

    return PredictionResponse(risk=result.risk, score=result.score)


@app.get("/metrics", tags=["Monitoring"])
def metrics() -> Response:
    """Expose Prometheus metrics in text exposition format."""
    body, content_type = render_metrics()
    return Response(content=body, media_type=content_type)
