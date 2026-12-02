"""Scikit-learn risk prediction model using Pandas and LogisticRegression."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


FEATURE_COLUMNS = ["temperature", "humidity", "traffic"]


@dataclass(frozen=True)
class PredictionResult:
    """Structured output returned by the risk model."""

    risk: str
    score: float


def _build_training_dataset(seed: int = 42, samples: int = 600) -> tuple[pd.DataFrame, pd.Series]:
    """Generate deterministic operational telemetry data for model training."""
    rng = np.random.default_rng(seed)

    temperature = rng.uniform(10.0, 45.0, size=samples)
    humidity = rng.uniform(20.0, 95.0, size=samples)
    traffic = rng.uniform(20.0, 500.0, size=samples)

    df = pd.DataFrame(
        {
            "temperature": temperature,
            "humidity": humidity,
            "traffic": traffic,
        }
    )

    # Higher temperature, humidity, and traffic elevate operational risk.
    linear_signal = (
        0.16 * (df["temperature"] - 25.0)
        + 0.05 * (df["humidity"] - 55.0)
        + 0.012 * (df["traffic"] - 200.0)
    )
    probabilities = 1.0 / (1.0 + np.exp(-linear_signal))
    labels = pd.Series((probabilities >= 0.5).astype(int), name="high_risk")
    return df, labels


class RiskModelService:
    """Encapsulates training and inference for operational risk scoring."""

    def __init__(self, high_threshold: float = 0.70, medium_threshold: float = 0.40) -> None:
        if not 0.0 < medium_threshold < high_threshold < 1.0:
            raise ValueError(
                "Thresholds must satisfy 0 < medium_threshold < high_threshold < 1"
            )
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold
        self._pipeline: Pipeline | None = None

    @property
    def is_ready(self) -> bool:
        """Return True once the scikit-learn pipeline has been trained."""
        return self._pipeline is not None

    def load(self) -> None:
        """Train and initialize the scikit-learn inference pipeline."""
        features, labels = _build_training_dataset()
        pipeline = Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                ("classifier", LogisticRegression(random_state=42, max_iter=500)),
            ]
        )
        pipeline.fit(features[FEATURE_COLUMNS], labels)
        self._pipeline = pipeline

    def predict(self, temperature: float, humidity: float, traffic: float) -> PredictionResult:
        """Predict risk category and probability score from telemetry inputs."""
        if self._pipeline is None:
            raise RuntimeError("Model pipeline is not loaded")

        input_frame = pd.DataFrame(
            [
                {
                    "temperature": float(temperature),
                    "humidity": float(humidity),
                    "traffic": float(traffic),
                }
            ],
            columns=FEATURE_COLUMNS,
        )
        raw_score = float(self._pipeline.predict_proba(input_frame)[0][1])
        score = round(min(max(raw_score, 0.0), 1.0), 2)

        if score >= self.high_threshold:
            risk = "HIGH"
        elif score >= self.medium_threshold:
            risk = "MEDIUM"
        else:
            risk = "LOW"

        return PredictionResult(risk=risk, score=score)
