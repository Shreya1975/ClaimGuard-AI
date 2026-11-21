import sys
import os

# Add parent directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from app.ml.anomaly_detector import ClaimAnomalyDetector

if __name__ == "__main__":
    detector = ClaimAnomalyDetector()
    result = detector.train_and_save(n_samples=500)
    print(f"ClaimGuard AI Anomaly Detector successfully trained and persisted:")
    print(result)
