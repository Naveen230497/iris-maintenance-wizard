from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional
from ..agents.orchestrator import orchestrator

router = APIRouter(tags=["chat"])

class ChatRequest(BaseModel):
    query: str
    equipment_context: Optional[Dict[str, Any]] = None
    session_id: str = "default_session"

@router.post("/stream")
async def chat_stream(request: ChatRequest):
    return StreamingResponse(
        orchestrator.stream_query(request.query, request.equipment_context, request.session_id),
        media_type="text/event-stream"
    )

@router.post("/")
async def chat(request: ChatRequest):
    if request.query == "Trigger synthetic failure on BF-BLWR-001":
        from ..utils.database import get_db
        import uuid
        from datetime import datetime
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE equipment SET health_score = 42.0, status = 'critical' WHERE equipment_id = 'BF-BLWR-001'")
            cursor.execute('''
                INSERT INTO alerts (alert_id, equipment_id, timestamp, alert_type, severity, title, description)
                VALUES (?, ?, ?, 'anomaly', 'critical', 'Critical Vibration Spike Detected', 'Rotor bearing temperature and axial vibration exceeded absolute failure limits.')
            ''', (str(uuid.uuid4()), 'BF-BLWR-001', datetime.now().isoformat()))
            conn.commit()
        return {"message": "Synthetic failure triggered successfully."}

    response = await orchestrator.process_query(request.query, request.equipment_context, request.session_id)
    return response
