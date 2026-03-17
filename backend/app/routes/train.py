import os
import uuid
import shutil
from datetime import datetime
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..db.database import get_db
from ..db.models import TrainedModel, User
from ..schemas.count import TrainResponse
from ..services.embeddings import extract_image_embedding
import numpy as np

router = APIRouter(prefix="/train", tags=["train"])

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads", "training")
EMBEDDINGS_DIR = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "models", "user_models"
)


@router.post("", response_model=TrainResponse)
async def train_model(
    model_name: str = Form(...),
    username: str = Form(...),
    images: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    if not images:
        raise HTTPException(status_code=400, detail="At least one training image is required")

    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # --- Save training images temporarily ---
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    model_id = str(uuid.uuid4())
    saved_paths = []

    for img in images:
        ext = os.path.splitext(img.filename or "img.jpg")[1] or ".jpg"
        fname = f"{model_id}_{len(saved_paths)}{ext}"
        fpath = os.path.join(UPLOAD_DIR, fname)
        with open(fpath, "wb") as f:
            shutil.copyfileobj(img.file, f)
        saved_paths.append(fpath)

    # --- Extract embeddings from all training images ---
    embeddings = []
    for path in saved_paths:
        emb = extract_image_embedding(path)
        if emb is not None:
            embeddings.append(emb)

    if not embeddings:
        raise HTTPException(status_code=500, detail="Failed to extract embeddings from training images")

    # Average all training image embeddings → single prototype vector
    prototype = np.mean(np.stack(embeddings), axis=0)

    # --- Save embedding to disk ---
    os.makedirs(EMBEDDINGS_DIR, exist_ok=True)
    emb_path = os.path.join(EMBEDDINGS_DIR, f"{model_id}.npy")
    np.save(emb_path, prototype)

    # --- Save model record to DB ---
    now = datetime.utcnow()
    trained_model = TrainedModel(
        id=model_id,
        user_id=user.id,
        name=model_name,
        embedding_path=emb_path,
        training_image_count=len(embeddings),
        created_at=now,
    )
    db.add(trained_model)
    user.models_trained = (user.models_trained or 0) + 1
    db.commit()
    db.refresh(trained_model)

    return TrainResponse(
        model_id=trained_model.id,
        name=trained_model.name,
        training_image_count=trained_model.training_image_count,
        created_at=trained_model.created_at,
    )
