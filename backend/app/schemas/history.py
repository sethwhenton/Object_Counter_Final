from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class HistoryItem(BaseModel):
    id: str
    object_type: str
    mode: str
    predicted_count: int
    corrected_count: Optional[int] = None
    confidence: float
    image_path: str
    timestamp: datetime

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    items: list[HistoryItem]
    total: int
