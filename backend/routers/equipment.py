from fastapi import APIRouter, HTTPException, Query
from ..utils.database import get_db

router = APIRouter(tags=["equipment"])

@router.get("")
@router.get("/")
def list_equipment(limit: int = 100, offset: int = 0):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM equipment LIMIT ? OFFSET ?", (limit, offset))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

@router.get("/{equipment_id}")
def get_equipment(equipment_id: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM equipment WHERE equipment_id = ?", (equipment_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Equipment not found")
        return dict(row)

@router.get("/twin/data")
def get_twin_data():
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Get all machines
        cursor.execute("SELECT equipment_id, name, status, health_score, downtime_cost_per_hour, base_repair_cost FROM equipment")
        machines = cursor.fetchall()
        
        # Get dependencies
        cursor.execute("SELECT upstream_equipment_id, downstream_equipment_id, impact_factor FROM machine_dependencies")
        deps = cursor.fetchall()
        
        # Build cascade map
        cascade_map = {}
        for d in deps:
            up = d["upstream_equipment_id"]
            if up not in cascade_map:
                cascade_map[up] = []
            cascade_map[up].append({
                "id": d["downstream_equipment_id"],
                "factor": d["impact_factor"]
            })
            
        result = {}
        # Hardcoded positions for the 3D layout to keep it looking good
        POSITIONS = {
            'BF-BLWR-001': [-3, 0, 2],
            'SMS-CAS-001': [-1, 0, 0],
            'HSM-RM-001': [1, 0, 0],
            'HSM-FM-003': [-1, 0, -2],
            'HSM-COL-001': [2, 0, -2],
            'CRM-PL-001': [4, 0, -2],
            'COB-PH-002': [1, 0, 2],
            'PP-TG-001': [3, 0, 2]
        }
        
        for m in machines:
            m_id = m["equipment_id"]
            result[m_id] = {
                "name": m["name"],
                "pos": POSITIONS.get(m_id, [0, 0, 0]),
                # Proxy RUL from health score for the visualizer
                "rul": int(m["health_score"] / 2.0),
                "status": m["status"],
                "downtimeCost": m["downtime_cost_per_hour"] * 8, # 8 hour shift cost
                "repairCost": m["base_repair_cost"],
                "confidence": 85, # Default confidence
                "cascade": cascade_map.get(m_id, [])
            }
            
        return result

@router.get("/{equipment_id}/history")
def get_equipment_history(equipment_id: str, limit: int = Query(50, le=500)):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT timestamp, sensor_id, value 
            FROM (
                SELECT timestamp, sensor_id, value 
                FROM sensor_readings 
                WHERE equipment_id = ? 
                ORDER BY timestamp DESC
                LIMIT ?
            )
            ORDER BY timestamp ASC
        ''', (equipment_id, limit * 10)) # fetch enough to cover multiple sensors
        rows = cursor.fetchall()
        
        history_map = {}
        for row in rows:
            ts = row["timestamp"]
            time_key = ts[:19]
            if time_key not in history_map:
                history_map[time_key] = {"time": time_key}
            s_id = row["sensor_id"]
            if s_id.startswith(f"{equipment_id}-"):
                s_id = s_id.replace(f"{equipment_id}-", "")
            history_map[time_key][s_id] = row["value"]
            
        sorted_history = sorted(list(history_map.values()), key=lambda x: x["time"])[-limit:]
        return sorted_history
