#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="${IMAGE_NAME:-cloudops-ai}"
CONTAINER_NAME="${CONTAINER_NAME:-cloudops-ai}"
PORT="${PORT:-8000}"

echo "Building image ${IMAGE_NAME}:latest..."
docker build -t "${IMAGE_NAME}:latest" .

if docker image inspect "${IMAGE_NAME}:current" >/dev/null 2>&1; then
  echo "Tagging current image as ${IMAGE_NAME}:previous for rollback fallback..."
  docker tag "${IMAGE_NAME}:current" "${IMAGE_NAME}:previous"
fi

echo "Stopping existing container (if running)..."
docker rm -f "${CONTAINER_NAME}" >/dev/null 2>&1 || true

echo "Starting ${CONTAINER_NAME} from ${IMAGE_NAME}:latest..."
docker run -d --name "${CONTAINER_NAME}" -p "${PORT}:8000" "${IMAGE_NAME}:latest"

if python3 scripts/validate_deployment.py \
  --url "http://127.0.0.1:${PORT}/health" \
  --predict-url "http://127.0.0.1:${PORT}/predict" \
  --timeout 45; then
  docker tag "${IMAGE_NAME}:latest" "${IMAGE_NAME}:current"
  echo "Deployment successful."
  exit 0
fi

echo "Deployment failed! Attempting rollback to ${IMAGE_NAME}:previous..."
docker rm -f "${CONTAINER_NAME}" >/dev/null 2>&1 || true

if docker image inspect "${IMAGE_NAME}:previous" >/dev/null 2>&1; then
  docker run -d --name "${CONTAINER_NAME}" -p "${PORT}:8000" "${IMAGE_NAME}:previous"
  python3 scripts/validate_deployment.py --url "http://127.0.0.1:${PORT}/health" --timeout 30
  echo "Rollback to ${IMAGE_NAME}:previous succeeded."
else
  echo "No previous image available for rollback."
fi

exit 1
