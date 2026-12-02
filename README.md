# CloudOps AI

**CloudOps AI** is a production-style machine learning inference service built with FastAPI and scikit-learn, wrapped in a complete open-source DevOps, DevSecOps, and observability stack. It demonstrates how to containerize an ML API securely, automate testing and container vulnerability scanning in CI/CD, validate deployments with health checks, and monitor live service telemetry with Prometheus and Grafana.

---

## 1. Project Overview

Many ML demos stop at training a model in a notebook. **CloudOps AI** bridges the gap between machine learning and operations by exposing a scikit-learn operational risk classifier behind a validated REST API and integrating it with:

- Automated unit and API testing (`pytest`)
- Non-root, health-checked containerization (`Docker`)
- Multi-service local orchestration (`Docker Compose`)
- Continuous Integration, container vulnerability scanning (`Trivy`), and deployment validation (`GitHub Actions`)
- Real-time metrics collection and pre-provisioned dashboards (`Prometheus` + `Grafana`)

---

## 2. Architecture

```text
                 GitHub
                   │
                   ▼
             GitHub Actions
                   │
        ┌──────────┼──────────┐
        ▼          ▼          ▼
      Tests     Docker      Trivy
                   │
                   ▼
             Docker Compose
                   │
        ┌──────────┼──────────┐
        ▼          ▼          ▼
     FastAPI   Prometheus   Grafana
        │          │          │
        └──────────┴──────────┘
              Monitoring
```

1. **Inference API (`FastAPI` + `scikit-learn` + `Pandas`)**: Trains a deterministic `StandardScaler` + `LogisticRegression` pipeline at startup and serves predictions over `/predict`.
2. **Metrics Exporter (`/metrics`)**: Middleware and inference handlers record request counts, HTTP error counts, request latency histograms, prediction counts by risk level, and model readiness.
3. **Prometheus**: Scrapes `/metrics` from the `cloudops-ai` container over the internal Docker bridge network every 5 seconds.
4. **Grafana**: Loads pre-provisioned Prometheus datasource and dashboard definitions automatically on startup.
5. **CI/CD & DevSecOps (`GitHub Actions` + `Trivy`)**: Runs `pytest`, builds the Docker image, scans it with Trivy, starts the container, and validates `/health`, `/predict`, and Docker `HEALTHCHECK`.

---

## 3. Features

- **ML Risk Scoring API**: Predicts `LOW`, `MEDIUM`, or `HIGH` operational risk and a probability score (`0.0`–`1.0`) from `temperature`, `humidity`, and `traffic`.
- **Strict Input Validation**: Pydantic v2 schemas enforce numeric types, physical bounds, finite values, and reject unknown fields with HTTP `422`.
- **Operational Health Endpoint**: `/health` verifies that both the web server and trained ML model are ready before returning HTTP `200`.
- **Prometheus Instrumentation**: Exposes total requests, per-endpoint request rates, 4xx/5xx error counts, request latency buckets, prediction counts, and model readiness.
- **Zero-Touch Grafana Provisioning**: Datasource and dashboard JSON are auto-loaded on `docker compose up`.
- **Security-Minded Container**: Runs on `python:3.11-slim` under a dedicated non-root user (`appuser`) with a built-in Python `HEALTHCHECK`.
- **Automated CI/CD + Trivy Gate**: Fails on test failures, build errors, health check failures, or fixable `CRITICAL` image vulnerabilities.

---

## 4. Technology Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.11+ |
| API Framework | FastAPI, Uvicorn, Pydantic |
| ML & Data | scikit-learn, Pandas, NumPy |
| Testing | Pytest, HTTPX |
| Containerization | Docker, Docker Compose |
| CI/CD | GitHub Actions |
| Security Scanning | Trivy (`aquasecurity/trivy-action`) |
| Monitoring & Visualization | Prometheus, Grafana |

---

## 5. Project Structure

```text
cloudops-ai/
│
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── main.py
│   ├── metrics.py
│   └── model.py
│
├── tests/
│   └── test_api.py
│
├── monitoring/
│   └── prometheus.yml
│
├── grafana/
│   └── provisioning/
│       ├── dashboards/
│       │   ├── cloudops-ai-dashboard.json
│       │   └── dashboards.yml
│       └── datasources/
│           └── prometheus.yml
│
├── scripts/
│   ├── deploy.sh
│   └── validate_deployment.py
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .dockerignore
├── .gitignore
└── README.md
```

---

## 6. Local Setup

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Git

### Steps

1. Clone the repository and move into the project directory:

   ```bash
   git clone https://github.com/rishabgiri68/DevFlow-AI.git
   cd DevFlow-AI
   ```

2. Create a virtual environment and install dependencies:

   **Linux / macOS:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

   **Windows (PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. (Optional) Create your local environment file from `.env.example`:

   ```bash
   cp .env.example .env
   ```

4. Run the API locally:

   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

   Interactive Swagger docs are available at `http://localhost:8000/docs`.

---

## 7. Docker Setup

Build and run the standalone API container:

```bash
docker build -t cloudops-ai .
docker run -d --name cloudops-ai -p 8000:8000 cloudops-ai
```

Verify container health status:

```bash
docker inspect --format='{{.State.Health.Status}}' cloudops-ai
```

Stop and remove the standalone container when finished:

```bash
docker rm -f cloudops-ai
```

---

## 8. Docker Compose Setup

Start FastAPI, Prometheus, and Grafana together:

```bash
docker compose up --build
```

Or run in detached mode:

```bash
docker compose up --build -d
```

Service endpoints:

- **FastAPI**: `http://localhost:8000`
- **Prometheus**: `http://localhost:9090`
- **Grafana**: `http://localhost:3000` (default credentials: `admin` / `admin`)

Stop the stack:

```bash
docker compose down
```

---

## 9. Running Tests

Run the Pytest suite against `/`, `/health`, `/predict`, invalid inputs, and `/metrics`:

```bash
pytest -v
```

---

## 10. CI/CD Pipeline Explanation

The workflow in [.github/workflows/ci.yml](.github/workflows/ci.yml) triggers automatically on every `push` and `pull_request` to `main`/`master`:

```text
Checkout code
      ↓
Set up Python 3.11 & cache pip
      ↓
Install requirements.txt
      ↓
Run Pytest suite
      ↓
Build Docker image (cloudops-ai:ci)
      ↓
Run Trivy vulnerability scan
      ↓
Start container & run validate_deployment.py
      ↓
Verify Docker HEALTHCHECK & clean up
```

The pipeline fails immediately if tests fail, the Docker build breaks, fixable `CRITICAL` vulnerabilities exist, or the container fails `/health`, `/predict`, or Docker health validation.

---

## 11. DevSecOps Explanation

Security practices embedded in the project:

- **Trivy Image Scanning**: Every CI run scans `cloudops-ai:ci` for OS and Python dependency CVEs. A table of `HIGH` and `CRITICAL` findings is printed for visibility, and a second gate fails the pipeline if any fixable `CRITICAL` vulnerability is detected.
- **Least-Privilege Container**: `Dockerfile` creates and switches to a non-root user (`appuser`) before launching Uvicorn.
- **Minimal Attack Surface**: Uses `python:3.11-slim`, excludes tests/git metadata via `.dockerignore`, and avoids installing extra utilities like `curl` by implementing the Docker `HEALTHCHECK` with Python's standard library.
- **Secret Hygiene**: `.gitignore` excludes `.env`, and `.env.example` holds only safe defaults.

---

## 12. Prometheus Setup

Prometheus is configured in [monitoring/prometheus.yml](monitoring/prometheus.yml) to scrape `cloudops-ai:8000/metrics` every 5 seconds.

Exposed application metrics include:

- `cloudops_http_requests_total{method, endpoint, status_code}`
- `cloudops_http_errors_total{method, endpoint, status_code}`
- `cloudops_http_request_duration_seconds_bucket{method, endpoint, le}`
- `cloudops_prediction_requests_total{risk}`
- `cloudops_prediction_score_bucket{le}`
- `cloudops_model_ready`

Verify target health in Prometheus at `http://localhost:9090/targets`.

---

## 13. Grafana Dashboard

Grafana automatically provisions:

- **Datasource**: [grafana/provisioning/datasources/prometheus.yml](grafana/provisioning/datasources/prometheus.yml) pointing to `http://prometheus:9090`
- **Dashboard**: [grafana/provisioning/dashboards/cloudops-ai-dashboard.json](grafana/provisioning/dashboards/cloudops-ai-dashboard.json) under folder **CloudOps AI**

Included sections and panels:

- **Service Overview**: API Availability (`UP`/`DOWN`), ML Model Status (`READY`/`NOT READY`), Total API Requests, Total Predictions, HTTP Error Rate (`%`), and `/predict` p95 Latency (`ms`)
- **HTTP Traffic & Latency**: Requests per Second by Endpoint, Response Latency (`p50`, `p95`, and average in `ms`), and HTTP Error Rate (`4xx` / `5xx`)
- **ML Risk & Score Analytics**: Risk Category Share donut chart (`LOW`, `MEDIUM`, `HIGH`), Predictions per Minute by Risk Level, and Predicted Risk Score Trend (`Avg` & `p95`)
- **Container Runtime Resources**: FastAPI Memory Usage (RSS) and FastAPI CPU Usage (`%`)

---

## 14. Health Checks

- **API Readiness (`/health`)**: Returns HTTP `200` with `{"status": "healthy", "model_loaded": true, ...}` only when the scikit-learn pipeline is loaded, and HTTP `503` otherwise.
- **Docker `HEALTHCHECK`**: Polls `http://127.0.0.1:8000/health` every 15 seconds (with a 10s start period and 3 retries).
- **Compose Dependency Ordering**: Prometheus waits for `cloudops-ai` to pass `condition: service_healthy`.

---

## 15. Deployment & Rollback Strategy

[scripts/validate_deployment.py](scripts/validate_deployment.py) implements automated post-start validation:

```text
Start container
      ↓
Wait for /health (HTTP 200 + model_loaded: true)
      ↓
Run /predict smoke test
      ↓
Healthy → Deployment successful
Unhealthy → Deployment failed (exit 1)
```

[scripts/deploy.sh](scripts/deploy.sh) wraps this validation with a simple **previous-image rollback**:

1. Tags the currently running `cloudops-ai:current` image as `cloudops-ai:previous`.
2. Builds and launches `cloudops-ai:latest`.
3. Runs `scripts/validate_deployment.py`.
4. If validation fails, stops the broken container and restarts `cloudops-ai:previous`.

---

## 16. Example API Requests

### Service Info

```bash
curl http://localhost:8000/
```

### Health Check

```bash
curl http://localhost:8000/health
```

### Prediction (High Risk Example)

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"temperature": 32, "humidity": 70, "traffic": 312}'
```

Example response:

```json
{
  "risk": "HIGH",
  "score": 1.0
}
```

### Invalid Input Example (HTTP 422)

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"temperature": 250, "humidity": 70, "traffic": 312}'
```

### Prometheus Metrics

```bash
curl http://localhost:8000/metrics
```

---

## 17. Screenshots

> Add real screenshots after running the stack locally and pushing to GitHub:

- `[Placeholder: GitHub Actions CI/CD passing workflow with Trivy scan output]`
- `[Placeholder: Prometheus Targets page showing cloudops-ai UP]`
- `[Placeholder: Grafana CloudOps AI Observability Dashboard]`
- `[Placeholder: FastAPI Swagger UI (/docs)]`

---

## 18. Future Improvements

- Persist and version trained model artifacts using MLflow or DVC
- Add structured JSON logging and correlation IDs per request
- Add Prometheus alerting rules (Alertmanager) for high error rates or latency spikes
- Push signed container images to GitHub Container Registry (GHCR) on tagged releases
