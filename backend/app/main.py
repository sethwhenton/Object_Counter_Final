from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from .routes import auth, count, train, correct, history, models
from .db.database import engine
from .db import models as db_models

# Create all tables on startup if they don't exist
db_models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Smart Object Counter API",
    description="AI-powered object counting with zero-shot and few-shot learning",
    version="1.0.0",
)

# CORS — allow the Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(auth.router)
app.include_router(count.router)
app.include_router(train.router)
app.include_router(correct.router)
app.include_router(history.router)
app.include_router(models.router)

# Serve uploaded images as static files
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.get("/")
def root():
    return {"status": "ok", "message": "Smart Object Counter API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}
