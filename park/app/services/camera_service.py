import cv2
import threading
import queue
import time
from datetime import datetime
from app.services.license_plate_detector import LicensePlateDetector
from app.services.slot_detector import SlotDetector
from config.config import Config


class CameraService:
    """Background service for continuous camera processing"""

    def __init__(self, socketio, db):
        """Initialize camera service"""
        self.socketio = socketio
        self.db = db
        self.running = False
        self.threads = []

        # Camera captures
        self.entry_camera = None
        self.exit_camera = None
        self.parking_lot_camera = None

        # Detectors
        self.license_plate_detector = None
        self.slot_detector = None

        # Queues for processing
        self.entry_queue = queue.Queue(maxsize=10)
        self.exit_queue = queue.Queue(maxsize=10)
        self.slot_queue = queue.Queue(maxsize=10)

        # Last detection times (to avoid duplicate detections)
        self.last_detections = {}
        self.detection_cooldown = 5  # seconds

        # Slot detection interval
        self.slot_detection_interval = Config.SLOT_DETECTION_INTERVAL

    def initialize_detectors(self):
        """Initialize computer vision detectors"""
        try:
            print("Initializing detectors...")
            self.license_plate_detector = LicensePlateDetector()
            self.slot_detector = SlotDetector()
            print("Detectors initialized successfully")
        except Exception as e:
            print(f"Error initializing detectors: {e}")
            raise

    def initialize_cameras(self):
        """Initialize camera captures"""
        try:
            print("Initializing cameras...")

            # Entry camera
            self.entry_camera = cv2.VideoCapture(Config.ENTRY_CAMERA_URL)
            if self.entry_camera.isOpened():
                print(f"Entry camera connected: {Config.ENTRY_CAMERA_URL}")
            else:
                print(f"Warning: Could not connect to entry camera")

            # Exit camera
            self.exit_camera = cv2.VideoCapture(Config.EXIT_CAMERA_URL)
            if self.exit_camera.isOpened():
                print(f"Exit camera connected: {Config.EXIT_CAMERA_URL}")
            else:
                print(f"Warning: Could not connect to exit camera")

            # Parking lot camera
            self.parking_lot_camera = cv2.VideoCapture(Config.PARKING_LOT_CAMERA_URL)
            if self.parking_lot_camera.isOpened():
                print(f"Parking lot camera connected: {Config.PARKING_LOT_CAMERA_URL}")
            else:
                print(f"Warning: Could not connect to parking lot camera")

        except Exception as e:
            print(f"Error initializing cameras: {e}")

    def start(self):
        """Start all camera processing threads"""
        if self.running:
            print("Camera service already running")
            return

        print("Starting camera service...")
        self.running = True

        # Initialize detectors and cameras
        self.initialize_detectors()
        self.initialize_cameras()

        # Start camera capture threads
        entry_capture_thread = threading.Thread(
            target=self.capture_entry_camera, daemon=True, name="EntryCapture"
        )
        exit_capture_thread = threading.Thread(
            target=self.capture_exit_camera, daemon=True, name="ExitCapture"
        )
        lot_capture_thread = threading.Thread(
            target=self.capture_parking_lot_camera, daemon=True, name="LotCapture"
        )

        # Start processing threads
        entry_process_thread = threading.Thread(
            target=self.process_entry_queue, daemon=True, name="EntryProcess"
        )
        exit_process_thread = threading.Thread(
            target=self.process_exit_queue, daemon=True, name="ExitProcess"
        )
        slot_process_thread = threading.Thread(
            target=self.process_slot_queue, daemon=True, name="SlotProcess"
        )

        # Add to threads list
        self.threads = [
            entry_capture_thread,
            exit_capture_thread,
            lot_capture_thread,
            entry_process_thread,
            exit_process_thread,
            slot_process_thread
        ]

        # Start all threads
        for thread in self.threads:
            thread.start()
            print(f"Started thread: {thread.name}")

        print("Camera service started successfully")

    def stop(self):
        """Stop all camera processing threads"""
        print("Stopping camera service...")
        self.running = False

        # Wait for threads to finish
        for thread in self.threads:
            if thread.is_alive():
                thread.join(timeout=2)

        # Release cameras
        if self.entry_camera:
            self.entry_camera.release()
        if self.exit_camera:
            self.exit_camera.release()
        if self.parking_lot_camera:
            self.parking_lot_camera.release()

        print("Camera service stopped")

    def capture_entry_camera(self):
        """Continuously capture frames from entry camera"""
        while self.running:
            try:
                if self.entry_camera and self.entry_camera.isOpened():
                    ret, frame = self.entry_camera.read()
                    if ret:
                        # Add frame to queue if not full
                        if not self.entry_queue.full():
                            self.entry_queue.put(frame)
                    else:
                        print("Error reading from entry camera")
                        time.sleep(1)
                else:
                    time.sleep(1)
            except Exception as e:
                print(f"Error in entry camera capture: {e}")
                time.sleep(1)

    def capture_exit_camera(self):
        """Continuously capture frames from exit camera"""
        while self.running:
            try:
                if self.exit_camera and self.exit_camera.isOpened():
                    ret, frame = self.exit_camera.read()
                    if ret:
                        if not self.exit_queue.full():
                            self.exit_queue.put(frame)
                    else:
                        print("Error reading from exit camera")
                        time.sleep(1)
                else:
                    time.sleep(1)
            except Exception as e:
                print(f"Error in exit camera capture: {e}")
                time.sleep(1)

    def capture_parking_lot_camera(self):
        """Continuously capture frames from parking lot camera"""
        while self.running:
            try:
                if self.parking_lot_camera and self.parking_lot_camera.isOpened():
                    ret, frame = self.parking_lot_camera.read()
                    if ret:
                        if not self.slot_queue.full():
                            self.slot_queue.put(frame)
                    else:
                        print("Error reading from parking lot camera")
                        time.sleep(1)
                else:
                    time.sleep(1)

                # Add delay for slot detection interval
                time.sleep(self.slot_detection_interval)

            except Exception as e:
                print(f"Error in parking lot camera capture: {e}")
                time.sleep(1)

    def process_entry_queue(self):
        """Process frames from entry camera queue"""
        while self.running:
            try:
                frame = self.entry_queue.get(timeout=1)

                # Detect license plate
                timestamp = datetime.utcnow().isoformat()
                save_path = f"{Config.UPLOADS_DIR}/entry_{timestamp.replace(':', '-')}.jpg"

                result = self.license_plate_detector.detect_and_recognize(frame, save_path)

                if result and result.get('license_plate'):
                    plate = result['license_plate']

                    # Check cooldown to avoid duplicate detections
                    if self.should_process_detection('entry', plate):
                        print(f"Vehicle detected at ENTRY: {plate}")

                        # Emit SocketIO event
                        self.socketio.emit('vehicle_entry', {
                            'license_plate': plate,
                            'timestamp': timestamp,
                            'confidence': result.get('confidence', 0),
                            'image_path': result.get('image_path')
                        })

                        self.last_detections[f"entry_{plate}"] = time.time()

            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing entry queue: {e}")

    def process_exit_queue(self):
        """Process frames from exit camera queue"""
        while self.running:
            try:
                frame = self.exit_queue.get(timeout=1)

                # Detect license plate
                timestamp = datetime.utcnow().isoformat()
                save_path = f"{Config.UPLOADS_DIR}/exit_{timestamp.replace(':', '-')}.jpg"

                result = self.license_plate_detector.detect_and_recognize(frame, save_path)

                if result and result.get('license_plate'):
                    plate = result['license_plate']

                    # Check cooldown
                    if self.should_process_detection('exit', plate):
                        print(f"Vehicle detected at EXIT: {plate}")

                        # Emit SocketIO event
                        self.socketio.emit('vehicle_exit', {
                            'license_plate': plate,
                            'timestamp': timestamp,
                            'confidence': result.get('confidence', 0),
                            'image_path': result.get('image_path')
                        })

                        self.last_detections[f"exit_{plate}"] = time.time()

            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing exit queue: {e}")

    def process_slot_queue(self):
        """Process frames from parking lot camera queue"""
        while self.running:
            try:
                frame = self.slot_queue.get(timeout=1)

                # Detect slot occupancy
                slot_results = self.slot_detector.detect_all_slots(frame, use_ml=False)

                if slot_results:
                    # Get occupancy summary
                    summary = self.slot_detector.get_occupancy_summary(slot_results)

                    print(f"Slot detection: {summary['available_slots']}/{summary['total_slots']} available")

                    # Emit SocketIO event with slot status
                    self.socketio.emit('slot_status_update', {
                        'slots': slot_results,
                        'summary': summary,
                        'timestamp': datetime.utcnow().isoformat()
                    })

            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing slot queue: {e}")

    def should_process_detection(self, detection_type, plate):
        """Check if we should process this detection based on cooldown"""
        key = f"{detection_type}_{plate}"
        last_time = self.last_detections.get(key, 0)
        current_time = time.time()

        return (current_time - last_time) > self.detection_cooldown

    def get_status(self):
        """Get current service status"""
        return {
            'running': self.running,
            'threads_active': sum(1 for t in self.threads if t.is_alive()),
            'entry_queue_size': self.entry_queue.qsize(),
            'exit_queue_size': self.exit_queue.qsize(),
            'slot_queue_size': self.slot_queue.qsize(),
            'cameras': {
                'entry': self.entry_camera.isOpened() if self.entry_camera else False,
                'exit': self.exit_camera.isOpened() if self.exit_camera else False,
                'parking_lot': self.parking_lot_camera.isOpened() if self.parking_lot_camera else False
            }
        }
