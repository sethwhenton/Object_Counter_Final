from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db.database import get_db
from ..db.models import TrainedModel, User
from ..schemas.count import UserModelResponse

router = APIRouter(prefix="/models", tags=["models"])


@router.get("/{username}", response_model=list[UserModelResponse])
def get_user_models(username: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return []

    models = (
        db.query(TrainedModel)
        .filter(TrainedModel.user_id == user.id)
        .order_by(TrainedModel.created_at.desc())
        .all()
    )
    return [UserModelResponse.model_validate(m) for m in models]


@router.delete("/{model_id}")
def delete_model(model_id: str, db: Session = Depends(get_db)):
    model = db.query(TrainedModel).filter(TrainedModel.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    # Adjust user stat
    user = db.query(User).filter(User.id == model.user_id).first()
    if user and user.models_trained and user.models_trained > 0:
        user.models_trained -= 1

    db.delete(model)
    db.commit()
    return {"success": True, "deleted_model_id": model_id}
