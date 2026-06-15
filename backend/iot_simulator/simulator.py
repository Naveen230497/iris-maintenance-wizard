import asyncio
import time
from datetime import datetime, timezone
from .profiles import EQUIPMENT_PROFILES, generate_reading
from ..agents.sentinel import sentinel

def _insert_and_prune(readings, should_prune):
    try:
        from ..utils.database import get_db, prune_sensor_readings
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.executemany('''
                INSERT INTO sensor_readings (sensor_id, equipment_id, timestamp, value)
                VALUES (?, ?, ?, ?)
            ''', readings)
            conn.commit()
        if should_prune:
            prune_sensor_readings()
    except Exception as e:
        print(f"Error inserting readings: {e}")

class IoTSimulator:
    def __init__(self, websocket_manager=None):
        self.ws = websocket_manager
        self.time_acceleration = 360
        self.emit_interval = 1.0
        self.simulated_time = time.time()
        self.insertion_count = 0
        
    async def start(self):
        print("Starting IoT Simulator...")
        try:
            from ..utils.database import get_db
            with get_db() as conn:
                cursor = conn.cursor()
                
                # Auto-populate all sensors from profiles to prevent FOREIGN KEY constraint failures
                sensors_data = []
                for eq_id, config in EQUIPMENT_PROFILES.items():
                    for s_name, s_cfg in config["sensors"].items():
                        s_id = f"{eq_id}-{s_name}"
                        sensors_data.append((s_id, eq_id, s_name, "sensor", s_cfg["unit"], 0.0, s_cfg["mean"]+s_cfg["std"], None, s_cfg["mean"]+s_cfg["std"]*3, None, s_cfg["mean"]+s_cfg["std"]*5))
                cursor.executemany('INSERT OR IGNORE INTO sensors (sensor_id, equipment_id, sensor_name, sensor_type, unit, normal_min, normal_max, alarm_low, alarm_high, trip_low, trip_high) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', sensors_data)
                conn.commit()
        except Exception as e:
            print(f"Failed to connect to DB or auto-populate sensors in simulator: {e}")
            
        try:
            while True:
                self.simulated_time += self.emit_interval * self.time_acceleration
                
                readings_to_insert = []
                
                for eq_id, config in EQUIPMENT_PROFILES.items():
                    for sensor_name, sensor_config in config["sensors"].items():
                        val = generate_reading(eq_id, sensor_name, sensor_config, self.simulated_time)
                        
                        reading = {
                            "equipment_id": eq_id,
                            "sensor": sensor_name,
                            "value": round(val, 2),
                            "unit": sensor_config["unit"],
                            "timestamp": datetime.now(timezone.utc).isoformat()
                        }
                        
                        readings_to_insert.append((f"{eq_id}-{sensor_name}", eq_id, reading["timestamp"], round(val, 2)))
                        
                        # Feed to sentinel
                        alert = sentinel.process_reading(reading)
                        
                        if self.ws:
                            await self.ws.broadcast({"type": "sensor_reading", "data": reading})
                            if alert:
                                await self.ws.broadcast({"type": "alert", "data": alert})
                                
                if readings_to_insert:
                    self.insertion_count += 1
                    should_prune = (self.insertion_count % 1000 == 0)
                    await asyncio.to_thread(_insert_and_prune, readings_to_insert, should_prune)
                        
                await asyncio.sleep(self.emit_interval)
        except asyncio.CancelledError:
            print("Simulator task cancelled.")

simulator = IoTSimulator()
