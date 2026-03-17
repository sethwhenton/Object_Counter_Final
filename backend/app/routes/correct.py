from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db.database import get_db
from ..db.models import History, User
from ..schemas.count import CorrectionRequest

router = APIRouter(prefix="/correct", tags=["correct"])


@router.post("")
def submit_correction(request: CorrectionRequest, db: Session = Depends(get_db)):
    if request.corrected_count < 0:
        raise HTTPException(status_code=400, detail="Count cannot be negative")

    record = db.query(History).filter(History.id == request.record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    record.corrected_count = request.corrected_count

    # Increment user corrections_made stat
    user = db.query(User).filter(User.id == record.user_id).first()
    if user:
        user.corrections_made = (user.corrections_made or 0) + 1

    db.commit()
    return {"success": True, "record_id": request.record_id, "corrected_count": request.corrected_count}
