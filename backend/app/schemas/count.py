from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class CountResponse(BaseModel):
    id: str
    username: str
    object_type: str
    mode: str
    predicted_count: int
    confidence: float
    is_restricted: bool = False
    timestamp: datetime

    class Config:
        from_attributes = True


class CorrectionRequest(BaseModel):
    record_id: str
    corrected_count: int


class TrainResponse(BaseModel):
    model_id: str
    name: str
    training_image_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class UserModelResponse(BaseModel):
    id: str
    name: str
    training_image_count: int
    created_at: datetime

    class Config:
        from_attributes = True
