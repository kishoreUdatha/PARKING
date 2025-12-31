"""
Camera Manager for handling multiple camera streams
"""

import cv2
import json
import threading
from typing import Dict, Optional
from loguru import logger
import time
import numpy as np


class CameraManager:
    """Manages multiple camera streams"""

    def __init__(self, camera_config_path: str, slots_config_path: str):
        """
        Initialize camera manager

        Args:
            camera_config_path: Path to cameras.json config
            slots_config_path: Path to slots.json config
        """
        self.camera_config_path = camera_config_path
        self.slots_config_path = slots_config_path

        self.cameras = {}
        self.frames = {}
        self.threads = {}
        self.running = {}

        self.camera_config = None
        self.slots_config = None

        self.total_detections = 0
        self.start_time = time.time()

        self._load_configs()
        self._initialize_cameras()

    def _load_configs(self):
        """Load configuration files"""
        try:
            with open(self.camera_config_path, 'r') as f:
                self.camera_config = json.load(f)
            logger.info(f"Loaded camera config from {self.camera_config_path}")

            with open(self.slots_config_path, 'r') as f:
                self.slots_config = json.load(f)
            logger.info(f"Loaded slots config from {self.slots_config_path}")

        except Exception as e:
            logger.error(f"Error loading configs: {e}")
            self.camera_config = {}
            self.slots_config = {}

    def _initialize_cameras(self):
        """Initialize all camera streams"""
        if not self.camera_config:
            logger.warning("No camera configuration found")
            return

        # Initialize entry camera
        if 'entry_camera' in self.camera_config:
            self._start_camera('entry', self.camera_config['entry_camera'])

        # Initialize exit camera
        if 'exit_camera' in self.camera_config:
            self._start_camera('exit', self.camera_config['exit_camera'])

        # Initialize overhead cameras
        if 'overhead_cameras' in self.camera_config:
            for idx, cam_config in enumerate(self.camera_config['overhead_cameras']):
                cam_id = cam_config.get('id', f'overhead_{idx}')
                self._start_camera(cam_id, cam_config)

    def _start_camera(self, camera_id: str, config: dict):
        """
        Start a single camera stream

        Args:
            camera_id: Unique camera identifier
            config: Camera configuration dict
        """
        if not config.get('enabled', True):
            logger.info(f"Camera {camera_id} is disabled")
            return

        url = config.get('url')

        if not url:
            logger.warning(f"No URL provided for camera {camera_id}")
            return

        try:
            # Check for demo mode
            demo_mode = self.camera_config.get('demo_mode', {})
            if demo_mode.get('enabled', False) and demo_mode.get('use_sample_video', False):
                sample_videos = demo_mode.get('sample_video_paths', {})
                camera_type = config.get('type', 'overhead')

                if camera_type in sample_videos:
                    url = sample_videos[camera_type]
                    logger.info(f"Using sample video for {camera_id}: {url}")

            # Open camera
            cap = cv2.VideoCapture(url)

            if not cap.isOpened():
                logger.error(f"Failed to open camera {camera_id} at {url}")
                return

            self.cameras[camera_id] = cap
            self.running[camera_id] = True
            self.frames[camera_id] = None

            # Start capture thread
            thread = threading.Thread(
                target=self._capture_loop,
                args=(camera_id,),
                daemon=True
            )
            thread.start()
            self.threads[camera_id] = thread

            logger.info(f"Started camera {camera_id}")

        except Exception as e:
            logger.error(f"Error starting camera {camera_id}: {e}")

    def _capture_loop(self, camera_id: str):
        """
        Continuous capture loop for a camera

        Args:
            camera_id: Camera identifier
        """
        cap = self.cameras[camera_id]
        frame_count = 0

        while self.running.get(camera_id, False):
            try:
                ret, frame = cap.read()

                if not ret:
                    logger.warning(f"Failed to read frame from {camera_id}, reconnecting...")
                    time.sleep(1)

                    # Try to reconnect
                    cap.release()
                    time.sleep(2)

                    # Reinitialize
                    config = self._get_camera_config(camera_id)
                    if config:
                        url = config.get('url')
                        cap = cv2.VideoCapture(url)
                        self.cameras[camera_id] = cap

                        if not cap.isOpened():
                            logger.error(f"Failed to reconnect to camera {camera_id}")
                            break

                    continue

                # Store latest frame
                self.frames[camera_id] = frame
                frame_count += 1

                # Small delay to prevent CPU overload
                time.sleep(0.01)

            except Exception as e:
                logger.error(f"Error in capture loop for {camera_id}: {e}")
                time.sleep(1)

        # Cleanup
        if cap:
            cap.release()

        logger.info(f"Capture loop ended for {camera_id}")

    def _get_camera_config(self, camera_id: str) -> Optional[dict]:
        """Get configuration for a specific camera"""
        if camera_id == 'entry':
            return self.camera_config.get('entry_camera')
        elif camera_id == 'exit':
            return self.camera_config.get('exit_camera')
        else:
            # Overhead camera
            for cam in self.camera_config.get('overhead_cameras', []):
                if cam.get('id') == camera_id:
                    return cam
        return None

    def get_frame(self, camera_id: str) -> Optional[np.ndarray]:
        """
        Get the latest frame from a camera

        Args:
            camera_id: Camera identifier

        Returns:
            Latest frame or None
        """
        return self.frames.get(camera_id)

    def get_slots_for_camera(self, camera_id: str) -> list:
        """
        Get slot definitions for a specific camera

        Args:
            camera_id: Camera identifier

        Returns:
            List of slot definitions
        """
        if camera_id in self.slots_config:
            return self.slots_config[camera_id].get('slots', [])
        return []

    def get_homography_matrix(self, camera_id: str) -> Optional[np.ndarray]:
        """
        Get homography matrix for perspective transform

        Args:
            camera_id: Camera identifier

        Returns:
            Homography matrix as numpy array or None
        """
        if camera_id in self.slots_config:
            matrix = self.slots_config[camera_id].get('homography_matrix')
            if matrix:
                return np.array(matrix, dtype=np.float32)
        return None

    def release_camera(self, camera_id: str):
        """Release a specific camera"""
        if camera_id in self.running:
            self.running[camera_id] = False

        if camera_id in self.cameras:
            self.cameras[camera_id].release()

        logger.info(f"Released camera {camera_id}")

    def release_all(self):
        """Release all cameras"""
        for camera_id in list(self.cameras.keys()):
            self.release_camera(camera_id)

        logger.info("All cameras released")

    def get_active_camera_count(self) -> int:
        """Get number of active cameras"""
        return len([cid for cid, running in self.running.items() if running])

    def get_total_detections(self) -> int:
        """Get total detections count"""
        return self.total_detections

    def increment_detections(self, count: int = 1):
        """Increment detection counter"""
        self.total_detections += count

    def get_uptime(self) -> float:
        """Get service uptime in seconds"""
        return time.time() - self.start_time
