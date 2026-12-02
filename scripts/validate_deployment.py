"""Deployment health and smoke-test validation script for CloudOps AI."""

from __future__ import annotations

import argparse
import http.client
import json
import sys
import time
import urllib.error
import urllib.request


def check_health(health_url: str, timeout: float = 3.0) -> tuple[bool, str]:
    """Query the /health endpoint and verify status and model readiness."""
    try:
        with urllib.request.urlopen(health_url, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            if response.status != 200:
                return False, f"Unexpected HTTP status {response.status}"
            data = json.loads(body)
            if data.get("status") != "healthy" or data.get("model_loaded") is not True:
                return False, f"Unhealthy payload: {data}"
            return True, f"Healthy ({data})"
    except (
        urllib.error.URLError,
        http.client.HTTPException,
        OSError,
        TimeoutError,
        json.JSONDecodeError,
    ) as exc:
        return False, str(exc)


def check_predict(predict_url: str, timeout: float = 3.0) -> tuple[bool, str]:
    """Send a sample inference request to confirm /predict works end-to-end."""
    payload = json.dumps({"temperature": 32, "humidity": 70, "traffic": 312}).encode("utf-8")
    req = urllib.request.Request(
        predict_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            if response.status != 200:
                return False, f"Unexpected HTTP status {response.status}"
            data = json.loads(body)
            if data.get("risk") not in {"LOW", "MEDIUM", "HIGH"} or "score" not in data:
                return False, f"Invalid prediction response: {data}"
            return True, f"Prediction smoke test passed ({data})"
    except (
        urllib.error.URLError,
        http.client.HTTPException,
        OSError,
        TimeoutError,
        json.JSONDecodeError,
    ) as exc:
        return False, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate CloudOps AI deployment health.")
    parser.add_argument("--url", default="http://127.0.0.1:8000/health", help="Health check URL")
    parser.add_argument("--predict-url", default="", help="Optional /predict URL for smoke testing")
    parser.add_argument("--timeout", type=int, default=45, help="Max seconds to wait for health")
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between retries")
    args = parser.parse_args()

    deadline = time.monotonic() + args.timeout
    last_message = "No attempts made"

    while time.monotonic() < deadline:
        healthy, message = check_health(args.url)
        last_message = message
        if healthy:
            print(f"[PASS] Health check: {message}")
            if args.predict_url:
                ok, pred_msg = check_predict(args.predict_url)
                if not ok:
                    print(f"[FAIL] Prediction check: {pred_msg}", file=sys.stderr)
                    return 1
                print(f"[PASS] {pred_msg}")
            print("Deployment validation PASSED.")
            return 0
        print(f"[WAIT] Waiting for healthy response ({message})...")
        time.sleep(args.interval)

    print(f"[FAIL] Deployment validation FAILED after {args.timeout}s: {last_message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
