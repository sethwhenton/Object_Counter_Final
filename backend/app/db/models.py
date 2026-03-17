from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Stats (denormalised for quick dashboard access)
    total_images = Column(Integer, default=0)
    models_trained = Column(Integer, default=0)
    corrections_made = Column(Integer, default=0)

    histories = relationship("History", back_populates="user")
    models = relationship("TrainedModel", back_populates="user")


class TrainedModel(Base):
    __tablename__ = "trained_models"

    id = Column(String, primary_key=True, index=True)  # UUID
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    embedding_path = Column(String, nullable=False)  # path to .npy file
    training_image_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="models")


class History(Base):
    __tablename__ = "history"

    id = Column(String, primary_key=True, index=True)  # UUID
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    image_path = Column(String, nullable=False)
    object_type = Column(String, nullable=False)
    mode = Column(String, nullable=False)          # "zero-shot" | "few-shot"
    predicted_count = Column(Integer, nullable=False)
    corrected_count = Column(Integer, nullable=True)
    confidence = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="histories")
