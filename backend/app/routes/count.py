import os
import uuid
import shutil
from datetime import datetime
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from sqlalchemy.orm import Session
from ..db.database import get_db
from ..db.models import History, User
from ..schemas.count import CountResponse
from ..services.pipeline import count_objects_with_segments
from ..services.safety import is_military_content
from PIL import Image
import numpy as np

router = APIRouter(prefix="/count", tags=["count"])

# Where uploaded images are stored
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads")
SEGMENTS_DIR = os.path.join(UPLOAD_DIR, "segments")


@router.post("", response_model=CountResponse)
async def count(
    image: UploadFile = File(...),
    mode: str = Form(...),           # "zero-shot" | "few-shot"
    object_name: str = Form(""),     # zero-shot
    model_id: str = Form(""),        # few-shot
    username: str = Form(...),
    db: Session = Depends(get_db),
):
    # --- 1. Validate user ---
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # --- 2. Save uploaded image to disk ---
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    record_id = str(uuid.uuid4())
    ext = os.path.splitext(image.filename or "img.jpg")[1] or ".jpg"
    filename = f"{record_id}{ext}"
    image_path = os.path.join(UPLOAD_DIR, filename)

    with open(image_path, "wb") as f:
        shutil.copyfileobj(image.file, f)

    # --- 3. Safety check ---
    if is_military_content(image_path):
        return CountResponse(
            id=record_id,
            username=username,
            object_type=object_name or "unknown",
            mode=mode,
            predicted_count=0,
            confidence=0.0,
            is_restricted=True,
            segments=[],
            timestamp=datetime.utcnow(),
        )

    # --- 4. Resolve object label for few-shot ---
    label = object_name
    embedding_path = None
    if mode == "few-shot" and model_id:
        from ..db.models import TrainedModel
        tm = db.query(TrainedModel).filter(
            TrainedModel.id == model_id,
            TrainedModel.user_id == user.id,
        ).first()
        if tm:
            label = tm.name
            embedding_path = tm.embedding_path

    # --- 5. Run AI pipeline ---
    predicted_count, confidence, segment_candidates = count_objects_with_segments(
        image_path=image_path,
        object_name=label,
        mode=mode,
        embedding_path=embedding_path,
    )

    os.makedirs(SEGMENTS_DIR, exist_ok=True)
    record_segment_dir = os.path.join(SEGMENTS_DIR, record_id)
    os.makedirs(record_segment_dir, exist_ok=True)

    segments: list[dict] = []
    for segment in segment_candidates:
        crop = segment.get("crop")
        if crop is None or not isinstance(crop, np.ndarray):
            continue
        seg_name = f"seg_{segment['index']:02d}.jpg"
        seg_path = os.path.join(record_segment_dir, seg_name)
        Image.fromarray(crop.astype(np.uint8)).save(seg_path)
        segments.append(
            {
                "image_url": f"/uploads/segments/{record_id}/{seg_name}",
                "similarity": round(float(segment["score"]), 3),
                "index": int(segment["index"]),
            }
        )

    # --- 6. Save to history ---
    history = History(
        id=record_id,
        user_id=user.id,
        image_path=image_path,
        object_type=label,
        mode=mode,
        predicted_count=predicted_count,
        confidence=confidence,
        timestamp=datetime.utcnow(),
    )
    db.add(history)
    user.total_images = (user.total_images or 0) + 1
    db.commit()

    return CountResponse(
        id=record_id,
        username=username,
        object_type=label,
        mode=mode,
        predicted_count=predicted_count,
        confidence=confidence,
        is_restricted=False,
        segments=segments,
        timestamp=datetime.utcnow(),
    )
