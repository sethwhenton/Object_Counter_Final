import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db.database import get_db
from ..db.models import History, User
from ..schemas.history import HistoryItem, HistoryResponse

router = APIRouter(prefix="/history", tags=["history"])


@router.get("/{username}", response_model=HistoryResponse)
def get_history(username: str, db: Session = Depends(get_db)):
    items = (
        db.query(History)
        .join(History.user)
        .filter(History.user.has(username=username))
        .order_by(History.timestamp.desc())
        .all()
    )
    return HistoryResponse(
        items=[HistoryItem.model_validate(item) for item in items],
        total=len(items),
    )


@router.delete("/{username}/{record_id}")
def delete_history_item(username: str, record_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    item = (
        db.query(History)
        .filter(History.id == record_id, History.user_id == user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="History record not found")

    image_path = item.image_path
    db.delete(item)
    user.total_images = max((user.total_images or 0) - 1, 0)
    db.commit()

    if image_path and os.path.exists(image_path):
        try:
            os.remove(image_path)
        except OSError:
            pass

    return {"success": True, "deleted_id": record_id}
