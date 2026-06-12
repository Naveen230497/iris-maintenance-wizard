from ..intelligence.rul_predictor import predictor as rul_engine
from ..intelligence.llm_engine import llm
import json
import logging

logger = logging.getLogger(__name__)

class PredictorAgent:
    def __init__(self):
        self.system_prompt = "You are the Predictor Agent. Your job is to interpret numerical RUL (Remaining Useful Life) estimates and explain them clearly to maintenance engineers."
        
    async def predict(self, equipment_id: str, sensor_trends: dict) -> dict:
        if not sensor_trends:
            try:
                from ..utils.database import get_db
                with get_db() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        SELECT sensor_id, value, timestamp 
                        FROM sensor_readings 
                        WHERE equipment_id = ? 
                        ORDER BY timestamp DESC LIMIT 20
                    ''', (equipment_id,))
                    rows = cursor.fetchall()
                    
                    computed_trends = {}
                    for r in rows:
                        stype = r["sensor_id"]
                        val = r["value"]
                        if stype not in computed_trends:
                            computed_trends[stype] = {"values": []}
                        computed_trends[stype]["values"].append(val)
                    
                    # We need thresholds from the sensors table
                    cursor.execute('SELECT sensor_id, alarm_high FROM sensors WHERE equipment_id = ?', (equipment_id,))
                    sensor_metadata = {r["sensor_id"]: r["alarm_high"] for r in cursor.fetchall()}
                    
                    sensor_trends = {}
                    for stype, data in computed_trends.items():
                        vals = data["values"]
                        vals.reverse() # Oldest to newest
                        if len(vals) > 1:
                            rate = (vals[-1] - vals[0]) / max(1, len(vals))
                            
                            # Use DB threshold if available and not None, else fallback
                            alarm_high = sensor_metadata.get(stype)
                            if alarm_high is None:
                                alarm_high = vals[0] * 1.5 if vals[0] > 0 else 100.0
                                
                            # Calculate exact time difference if possible, otherwise fallback
                            # The simulator runs at 360x time acceleration (1s real = 6 min simulated)
                            # rate is change per 1 real second reading. 
                            # Change per simulated day = rate * 240 (since 240 simulated 6-min blocks in a day)
                            rate_per_day = rate * 240
                                
                            sensor_trends[stype] = {
                                "current": vals[-1],
                                "baseline": vals[0],
                                "rate_per_day": rate_per_day,
                                "threshold": alarm_high,
                                "data_points": len(vals)
                            }
            except Exception as e:
                logger.error(f"Predictor DB error: {e}")
                
        raw_prediction = rul_engine.predict_rul(equipment_id, sensor_trends)
        
        prompt = f"""
        Equipment: {equipment_id}
        Raw Prediction: {json.dumps(raw_prediction)}
        Sensor Trends: {json.dumps(sensor_trends)}
        
        Provide a JSON response with:
        - "rul_days": (number)
        - "confidence": (number)
        - "critical_sensor": (string)
        - "explanation": (string) A clear explanation of what is driving this prediction.
        """
        
        enriched = await llm.extract_json(prompt, system_instruction=self.system_prompt)
        
        if not enriched:
            enriched = raw_prediction
            enriched["explanation"] = "Based on trend analysis."
            
        return enriched

predictor = PredictorAgent()
