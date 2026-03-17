from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class LoginRequest(BaseModel):
    username: str


class UserStats(BaseModel):
    total_images: int
    models_trained: int
    corrections_made: int


class UserResponse(BaseModel):
    username: str
    created_at: datetime
    stats: UserStats

    class Config:
        from_attributes = True
