"""
End-to-end training verification using 3 rabbit images.

What it verifies:
1) API is reachable in-process (FastAPI TestClient)
2) User login/create works
3) Model training works with exactly 3 rabbit images
4) Trained model appears in user model list
5) Few-shot counting works with the new model

Run:
  venv\Scripts\python.exe scripts\test_training_rabbits.py
"""

from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.db.database import SessionLocal
from backend.app.db.models import User, TrainedModel, History


def log_step(title: str) -> None:
    print(f"\n=== {title} ===")


def cleanup_test_artifacts(username: str) -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        if not user:
            print(f"[cleanup] user '{username}' already absent")
            return

        histories = db.query(History).filter(History.user_id == user.id).all()
        for history in histories:
            image_path = history.image_path
            db.delete(history)
            if image_path and os.path.exists(image_path):
                try:
                    os.remove(image_path)
                except OSError:
                    pass

        models = db.query(TrainedModel).filter(TrainedModel.user_id == user.id).all()
        for model in models:
            embedding_path = model.embedding_path
            db.delete(model)
            if embedding_path and os.path.exists(embedding_path):
                try:
                    os.remove(embedding_path)
                except OSError:
                    pass

        db.delete(user)
        db.commit()
        print(
            f"[cleanup] removed user={username}, "
            f"history_items={len(histories)}, models={len(models)}"
        )
    finally:
        db.close()


def verify_no_leftover_test_users(prefix: str = "rabbit_train_test_") -> bool:
    db = SessionLocal()
    try:
        leftovers = db.query(User).filter(User.username.like(f"{prefix}%")).all()
        if leftovers:
            print("[cleanup] leftovers detected:")
            for user in leftovers:
                print(f"  - {user.username}")
            return False
        print("[cleanup] no leftover rabbit test users in DB")
        return True
    finally:
        db.close()


def main() -> int:
    log_step("Rabbit training verification started")

    data_dir = ROOT / "scripts" / "test_data" / "pipeline"
    training_images = [
        data_dir / "rabbit_1.jpg",
        data_dir / "rabbit_2.jpg",
        data_dir / "rabbit_3.jpg",
    ]
    count_test_image = data_dir / "rabbits_3.jpg"

    missing = [p for p in [*training_images, count_test_image] if not p.exists()]
    if missing:
        print("❌ Missing required image(s):")
        for path in missing:
            print(f"   - {path}")
        return 1

    print("✅ Found test images:")
    for path in training_images:
        print(f"   - {path.name} ({path.stat().st_size:,} bytes)")

    username = f"rabbit_train_test_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    model_name = f"rabbit_model_{datetime.utcnow().strftime('%H%M%S')}"

    client = TestClient(app)
    test_passed = False
    try:
        log_step("1) Create/Login test user")
        login_res = client.post("/auth/login", json={"username": username})
        print(f"status={login_res.status_code}")
        if login_res.status_code != 200:
            print(f"❌ Login failed: {login_res.text}")
            return 1
        print(f"✅ User ready: {username}")

        log_step("2) Train model with exactly 3 rabbit images")
        file_handles = []
        try:
            files = []
            for image_path in training_images:
                file_handle = image_path.open("rb")
                file_handles.append(file_handle)
                files.append(("images", (image_path.name, file_handle, "image/jpeg")))

            train_res = client.post(
                "/train",
                data={"model_name": model_name, "username": username},
                files=files,
            )
        finally:
            for handle in file_handles:
                handle.close()

        print(f"status={train_res.status_code}")
        if train_res.status_code != 200:
            print(f"❌ Training failed: {train_res.text}")
            return 1

        train_data = train_res.json()
        model_id = train_data["model_id"]
        image_count = train_data["training_image_count"]

        print(f"✅ Model trained: id={model_id}")
        print(f"   name={train_data['name']}")
        print(f"   training_image_count={image_count}")

        if image_count < 3:
            print("⚠️ Training succeeded but fewer than 3 image embeddings were used.")
            print("   Check image quality or embedding extraction logs.")

        log_step("3) Verify model is listed for user")
        models_res = client.get(f"/models/{username}")
        print(f"status={models_res.status_code}")
        if models_res.status_code != 200:
            print(f"❌ Fetching user models failed: {models_res.text}")
            return 1

        models = models_res.json()
        if not any(model["id"] == model_id for model in models):
            print("❌ Trained model was not found in user models list")
            return 1
        print(f"✅ Model found in list (total models for user: {len(models)})")

        log_step("4) Verify few-shot count path with new model")
        with count_test_image.open("rb") as fh:
            count_res = client.post(
                "/count",
                data={
                    "mode": "few-shot",
                    "username": username,
                    "model_id": model_id,
                    "object_name": "",
                },
                files={"image": (count_test_image.name, fh, "image/jpeg")},
            )

        print(f"status={count_res.status_code}")
        if count_res.status_code != 200:
            print(f"❌ Few-shot count failed: {count_res.text}")
            return 1

        count_data = count_res.json()
        print("✅ Few-shot inference completed")
        print(f"   object_type={count_data.get('object_type')}")
        print(f"   predicted_count={count_data.get('predicted_count')}")
        print(f"   confidence={count_data.get('confidence')}")
        print(f"   is_restricted={count_data.get('is_restricted')}")

        if count_data.get("is_restricted"):
            print("❌ Rabbit image should not be blocked by safety filter")
            return 1

        test_passed = True
        return 0
    finally:
        log_step("5) Cleanup test artifacts")
        cleanup_test_artifacts(username)
        no_leftovers = verify_no_leftover_test_users()
        if test_passed and no_leftovers:
            log_step("PASS")
            print("✅ Training verification passed and DB cleanup confirmed")
        elif test_passed and not no_leftovers:
            print("⚠️ Training passed but cleanup validation found leftovers")


if __name__ == "__main__":
    raise SystemExit(main())
