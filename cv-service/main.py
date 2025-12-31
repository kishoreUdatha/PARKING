"""
Smart Parking CV Service - Main Entry Point
Handles license plate recognition and parking slot detection
"""

import os
import sys
import asyncio
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import uvicorn

# Import modules
from config.settings import settings
from utils.logger_config import setup_logger
from models.plate_detector import LicensePlateDetector
from models.slot_classifier import SlotOccupancyClassifier
from utils.camera_manager import CameraManager
from utils.redis_client import RedisClient
from utils.socket_client import SocketIOClient

# Setup logger
setup_logger()

# Global instances
plate_detector = None
slot_classifier = None
camera_manager = None
redis_client = None
socket_client = None
processing_task = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown"""
    global plate_detector, slot_classifier, camera_manager, redis_client, socket_client, processing_task

    logger.info("Starting CV Service...")

    try:
        # Initialize Redis client
        redis_client = RedisClient(settings.REDIS_URL)
        await redis_client.connect()
        logger.info("Redis client connected")

        # Initialize Socket.io client
        socket_client = SocketIOClient(settings.BACKEND_SOCKET_URL)
        await socket_client.connect()
        logger.info("Socket.io client connected")

        # Initialize models
        logger.info("Loading YOLO license plate detector...")
        plate_detector = LicensePlateDetector(
            model_path=settings.YOLO_MODEL_PATH,
            device=settings.MODEL_DEVICE,
            confidence_threshold=settings.CONFIDENCE_THRESHOLD
        )

        logger.info("Loading ResNet slot occupancy classifier...")
        slot_classifier = SlotOccupancyClassifier(
            model_path=settings.RESNET_MODEL_PATH,
            device=settings.MODEL_DEVICE
        )

        # Initialize camera manager
        camera_manager = CameraManager(
            camera_config_path=settings.CAMERA_CONFIG_PATH,
            slots_config_path=settings.SLOTS_CONFIG_PATH
        )

        logger.info("CV Service initialized successfully")

        # Start background processing
        processing_task = asyncio.create_task(start_processing())

        yield

    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise

    finally:
        # Shutdown
        logger.info("Shutting down CV Service...")

        if processing_task:
            processing_task.cancel()
            try:
                await processing_task
            except asyncio.CancelledError:
                pass

        if camera_manager:
            camera_manager.release_all()

        if socket_client:
            await socket_client.disconnect()

        if redis_client:
            await redis_client.disconnect()

        logger.info("CV Service shut down complete")


# Create FastAPI app
app = FastAPI(
    title="Smart Parking CV Service",
    description="Computer Vision service for ALPR and slot detection",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "models_loaded": plate_detector is not None and slot_classifier is not None,
        "cameras_active": camera_manager.get_active_camera_count() if camera_manager else 0
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Smart Parking CV Service",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/stats")
async def get_stats():
    """Get service statistics"""
    if not camera_manager:
        return {"error": "Camera manager not initialized"}

    return {
        "active_cameras": camera_manager.get_active_camera_count(),
        "total_detections": camera_manager.get_total_detections(),
        "uptime": camera_manager.get_uptime()
    }


async def start_processing():
    """Main processing loop"""
    logger.info("Starting main processing loop...")

    try:
        # Start entry/exit camera monitoring
        asyncio.create_task(process_entry_exit_cameras())

        # Start overhead camera monitoring
        asyncio.create_task(process_overhead_cameras())

        # Keep task running
        while True:
            await asyncio.sleep(1)

    except asyncio.CancelledError:
        logger.info("Processing loop cancelled")
    except Exception as e:
        logger.error(f"Error in processing loop: {e}")


async def process_entry_exit_cameras():
    """Process entry and exit cameras for license plate detection"""
    logger.info("Starting entry/exit camera processing...")

    from utils.alpr_processor import ALPRProcessor

    alpr_processor = ALPRProcessor(
        plate_detector=plate_detector,
        redis_client=redis_client,
        socket_client=socket_client
    )

    while True:
        try:
            # Process entry camera
            entry_frame = camera_manager.get_frame('entry')
            if entry_frame is not None:
                await alpr_processor.process_frame(entry_frame, camera_type='entry')

            # Process exit camera
            exit_frame = camera_manager.get_frame('exit')
            if exit_frame is not None:
                await alpr_processor.process_frame(exit_frame, camera_type='exit')

            await asyncio.sleep(1.0 / settings.PROCESSING_FPS)

        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in entry/exit processing: {e}")
            await asyncio.sleep(1)


async def process_overhead_cameras():
    """Process overhead cameras for slot occupancy detection"""
    logger.info("Starting overhead camera processing...")

    from utils.slot_processor import SlotProcessor

    slot_processor = SlotProcessor(
        slot_classifier=slot_classifier,
        camera_manager=camera_manager,
        redis_client=redis_client,
        socket_client=socket_client
    )

    while True:
        try:
            await slot_processor.process_all_cameras()
            await asyncio.sleep(3.0)  # Check every 3 seconds

        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in overhead processing: {e}")
            await asyncio.sleep(3)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )
