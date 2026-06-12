from pydantic import BaseModel
from typing import Optional

class Equipment(BaseModel):
    equipment_id: str
    name: str
    equipment_type: str
    location: str
    sub_location: Optional[str] = None
    criticality: str
    install_date: Optional[str] = None
    last_maintenance: Optional[str] = None
    manufacturer: Optional[str] = None
    model_number: Optional[str] = None
    rated_power_kw: Optional[float] = None
    rated_speed_rpm: Optional[float] = None
    health_score: Optional[float] = 95.0
    status: Optional[str] = "running"
    downtime_cost_per_hour: Optional[float] = 0.0
    base_repair_cost: Optional[float] = 0.0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
