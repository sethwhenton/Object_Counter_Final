from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class SegmentPreview(BaseModel):
    image_url: str
    similarity: float
    index: int


class CountResponse(BaseModel):
    id: str
    username: str
    object_type: str
    mode: str
    predicted_count: int
    confidence: float
    is_restricted: bool = False
    segments: List[SegmentPreview] = Field(default_factory=list)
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


class RetrainFromFeedbackRequest(BaseModel):
    username: str
    object_type: str
    model_id: Optional[str] = None
    model_name: Optional[str] = None


class RetrainFromFeedbackResponse(BaseModel):
    model_id: str
    name: str
    training_image_count: int
    updated_existing: bool
    created_at: datetime


class UserModelResponse(BaseModel):
    id: str
    name: str
    training_image_count: int
    created_at: datetime

    class Config:
        from_attributes = True
