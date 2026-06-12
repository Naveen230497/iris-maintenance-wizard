from pydantic import BaseModel
from typing import Optional

class Feedback(BaseModel):
    feedback_id: Optional[int] = None
    reference_type: str
    reference_id: str
    equipment_id: Optional[str] = None
    rating: str
    accuracy: Optional[str] = None
    correction: Optional[str] = None
    comment: Optional[str] = None
    engineer_id: Optional[str] = None
    created_at: Optional[str] = None
