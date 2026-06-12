from pydantic import BaseModel
from typing import Optional

class Sensor(BaseModel):
    sensor_id: str
    equipment_id: str
    sensor_name: str
    sensor_type: str
    unit: str
    normal_min: Optional[float] = None
    normal_max: Optional[float] = None
    alarm_low: Optional[float] = None
    alarm_high: Optional[float] = None
    trip_low: Optional[float] = None
    trip_high: Optional[float] = None
    is_active: Optional[int] = 1
