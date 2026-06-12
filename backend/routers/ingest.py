from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from ..utils.database import get_db
from .websocket import manager
from ..agents.sentinel import sentinel

router = APIRouter(tags=["ingest"])


class SensorReading(BaseModel):
    """
    Schema for real-time sensor data ingestion.
    Send this from Arduino, Raspberry Pi, PLC, MQTT bridge, or any IoT device.
    """
    equipment_id: str           # e.g. "HSM-FM-003"
    sensor_name: str            # e.g. "vibration_radial", "bearing_temperature"
    value: float                # e.g. 3.45
    unit: Optional[str] = None  # e.g. "mm/s", "°C" (optional, for display)
    timestamp: Optional[str] = None  # ISO format, auto-filled if missing


class BulkSensorReading(BaseModel):
    """Schema for sending multiple readings at once."""
    readings: list[SensorReading]


@router.post("/reading")
async def ingest_single_reading(reading: SensorReading):
    """
    Ingest a single real-time sensor reading.
    
    Example curl:
        curl -X POST http://localhost:8000/api/v1/ingest/reading \
          -H "Content-Type: application/json" \
          -d '{"equipment_id": "HSM-FM-003", "sensor_name": "vibration_radial", "value": 4.21, "unit": "mm/s"}'
    
    Example Arduino/ESP32 (using HTTPClient):
        http.begin("http://<your-pc-ip>:8000/api/v1/ingest/reading");
        http.addHeader("Content-Type", "application/json");
        http.POST("{\"equipment_id\":\"HSM-FM-003\",\"sensor_name\":\"vibration_radial\",\"value\":4.21}");
    """
    ts = reading.timestamp or datetime.now().isoformat()
    sensor_id = f"{reading.equipment_id}-{reading.sensor_name}"

    # 1. Persist to database
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO sensor_readings (sensor_id, equipment_id, timestamp, value)
                VALUES (?, ?, ?, ?)
            ''', (sensor_id, reading.equipment_id, ts, reading.value))
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database write failed: {e}")

    # 2. Broadcast to WebSocket for live dashboard
    ws_payload = {
        "type": "sensor_reading",
        "data": {
            "equipment_id": reading.equipment_id,
            "sensor": reading.sensor_name,
            "value": round(reading.value, 2),
            "unit": reading.unit or "",
            "timestamp": ts
        }
    }
    await manager.broadcast(ws_payload)

    # 3. Run anomaly detection via Sentinel
    alert = sentinel.process_reading({
        "equipment_id": reading.equipment_id,
        "sensor_name": reading.sensor_name,
        "value": reading.value
    })
    
    if alert:
        await manager.broadcast({
            "type": "alert",
            "data": alert
        })

    return {
        "status": "ok",
        "sensor_id": sensor_id,
        "timestamp": ts,
        "anomaly": alert is not None
    }


@router.post("/bulk")
async def ingest_bulk_readings(bulk: BulkSensorReading):
    """
    Ingest multiple sensor readings at once.
    Useful for batch uploads from edge gateways or PLCs.
    """
    insert_data = []
    ws_payloads = []
    
    for reading in bulk.readings:
        ts = reading.timestamp or datetime.now().isoformat()
        sensor_id = f"{reading.equipment_id}-{reading.sensor_name}"
        insert_data.append((sensor_id, reading.equipment_id, ts, reading.value))
        
        ws_payloads.append({
            "type": "sensor_reading",
            "data": {
                "equipment_id": reading.equipment_id,
                "sensor": reading.sensor_name,
                "value": round(reading.value, 2),
                "unit": reading.unit or "",
                "timestamp": ts
            }
        })

    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.executemany('''
                INSERT INTO sensor_readings (sensor_id, equipment_id, timestamp, value)
                VALUES (?, ?, ?, ?)
            ''', insert_data)
            conn.commit()

        # Broadcast each reading live and check anomalies
        for i, reading in enumerate(bulk.readings):
            await manager.broadcast(ws_payloads[i])
            
            alert = sentinel.process_reading({
                "equipment_id": reading.equipment_id,
                "sensor_name": reading.sensor_name,
                "value": reading.value
            })
            
            if alert:
                await manager.broadcast({
                    "type": "alert",
                    "data": alert
                })
                
        return {"ingested": len(insert_data), "status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Bulk database write failed: {e}")
