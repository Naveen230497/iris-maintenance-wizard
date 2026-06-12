from pydantic import BaseModel
from typing import Optional

class MaintenanceRecord(BaseModel):
    record_id: str
    equipment_id: str
    date: str
    type: str
    category: Optional[str] = None
    description: str
    root_cause: Optional[str] = None
    failure_mode: Optional[str] = None
    symptoms: Optional[str] = None
    actions_taken: Optional[str] = None
    parts_used: Optional[str] = None
    technician: Optional[str] = None
    downtime_hours: Optional[float] = None
    cost_inr: Optional[float] = None
    shift: Optional[str] = None
    outcome: Optional[str] = None
    follow_up: Optional[str] = None
    created_at: Optional[str] = None
