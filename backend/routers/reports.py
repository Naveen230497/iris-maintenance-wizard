from fastapi import APIRouter
from ..utils.database import get_db
from ..intelligence.llm_engine import llm
import json

router = APIRouter(tags=["reports"])

@router.get("")
@router.get("/")
def list_reports(limit: int = 10, offset: int = 0):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT incident_id as id, title, severity as type, date FROM incidents ORDER BY date DESC LIMIT ? OFFSET ?", (limit, offset))
        incidents = cursor.fetchall()
        
        cursor.execute("SELECT record_id as id, description as title, type, date FROM maintenance_records ORDER BY date DESC LIMIT ? OFFSET ?", (limit, offset))
        maintenance = cursor.fetchall()
        
        reports = []
        for r in incidents:
            d = dict(r)
            d["size"] = f"{(len(d.get('title', '')) * 12) / 1024:.1f} KB"
            reports.append(d)
            
        for r in maintenance:
            d = dict(r)
            d["size"] = f"{(len(d.get('title', '')) * 24) / 1024:.1f} KB"
            reports.append(d)
            
        return reports

@router.get("/summary/plant")
async def plant_summary():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT equipment_id, name, status, health_score FROM equipment")
        equipment = [dict(r) for r in cursor.fetchall()]
        
        cursor.execute("SELECT equipment_id, severity, title FROM alerts WHERE status='active' ORDER BY created_at DESC LIMIT 5")
        alerts = [dict(r) for r in cursor.fetchall()]

    prompt = f"""
    You are IRIS, an industrial AI. Lead with 1-2 specific financial figures 
    (downtime cost, cascade risk exposure). Then give the plant health summary. 
    Keep it under 80 words. Be direct, not reassuring. Do not use bullet points.
    
    Plant Data:
    Equipment Status: {json.dumps(equipment)}
    Active Alerts: {json.dumps(alerts)}
    """
    
    summary = await llm.generate_response(prompt)
    return {"summary": summary}
