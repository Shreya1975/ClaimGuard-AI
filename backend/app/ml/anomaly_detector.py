import os
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime, date
import numpy as np
import joblib
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from app.utils.logger import logger

MODEL_DIR = os.path.join(os.path.dirname(__file__))
MODEL_PATH = os.path.join(MODEL_DIR, "isolation_forest_model.joblib")

FEATURE_NAMES = [
    "claim_amount",
    "estimated_damage_amount",
    "amount_ratio",
    "submission_lag_days",
    "is_motor",
    "third_party_involved",
    "document_count",
    "missing_doc_count",
    "inconsistency_count",
    "high_severity_count"
]

class ClaimAnomalyDetector:
    """
    Hybrid Machine Learning Anomaly Detection Module using Isolation Forest.
    Detects multivariate statistical outliers in insurance claims.
    """

    def __init__(self, model_path: str = MODEL_PATH):
        self.model_path = model_path
        self.scaler: Optional[StandardScaler] = None
        self.model: Optional[IsolationForest] = None
        self.feature_means: Dict[str, float] = {}
        self.feature_stds: Dict[str, float] = {}
        self._ensure_model_loaded()

    def _ensure_model_loaded(self):
        """Loads trained Isolation Forest model or trains one if missing."""
        if os.path.exists(self.model_path):
            try:
                bundle = joblib.load(self.model_path)
                self.scaler = bundle.get("scaler")
                self.model = bundle.get("model")
                self.feature_means = bundle.get("feature_means", {})
                self.feature_stds = bundle.get("feature_stds", {})
                logger.info(f"Loaded existing Isolation Forest model from {self.model_path}")
                return
            except Exception as e:
                logger.warning(f"Failed to load Isolation Forest model: {e}. Retraining...")

        # Train a new model on verified synthetic historical claim distribution
        self.train_and_save()

    def _extract_feature_vector(self, data: Dict[str, Any]) -> np.ndarray:
        """
        Converts claim attributes and documentary metrics into numerical feature vector.
        """
        claim_amt = float(data.get("claim_amount") or 0.0)
        est_amt = float(data.get("estimated_damage_amount") or claim_amt or 1.0)
        if est_amt <= 0:
            est_amt = 1.0
        amount_ratio = claim_amt / est_amt

        # Calculate submission lag days
        incident_dt = data.get("incident_date")
        if isinstance(incident_dt, str):
            try:
                incident_dt = datetime.strptime(incident_dt[:10], "%Y-%m-%d").date()
            except Exception:
                incident_dt = date.today()
        elif not isinstance(incident_dt, date):
            incident_dt = date.today()

        submission_dt = data.get("created_at") or date.today()
        if isinstance(submission_dt, str):
            try:
                submission_dt = datetime.strptime(submission_dt[:10], "%Y-%m-%d").date()
            except Exception:
                submission_dt = date.today()
        elif isinstance(submission_dt, datetime):
            submission_dt = submission_dt.date()

        lag_days = max(0, (submission_dt - incident_dt).days)

        is_motor = 1.0 if str(data.get("category", "")).lower() == "motor" else 0.0
        third_party = 1.0 if data.get("third_party_involved") else 0.0
        doc_count = float(len(data.get("documents", [])))
        missing_count = float(len(data.get("missing_documents", [])))
        inconsistency_count = float(len(data.get("inconsistencies", [])))
        high_severity_count = float(len(data.get("high_severity_findings", [])))

        vec = np.array([
            claim_amt,
            est_amt,
            amount_ratio,
            float(lag_days),
            is_motor,
            third_party,
            doc_count,
            missing_count,
            inconsistency_count,
            high_severity_count
        ], dtype=np.float64)

        return vec

    def train_and_save(self, n_samples: int = 350) -> Dict[str, Any]:
        """
        Generates a calibrated synthetic distribution of 350 historical insurance claims
        (incorporating normal operational claims and ~8% realistic anomalies) to train
        the Isolation Forest.
        """
        logger.info(f"Training ClaimGuard Isolation Forest anomaly detector with {n_samples} synthetic claims...")
        np.random.seed(42)

        # 1. Normal claims distribution (~92% of claims)
        n_normal = int(n_samples * 0.92)

        # Motor claims: 15k to 110k INR, ratio 0.95 to 1.15, lag 1 to 14 days
        # Property claims: 40k to 400k INR, ratio 0.90 to 1.20, lag 2 to 21 days
        normal_is_motor = np.random.choice([0.0, 1.0], size=n_normal, p=[0.45, 0.55])
        
        motor_amounts = np.random.normal(45000, 18000, size=n_normal).clip(12000, 180000)
        prop_amounts = np.random.normal(180000, 75000, size=n_normal).clip(35000, 650000)
        normal_amounts = np.where(normal_is_motor == 1.0, motor_amounts, prop_amounts)

        normal_ratios = np.random.normal(1.02, 0.08, size=n_normal).clip(0.85, 1.25)
        normal_est_amounts = normal_amounts / normal_ratios
        normal_lags = np.random.exponential(5.0, size=n_normal).clip(0, 28)
        normal_third_party = np.random.choice([0.0, 1.0], size=n_normal, p=[0.85, 0.15])
        normal_doc_counts = np.random.normal(5.0, 1.0, size=n_normal).clip(3, 8).round()
        normal_missing = np.random.choice([0.0, 1.0], size=n_normal, p=[0.90, 0.10])
        normal_inconsistencies = np.random.choice([0.0, 1.0], size=n_normal, p=[0.88, 0.12])
        normal_high_sev = np.zeros(n_normal)

        X_normal = np.column_stack([
            normal_amounts,
            normal_est_amounts,
            normal_ratios,
            normal_lags,
            normal_is_motor,
            normal_third_party,
            normal_doc_counts,
            normal_missing,
            normal_inconsistencies,
            normal_high_sev
        ])

        # 2. Anomalous claims distribution (~8% of claims)
        n_anom = n_samples - n_normal
        anom_is_motor = np.random.choice([0.0, 1.0], size=n_anom)
        # Anomalies have inflated ratios (1.8x to 3.5x), heavy lags (60 to 180 days), or multiple inconsistencies
        anom_amounts = np.random.uniform(90000, 950000, size=n_anom)
        anom_ratios = np.random.uniform(1.6, 4.0, size=n_anom)
        anom_est_amounts = anom_amounts / anom_ratios
        anom_lags = np.random.uniform(35, 150, size=n_anom)
        anom_third_party = np.random.choice([0.0, 1.0], size=n_anom, p=[0.5, 0.5])
        anom_doc_counts = np.random.uniform(1, 4, size=n_anom).round()
        anom_missing = np.random.uniform(2, 5, size=n_anom).round()
        anom_inconsistencies = np.random.uniform(2, 5, size=n_anom).round()
        anom_high_sev = np.random.uniform(1, 3, size=n_anom).round()

        X_anom = np.column_stack([
            anom_amounts,
            anom_est_amounts,
            anom_ratios,
            anom_lags,
            anom_is_motor,
            anom_third_party,
            anom_doc_counts,
            anom_missing,
            anom_inconsistencies,
            anom_high_sev
        ])

        X = np.vstack([X_normal, X_anom])

        # Calculate feature distributions for explainability
        feature_means = {name: float(np.mean(X[:, i])) for i, name in enumerate(FEATURE_NAMES)}
        feature_stds = {name: float(np.std(X[:, i]) + 1e-6) for i, name in enumerate(FEATURE_NAMES)}

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        model = IsolationForest(
            n_estimators=100,
            contamination=0.08,
            random_state=42,
            max_samples="auto"
        )
        model.fit(X_scaled)

        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        bundle = {
            "scaler": scaler,
            "model": model,
            "feature_names": FEATURE_NAMES,
            "feature_means": feature_means,
            "feature_stds": feature_stds,
            "trained_at": datetime.now().isoformat(),
            "n_samples": n_samples
        }
        joblib.dump(bundle, self.model_path)

        self.scaler = scaler
        self.model = model
        self.feature_means = feature_means
        self.feature_stds = feature_stds

        logger.info(f"Isolation Forest model trained and saved to {self.model_path}")
        return {
            "status": "trained",
            "n_samples": n_samples,
            "features": FEATURE_NAMES
        }

    def predict(self, claim_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assesses a claim for multivariate anomalies.
        Returns anomaly flag, score, feature deviation breakdown, and limitations disclaimer.
        """
        if self.scaler is None or self.model is None:
            self._ensure_model_loaded()

        raw_vec = self._extract_feature_vector(claim_data)
        scaled_vec = self.scaler.transform(raw_vec.reshape(1, -1))

        # Isolation forest prediction: 1 = normal, -1 = outlier
        pred = self.model.predict(scaled_vec)[0]
        is_anomaly = bool(pred == -1)

        # Decision function: lower values mean more anomalous (typically in range -0.5 to 0.5)
        decision_score = float(self.model.decision_function(scaled_vec)[0])
        
        # Normalize score into 0.0 - 1.0 (where 1.0 indicates highest anomaly likelihood)
        # Typically decision_score ranges from -0.3 (very anomalous) to +0.25 (very normal)
        normalized_anomaly_score = max(0.0, min(1.0, round((0.20 - decision_score) / 0.40, 3)))

        # Explainability: identify which features deviated >= 1.75 standard deviations from median/mean
        contributing_factors = []
        for i, name in enumerate(FEATURE_NAMES):
            val = float(raw_vec[i])
            mean = self.feature_means.get(name, 0.0)
            std = self.feature_stds.get(name, 1.0)
            z_score = (val - mean) / std

            if abs(z_score) >= 1.75:
                direction = "higher" if z_score > 0 else "lower"
                contributing_factors.append({
                    "feature": name,
                    "value": round(val, 2),
                    "expected_mean": round(mean, 2),
                    "z_score": round(z_score, 2),
                    "interpretation": f"{name.replace('_', ' ').title()} is significantly {direction} than baseline distribution."
                })

        return {
            "is_anomaly": is_anomaly,
            "anomaly_score": normalized_anomaly_score,
            "decision_score": round(decision_score, 4),
            "algorithm": "Isolation Forest (scikit-learn)",
            "contributing_features": contributing_factors,
            "reasons": [cf["interpretation"] for cf in contributing_factors],
            "risk_percentile": int(round(normalized_anomaly_score * 100)),
            "limitations_disclaimer": (
                "Isolation Forest identifies multidimensional mathematical outliers against historical distributions. "
                "An anomaly indicator signifies statistical atypicality requiring adjuster attention, "
                "and must never be construed as an accusation of fraud or automated denial."
            )
        }

claim_anomaly_detector = ClaimAnomalyDetector()
