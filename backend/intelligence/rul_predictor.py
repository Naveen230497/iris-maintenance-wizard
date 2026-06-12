import logging
import math

logger = logging.getLogger(__name__)

class RULPredictor:
    def __init__(self):
        pass
        
    def predict_rul(self, equipment_id: str, sensor_trends: dict) -> dict:
        """
        Estimates Remaining Useful Life based on recent sensor trends.
        sensor_trends format: { "sensor_id": {"current": 4.5, "baseline": 3.0, "rate_per_day": 0.1, "threshold": 7.0, "data_points": 200} }
        """
        try:
            worst_rul = float('inf')
            critical_sensor = None
            min_confidence = 1.0
            
            if not sensor_trends:
                # Dangerous fallback fixed: Return explicit "Insufficient Data" rather than blind optimism
                return {"rul_days": -1, "confidence": 0.0, "critical_sensor": None, "error": "Insufficient Data"}
            
            for sensor_id, data in sensor_trends.items():
                current = data.get("current", 0)
                threshold = data.get("threshold", 100)
                rate = data.get("rate_per_day", 0.001)
                data_points = data.get("data_points", 20)
                
                # If already exceeded
                if current >= threshold:
                    return {"rul_days": 0, "confidence": 0.95, "critical_sensor": sensor_id}
                    
                # If degrading
                if rate > 0:
                    # Exponential degradation (Weibull approximation for late stage)
                    # current * exp(k * days) = threshold => days = ln(threshold/current) / k
                    # where k = rate / current
                    if current > 0 and threshold > current:
                        k = rate / current
                        if k > 0:
                            days_remaining = math.log(threshold / current) / k
                        else:
                            days_remaining = (threshold - current) / rate
                    else:
                        days_remaining = (threshold - current) / rate
                        
                    if days_remaining < worst_rul:
                        worst_rul = days_remaining
                        critical_sensor = sensor_id
                        
                        # Confidence based on data points and prediction horizon
                        dp_factor = min(1.0, data_points / 200.0)
                        horizon_factor = max(0.1, 1.0 - (days_remaining / 100.0))
                        min_confidence = 0.4 + (0.5 * dp_factor * horizon_factor)
                        
            if worst_rul == float('inf'):
                return {"rul_days": -1, "confidence": 0.0, "critical_sensor": None, "error": "No degrading trends found"}
                
            predicted_rul = min(90.0, max(0.0, worst_rul))
            
            return {
                "rul_days": round(predicted_rul, 1),
                "confidence": round(min_confidence, 2),
                "critical_sensor": critical_sensor
            }
        except Exception as e:
            logger.error(f"RUL prediction failed: {e}")
            return {"rul_days": -1, "confidence": 0.0, "critical_sensor": None, "error": str(e)}

predictor = RULPredictor()
