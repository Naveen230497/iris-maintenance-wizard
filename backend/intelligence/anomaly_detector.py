import numpy as np
from sklearn.ensemble import IsolationForest
import logging
import os
import joblib

logger = logging.getLogger(__name__)

class AnomalyDetector:
    def __init__(self, contamination=0.05, model_dir="./data/models"):
        self.contamination = contamination
        self.models = {}
        self.call_counts = {}
        self.history = {} # { sensor_id: [historical values] }
        self.model_dir = model_dir
        os.makedirs(self.model_dir, exist_ok=True)
        self._load_models()
        
    def _load_models(self):
        for filename in os.listdir(self.model_dir):
            if filename.endswith(".joblib"):
                sensor_id = filename.replace(".joblib", "")
                try:
                    state = joblib.load(os.path.join(self.model_dir, filename))
                    self.models[sensor_id] = state["model"]
                    self.call_counts[sensor_id] = state["call_count"]
                    self.history[sensor_id] = state["history"]
                except Exception as e:
                    logger.error(f"Failed to load model for {sensor_id}: {e}")

    def _save_model(self, sensor_id):
        try:
            state = {
                "model": self.models[sensor_id],
                "call_count": self.call_counts[sensor_id],
                "history": self.history[sensor_id]
            }
            joblib.dump(state, os.path.join(self.model_dir, f"{sensor_id}.joblib"))
        except Exception as e:
            logger.error(f"Failed to save model for {sensor_id}: {e}")

    def detect_anomalies(self, recent_data: list[float], sensor_id: str = "default") -> dict:
        """
        Takes a list of recent sensor values and returns an anomaly score 
        and boolean flag for the latest reading.
        """
        if not recent_data or len(recent_data) < 20:
            return {"is_anomaly": False, "score": 0.0}
            
        try:
            # We use a robust moving window Z-score for 1D time-series data
            # since IsolationForest performs poorly on very small 1D datasets
            history_window = recent_data[:-1] # use all but the latest for baseline
            latest_val = recent_data[-1]
            
            mean = np.mean(history_window)
            std = np.std(history_window)
            
            if std == 0:
                std = 0.001 # prevent division by zero
                
            z_score = abs(latest_val - mean) / std
            
            # Map Z-score to a 0.0 - 1.0 anomaly score
            # Z=2.0 -> 0.0
            # Z=3.5 -> 0.5 (Warning)
            # Z=5.0 -> 1.0 (Critical)
            score = max(0.0, min(1.0, (z_score - 2.0) / 3.0))
            is_anomaly = z_score > 3.0
            
            return {
                "is_anomaly": bool(is_anomaly),
                "score": float(score)
            }
        except Exception as e:
            logger.error(f"Anomaly detection failed: {e}")
            return {"is_anomaly": False, "score": 0.0}

detector = AnomalyDetector()
