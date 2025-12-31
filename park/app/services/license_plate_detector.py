import cv2
import numpy as np
from ultralytics import YOLO
import easyocr
import os
from datetime import datetime
from config.config import Config


class LicensePlateDetector:
    """Detect and recognize license plates using YOLOv8 and EasyOCR"""

    def __init__(self):
        """Initialize YOLO model and OCR reader"""
        self.yolo_model = None
        self.ocr_reader = None
        self.confidence_threshold = Config.YOLO_CONFIDENCE
        self.initialize_models()

    def initialize_models(self):
        """Initialize YOLO and OCR models"""
        try:
            # Initialize YOLOv8 for vehicle/license plate detection
            model_path = Config.YOLO_MODEL_PATH
            if os.path.exists(model_path):
                self.yolo_model = YOLO(model_path)
                print(f"YOLO model loaded from {model_path}")
            else:
                # Download default YOLOv8n model
                self.yolo_model = YOLO('yolov8n.pt')
                os.makedirs(Config.MODELS_DIR, exist_ok=True)
                self.yolo_model.save(model_path)
                print(f"YOLO model downloaded and saved to {model_path}")

            # Initialize EasyOCR
            self.ocr_reader = easyocr.Reader(Config.OCR_LANGUAGES, gpu=False)
            print("EasyOCR reader initialized")

        except Exception as e:
            print(f"Error initializing models: {e}")
            raise

    def detect_vehicle(self, frame):
        """
        Detect vehicles in frame using YOLO
        Returns: list of bounding boxes [(x1, y1, x2, y2, confidence, class_id)]
        """
        if self.yolo_model is None:
            return []

        try:
            results = self.yolo_model(frame, conf=self.confidence_threshold, verbose=False)
            vehicles = []

            for result in results:
                boxes = result.boxes
                for box in boxes:
                    # Filter for vehicle classes (car, truck, bus, motorcycle)
                    class_id = int(box.cls[0])
                    if class_id in [2, 3, 5, 7]:  # COCO classes for vehicles
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = float(box.conf[0])
                        vehicles.append((int(x1), int(y1), int(x2), int(y2), confidence, class_id))

            return vehicles

        except Exception as e:
            print(f"Error detecting vehicles: {e}")
            return []

    def extract_license_plate_region(self, frame, vehicle_bbox):
        """
        Extract potential license plate region from vehicle bounding box
        Assumes license plate is in lower portion of vehicle
        """
        x1, y1, x2, y2 = vehicle_bbox[:4]

        # Focus on lower 40% of vehicle where plates typically are
        height = y2 - y1
        plate_y1 = int(y1 + height * 0.6)
        plate_y2 = y2

        # Add some horizontal margin
        width = x2 - x1
        margin = int(width * 0.1)
        plate_x1 = max(0, x1 - margin)
        plate_x2 = min(frame.shape[1], x2 + margin)

        plate_region = frame[plate_y1:plate_y2, plate_x1:plate_x2]
        return plate_region, (plate_x1, plate_y1, plate_x2, plate_y2)

    def preprocess_plate_image(self, plate_img):
        """Preprocess license plate image for better OCR"""
        if plate_img is None or plate_img.size == 0:
            return None

        try:
            # Convert to grayscale
            gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)

            # Apply bilateral filter to reduce noise while keeping edges sharp
            denoised = cv2.bilateralFilter(gray, 11, 17, 17)

            # Apply adaptive thresholding
            thresh = cv2.adaptiveThreshold(
                denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
            )

            # Morphological operations to clean up
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

            return morph

        except Exception as e:
            print(f"Error preprocessing plate image: {e}")
            return plate_img

    def recognize_plate_text(self, plate_img):
        """
        Recognize text from license plate image using OCR
        Returns: plate_text (string or None)
        """
        if plate_img is None or plate_img.size == 0:
            return None

        try:
            # Preprocess image
            processed = self.preprocess_plate_image(plate_img)

            # Run OCR
            results = self.ocr_reader.readtext(processed, detail=0)

            if not results:
                return None

            # Combine all detected text and clean it
            plate_text = ''.join(results).strip()
            plate_text = self.clean_plate_text(plate_text)

            return plate_text if plate_text else None

        except Exception as e:
            print(f"Error recognizing plate text: {e}")
            return None

    def clean_plate_text(self, text):
        """Clean and format license plate text"""
        if not text:
            return None

        # Remove non-alphanumeric characters except spaces and hyphens
        cleaned = ''.join(c for c in text if c.isalnum() or c in [' ', '-'])

        # Remove extra spaces
        cleaned = ' '.join(cleaned.split())

        # Convert to uppercase
        cleaned = cleaned.upper()

        return cleaned

    def detect_and_recognize(self, frame, save_path=None):
        """
        Main method to detect vehicle and recognize license plate
        Returns: {
            'license_plate': str,
            'confidence': float,
            'bbox': tuple,
            'image_path': str
        }
        """
        if frame is None or frame.size == 0:
            return None

        try:
            # Detect vehicles
            vehicles = self.detect_vehicle(frame)

            if not vehicles:
                return None

            # Process the first detected vehicle (highest confidence)
            vehicles = sorted(vehicles, key=lambda x: x[4], reverse=True)
            vehicle_bbox = vehicles[0]

            # Extract license plate region
            plate_region, plate_bbox = self.extract_license_plate_region(frame, vehicle_bbox)

            if plate_region is None or plate_region.size == 0:
                return None

            # Recognize text
            plate_text = self.recognize_plate_text(plate_region)

            if not plate_text or len(plate_text) < 3:
                return None

            # Save image if path provided
            image_path = None
            if save_path:
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                cv2.imwrite(save_path, frame)
                image_path = save_path

            return {
                'license_plate': plate_text,
                'confidence': vehicle_bbox[4],
                'bbox': plate_bbox,
                'image_path': image_path,
                'detected_at': datetime.utcnow().isoformat()
            }

        except Exception as e:
            print(f"Error in detect_and_recognize: {e}")
            return None

    def save_detection_image(self, frame, detection_result, output_path):
        """Save frame with detection annotations"""
        try:
            annotated_frame = frame.copy()

            if detection_result and detection_result.get('bbox'):
                x1, y1, x2, y2 = detection_result['bbox']
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

                plate_text = detection_result.get('license_plate', '')
                cv2.putText(
                    annotated_frame,
                    plate_text,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    (0, 255, 0),
                    2
                )

            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            cv2.imwrite(output_path, annotated_frame)

            return output_path

        except Exception as e:
            print(f"Error saving detection image: {e}")
            return None
