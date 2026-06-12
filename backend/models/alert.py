from pydantic import BaseModel, Field
from typing import Optional

class Alert(BaseModel):
    alert_id: str
    equipment_id: str
    sensor_id: Optional[str] = None
    timestamp: str
    alert_type: str
    severity: str
    title: str
    description: str
    sensor_value: Optional[float] = None
    threshold: Optional[float] = None
    anomaly_score: Optional[float] = None
    ai_analysis: Optional[str] = None
    recommended_action: Optional[str] = None
    status: Optional[str] = "active"
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[str] = None
    resolved_at: Optional[str] = None
    resolution_notes: Optional[str] = None
    created_at: Optional[str] = None
