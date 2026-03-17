from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db.database import get_db
from ..db.models import User
from ..schemas.auth import LoginRequest, UserResponse, UserStats

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=UserResponse)
def login_or_create(request: LoginRequest, db: Session = Depends(get_db)):
    username = request.username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="Username cannot be empty")

    user = db.query(User).filter(User.username == username).first()

    if not user:
        # Auto-create on first login
        user = User(username=username)
        db.add(user)
        db.commit()
        db.refresh(user)

    return UserResponse(
        username=user.username,
        created_at=user.created_at,
        stats=UserStats(
            total_images=user.total_images,
            models_trained=user.models_trained,
            corrections_made=user.corrections_made,
        ),
    )
