import asyncio
from ..intelligence.anomaly_detector import detector
from ..utils.database import get_db_connection
import json
from datetime import datetime, timezone
import logging
import uuid

logger = logging.getLogger(__name__)

class SentinelAgent:
    def __init__(self):
        self.window_size = 100
        self.buffers = {} # { equipment_id: { sensor_id: [values] } }
        self.last_alerts = {} # { "eq_id_sensor_id": timestamp }
        self.cooldown_seconds = 300 # default
        
    def process_reading(self, reading: dict) -> dict:
        """Processes a single real-time sensor reading and triggers alerts if needed."""
        eq_id = reading.get("equipment_id")
        sen_id = reading.get("sensor_name") or reading.get("sensor_id") or reading.get("sensor")
        val = reading.get("value")
        
        # Fixed boolean logic bug
        if eq_id is None or sen_id is None or val is None:
            return None
            
        if eq_id not in self.buffers:
            self.buffers[eq_id] = {}
        if sen_id not in self.buffers[eq_id]:
            self.buffers[eq_id][sen_id] = []
            
        self.buffers[eq_id][sen_id].append(val)
        if len(self.buffers[eq_id][sen_id]) > self.window_size:
            self.buffers[eq_id][sen_id].pop(0)
            
        # Run anomaly detection if we have enough data
        if len(self.buffers[eq_id][sen_id]) >= 20:
            anomaly_res = detector.detect_anomalies(self.buffers[eq_id][sen_id], sensor_id=f"{eq_id}_{sen_id}")
            
            # Start alerting above 0.6 threshold
            if anomaly_res["is_anomaly"] and anomaly_res["score"] > 0.6:
                alert_key = f"{eq_id}_{sen_id}"
                current_time = datetime.now(timezone.utc).timestamp()
                
                # Dynamic cooldown & severity logic
                score = anomaly_res["score"]
                
                if score > 0.9:
                    severity = "critical"
                    cooldown = 60 # 1 min for critical
                elif score > 0.75:
                    severity = "high"
                    cooldown = 180 # 3 min for high
                else:
                    severity = "warning"
                    cooldown = 300 # 5 min for warning
                
                if alert_key in self.last_alerts and current_time - self.last_alerts[alert_key] < cooldown:
                    return None # Suppress duplicate alert
                    
                self.last_alerts[alert_key] = current_time
                
                alert = {
                    "equipment_id": eq_id,
                    "sensor_id": sen_id,
                    "alert_type": "anomaly",
                    "severity": severity,
                    "title": f"Anomaly Detected on {sen_id}",
                    "description": f"Sensor value {val} deviated significantly from normal pattern.",
                    "sensor_value": val,
                    "anomaly_score": score,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                
                try:
                    from ..utils.database import get_db
                    with get_db() as conn:
                        cursor = conn.cursor()
                        
                        full_sensor_id = f"{eq_id}-{sen_id}"
                        
                        cursor.execute('''
                            INSERT INTO alerts (alert_id, equipment_id, sensor_id, timestamp, alert_type, severity, title, description, sensor_value, anomaly_score, status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (str(uuid.uuid4()), eq_id, full_sensor_id, alert["timestamp"], "anomaly", severity, alert["title"], alert["description"], val, score, "active"))
                        conn.commit()
                except Exception as e:
                    logger.error(f"Failed to persist alert to DB: {e}")
                    
                return alert
                
        return None

sentinel = SentinelAgent()
