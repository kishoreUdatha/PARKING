"""
Slot Processor for overhead cameras
"""

import cv2
import numpy as np
from loguru import logger
from datetime import datetime
from typing import List, Dict
import asyncio


class SlotProcessor:
    """Processes overhead camera frames for slot occupancy detection"""

    def __init__(self, slot_classifier, camera_manager, redis_client, socket_client):
        """
        Initialize slot processor

        Args:
            slot_classifier: SlotOccupancyClassifier instance
            camera_manager: CameraManager instance
            redis_client: RedisClient instance
            socket_client: SocketIOClient instance
        """
        self.slot_classifier = slot_classifier
        self.camera_manager = camera_manager
        self.redis_client = redis_client
        self.socket_client = socket_client

        # Track slot states
        self.slot_states = {}

    async def process_all_cameras(self):
        """Process all overhead cameras"""
        try:
            # Get list of overhead cameras
            overhead_cameras = self._get_overhead_camera_ids()

            for camera_id in overhead_cameras:
                await self.process_camera(camera_id)

        except Exception as e:
            logger.error(f"Error processing overhead cameras: {e}")

    def _get_overhead_camera_ids(self) -> List[str]:
        """Get list of overhead camera IDs"""
        camera_ids = []

        for cam_id in self.camera_manager.cameras.keys():
            if cam_id not in ['entry', 'exit']:
                camera_ids.append(cam_id)

        return camera_ids

    async def process_camera(self, camera_id: str):
        """
        Process a single overhead camera

        Args:
            camera_id: Camera identifier
        """
        try:
            # Get latest frame
            frame = self.camera_manager.get_frame(camera_id)

            if frame is None:
                logger.warning(f"No frame available from camera {camera_id}")
                return

            # Get slot definitions for this camera
            slots = self.camera_manager.get_slots_for_camera(camera_id)

            if not slots:
                logger.warning(f"No slots configured for camera {camera_id}")
                return

            # Get homography matrix for perspective transform
            homography_matrix = self.camera_manager.get_homography_matrix(camera_id)

            # Apply perspective transform if available
            if homography_matrix is not None:
                frame = self._apply_perspective_transform(frame, homography_matrix)

            # Process slots in batches
            batch_size = 8
            slot_images = []
            slot_ids = []

            for slot in slots:
                slot_id = slot['id']
                coordinates = slot['coordinates']

                # Extract slot ROI
                slot_roi = self._extract_slot_roi(frame, coordinates)

                if slot_roi is not None:
                    slot_images.append(slot_roi)
                    slot_ids.append(slot_id)

            if not slot_images:
                return

            # Batch prediction
            predictions = self.slot_classifier.predict_batch(slot_images)

            # Process results
            updated_slots = []

            for slot_id, (status, confidence) in zip(slot_ids, predictions):
                # Convert to standard status
                new_status = 'occupied' if status == 'occupied' else 'available'

                # Check if status changed
                old_status = self.slot_states.get(slot_id)

                if old_status != new_status:
                    self.slot_states[slot_id] = new_status

                    updated_slots.append({
                        'slotId': slot_id,
                        'status': new_status,
                        'confidence': confidence,
                        'camera_id': camera_id,
                        'timestamp': datetime.now().isoformat()
                    })

                    logger.info(f"Slot {slot_id} status changed: {old_status} -> {new_status} (confidence: {confidence:.2f})")

            # Publish updates if any slots changed
            if updated_slots:
                update_data = {
                    'camera_id': camera_id,
                    'slots': updated_slots,
                    'timestamp': datetime.now().isoformat()
                }

                # Publish to Redis
                await self.redis_client.publish('slot-updates', update_data)

                # Emit to backend
                await self.socket_client.emit('slot-update', update_data)

                logger.info(f"Published {len(updated_slots)} slot updates from camera {camera_id}")

        except Exception as e:
            logger.error(f"Error processing camera {camera_id}: {e}")

    def _apply_perspective_transform(self, frame: np.ndarray, homography_matrix: np.ndarray) -> np.ndarray:
        """
        Apply perspective transform to get bird's-eye view

        Args:
            frame: Input frame
            homography_matrix: 3x3 homography matrix

        Returns:
            Transformed frame
        """
        try:
            height, width = frame.shape[:2]
            transformed = cv2.warpPerspective(
                frame,
                homography_matrix,
                (width, height)
            )
            return transformed
        except Exception as e:
            logger.error(f"Error applying perspective transform: {e}")
            return frame

    def _extract_slot_roi(self, frame: np.ndarray, coordinates: List[List[int]]) -> np.ndarray:
        """
        Extract parking slot ROI from frame

        Args:
            frame: Input frame
            coordinates: List of [x, y] points defining the slot polygon

        Returns:
            Cropped slot image or None
        """
        try:
            # Convert coordinates to numpy array
            pts = np.array(coordinates, dtype=np.int32)

            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(pts)

            # Add some padding
            padding = 5
            x = max(0, x - padding)
            y = max(0, y - padding)
            w = min(frame.shape[1] - x, w + 2 * padding)
            h = min(frame.shape[0] - y, h + 2 * padding)

            # Extract ROI
            roi = frame[y:y+h, x:x+w]

            if roi.size == 0:
                return None

            return roi

        except Exception as e:
            logger.error(f"Error extracting slot ROI: {e}")
            return None
