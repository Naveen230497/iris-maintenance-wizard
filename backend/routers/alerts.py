from fastapi import APIRouter, HTTPException
from ..utils.database import get_db

router = APIRouter(tags=["alerts"])

@router.get("")
@router.get("/")
def list_alerts(limit: int = 50, offset: int = 0):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM alerts WHERE status != 'acknowledged' AND status != 'resolved' ORDER BY timestamp DESC LIMIT ? OFFSET ?", (limit, offset))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

@router.put("/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM alerts WHERE alert_id = ?", (alert_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Alert not found")
            
        cursor.execute("UPDATE alerts SET status = 'acknowledged' WHERE alert_id = ?", (alert_id,))
        conn.commit()
        
        cursor.execute("SELECT * FROM alerts WHERE alert_id = ?", (alert_id,))
        return dict(cursor.fetchone())
