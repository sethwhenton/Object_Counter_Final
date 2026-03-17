import os
import uuid
import shutil
from datetime import datetime
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..db.database import get_db
from ..db.models import TrainedModel, User, History
from ..schemas.count import TrainResponse, RetrainFromFeedbackRequest, RetrainFromFeedbackResponse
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


@router.post("/retrain-from-feedback", response_model=RetrainFromFeedbackResponse)
def retrain_from_feedback(
    request: RetrainFromFeedbackRequest,
    db: Session = Depends(get_db),
):
    object_type = request.object_type.strip()
    if not object_type:
        raise HTTPException(status_code=400, detail="object_type is required")

    user = db.query(User).filter(User.username == request.username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    feedback_rows = (
        db.query(History)
        .filter(
            History.user_id == user.id,
            History.object_type == object_type,
            History.corrected_count.isnot(None),
        )
        .all()
    )

    if not feedback_rows:
        raise HTTPException(status_code=400, detail="No corrected samples found for this object type")

    weighted_embeddings: list[np.ndarray] = []
    used_samples = 0
    for row in feedback_rows:
        if not os.path.exists(row.image_path):
            continue

        emb = extract_image_embedding(row.image_path)
        if emb is None:
            continue

        repeats = max(int(row.corrected_count or 0), 1)
        weighted_embeddings.extend([emb] * repeats)
        used_samples += 1

    if not weighted_embeddings:
        raise HTTPException(status_code=500, detail="Failed to extract embeddings from corrected samples")

    prototype = np.mean(np.stack(weighted_embeddings), axis=0)

    os.makedirs(EMBEDDINGS_DIR, exist_ok=True)

    now = datetime.utcnow()
    model = None
    updated_existing = False
    if request.model_id:
        model = db.query(TrainedModel).filter(
            TrainedModel.id == request.model_id,
            TrainedModel.user_id == user.id,
        ).first()
        if not model:
            raise HTTPException(status_code=404, detail="Model not found")
        updated_existing = True

    if model is None:
        inferred_name = request.model_name.strip() if request.model_name else object_type
        model = (
            db.query(TrainedModel)
            .filter(
                TrainedModel.user_id == user.id,
                TrainedModel.name == inferred_name,
            )
            .first()
        )
        if model:
            updated_existing = True
        else:
            model = TrainedModel(
                id=str(uuid.uuid4()),
                user_id=user.id,
                name=inferred_name,
                embedding_path=os.path.join(EMBEDDINGS_DIR, f"{str(uuid.uuid4())}.npy"),
                training_image_count=0,
                created_at=now,
            )
            db.add(model)
            user.models_trained = (user.models_trained or 0) + 1

    if not model.embedding_path:
        model.embedding_path = os.path.join(EMBEDDINGS_DIR, f"{model.id}.npy")

    np.save(model.embedding_path, prototype)
    model.training_image_count = int(model.training_image_count or 0) + used_samples

    db.commit()
    db.refresh(model)

    return RetrainFromFeedbackResponse(
        model_id=model.id,
        name=model.name,
        training_image_count=model.training_image_count,
        updated_existing=updated_existing,
        created_at=model.created_at,
    )
