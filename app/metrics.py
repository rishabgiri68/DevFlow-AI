"""Prometheus metrics definitions and instrumentation helpers."""

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

HTTP_REQUESTS_TOTAL = Counter(
    "cloudops_http_requests_total",
    "Total number of HTTP requests processed",
    ["method", "endpoint", "status_code"],
)

HTTP_ERRORS_TOTAL = Counter(
    "cloudops_http_errors_total",
    "Total number of HTTP error responses (4xx and 5xx)",
    ["method", "endpoint", "status_code"],
)

HTTP_REQUEST_LATENCY_SECONDS = Histogram(
    "cloudops_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

PREDICTION_REQUESTS_TOTAL = Counter(
    "cloudops_prediction_requests_total",
    "Total number of ML risk predictions served",
    ["risk"],
)

PREDICTION_SCORE_HISTOGRAM = Histogram(
    "cloudops_prediction_score",
    "Distribution of predicted risk scores",
    buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
)

MODEL_READY = Gauge(
    "cloudops_model_ready",
    "Whether the ML inference model is loaded and ready (1 = ready, 0 = not ready)",
)


def render_metrics() -> tuple[bytes, str]:
    """Serialize Prometheus metrics in exposition format."""
    return generate_latest(), CONTENT_TYPE_LATEST
