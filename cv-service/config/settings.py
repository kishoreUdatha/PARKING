"""
Configuration settings for CV Service
"""

import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # Backend
    BACKEND_SOCKET_URL: str = "http://localhost:5000"

    # Model paths
    YOLO_MODEL_PATH: str = "./weights/yolov8n-plates.pt"
    RESNET_MODEL_PATH: str = "./weights/resnet50-slots.pth"

    # Model settings
    MODEL_DEVICE: str = "cpu"  # 'cpu' or 'cuda'
    CONFIDENCE_THRESHOLD: float = 0.5
    IOU_THRESHOLD: float = 0.45

    # Processing settings
    PROCESSING_FPS: int = 10
    FRAME_SKIP: int = 2
    BATCH_SIZE: int = 4

    # Config paths
    CAMERA_CONFIG_PATH: str = "../config/cameras.json"
    SLOTS_CONFIG_PATH: str = "../config/slots.json"

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./logs/cv_service.log"

    # Demo mode
    DEMO_MODE: bool = True
    USE_SAMPLE_VIDEO: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
