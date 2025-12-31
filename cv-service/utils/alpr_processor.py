"""
ALPR Processor for entry/exit cameras
"""

import cv2
import numpy as np
from loguru import logger
from datetime import datetime
from typing import Optional
import asyncio


class ALPRProcessor:
    """Processes entry/exit camera frames for license plate recognition"""

    def __init__(self, plate_detector, redis_client, socket_client):
        """
        Initialize ALPR processor

        Args:
            plate_detector: LicensePlateDetector instance
            redis_client: RedisClient instance
            socket_client: SocketIOClient instance
        """
        self.plate_detector = plate_detector
        self.redis_client = redis_client
        self.socket_client = socket_client

        # Track recently detected plates to avoid duplicates
        self.recent_detections = {}
        self.cooldown_seconds = 30  # Don't detect same plate within 30 seconds

    async def process_frame(self, frame: np.ndarray, camera_type: str = 'entry'):
        """
        Process a frame from entry/exit camera

        Args:
            frame: Video frame
            camera_type: 'entry' or 'exit'
        """
        try:
            # Detect and read plates
            detections = self.plate_detector.process_frame(frame)

            for detection in detections:
                plate_number = detection['plate_number']
                confidence = detection['confidence']

                # Check if recently detected
                if self._is_recently_detected(plate_number, camera_type):
                    continue

                # Record detection
                self._record_detection(plate_number, camera_type)

                logger.info(f"{camera_type.upper()}: Detected plate {plate_number} (confidence: {confidence:.2f})")

                # Prepare event data
                event_data = {
                    'plate_number': plate_number,
                    'confidence': confidence,
                    'camera_type': camera_type,
                    'timestamp': datetime.now().isoformat(),
                    'bbox': detection['bbox']
                }

                # Publish to Redis
                channel = 'vehicle-entry' if camera_type == 'entry' else 'vehicle-exit'
                await self.redis_client.publish(channel, event_data)

                # Emit to backend via Socket.IO
                await self.socket_client.emit(channel, event_data)

                logger.info(f"Published {camera_type} event for plate {plate_number}")

        except Exception as e:
            logger.error(f"Error processing {camera_type} frame: {e}")

    def _is_recently_detected(self, plate_number: str, camera_type: str) -> bool:
        """Check if plate was recently detected"""
        key = f"{camera_type}_{plate_number}"

        if key in self.recent_detections:
            last_time = self.recent_detections[key]
            elapsed = (datetime.now() - last_time).total_seconds()

            if elapsed < self.cooldown_seconds:
                return True

        return False

    def _record_detection(self, plate_number: str, camera_type: str):
        """Record detection time"""
        key = f"{camera_type}_{plate_number}"
        self.recent_detections[key] = datetime.now()

        # Cleanup old entries
        self._cleanup_old_detections()

    def _cleanup_old_detections(self):
        """Remove old detection records"""
        now = datetime.now()
        to_remove = []

        for key, timestamp in self.recent_detections.items():
            elapsed = (now - timestamp).total_seconds()
            if elapsed > self.cooldown_seconds * 2:
                to_remove.append(key)

        for key in to_remove:
            del self.recent_detections[key]
