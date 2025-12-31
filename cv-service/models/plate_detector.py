"""
License Plate Detector using YOLOv8
"""

import cv2
import numpy as np
from ultralytics import YOLO
from loguru import logger
import easyocr
from typing import List, Tuple, Optional
import re


class LicensePlateDetector:
    """Detects and reads license plates from images"""

    def __init__(self, model_path: str, device: str = 'cpu', confidence_threshold: float = 0.5):
        """
        Initialize the license plate detector

        Args:
            model_path: Path to YOLOv8 model weights
            device: Device to run model on ('cpu' or 'cuda')
            confidence_threshold: Minimum confidence for detections
        """
        self.device = device
        self.confidence_threshold = confidence_threshold

        try:
            # Load YOLO model
            self.model = YOLO(model_path)
            self.model.to(device)
            logger.info(f"YOLO model loaded successfully on {device}")

            # Initialize EasyOCR reader (supports English, Hindi, Arabic)
            self.ocr_reader = easyocr.Reader(
                ['en'],  # Add 'hi', 'ar' for Hindi and Arabic
                gpu=(device == 'cuda')
            )
            logger.info("OCR reader initialized")

        except Exception as e:
            logger.error(f"Error initializing license plate detector: {e}")
            raise

    def detect_plates(self, image: np.ndarray) -> List[dict]:
        """
        Detect license plates in an image

        Args:
            image: Input image as numpy array

        Returns:
            List of detections with bounding boxes and confidence scores
        """
        try:
            # Run YOLO detection
            results = self.model(image, conf=self.confidence_threshold, verbose=False)

            detections = []

            for result in results:
                boxes = result.boxes

                for box in boxes:
                    # Get box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = float(box.conf[0])

                    detections.append({
                        'bbox': [int(x1), int(y1), int(x2), int(y2)],
                        'confidence': confidence
                    })

            logger.debug(f"Detected {len(detections)} license plates")
            return detections

        except Exception as e:
            logger.error(f"Error detecting plates: {e}")
            return []

    def preprocess_plate_image(self, plate_img: np.ndarray) -> np.ndarray:
        """
        Preprocess plate image for better OCR

        Args:
            plate_img: Cropped plate image

        Returns:
            Preprocessed image
        """
        try:
            # Convert to grayscale
            if len(plate_img.shape) == 3:
                gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)
            else:
                gray = plate_img

            # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)

            # Denoise
            denoised = cv2.fastNlMeansDenoising(enhanced, None, 10, 7, 21)

            # Adaptive thresholding
            thresh = cv2.adaptiveThreshold(
                denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, 2
            )

            # Morphological operations to clean up
            kernel = np.ones((2, 2), np.uint8)
            morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

            return morph

        except Exception as e:
            logger.error(f"Error preprocessing plate image: {e}")
            return plate_img

    def read_plate_text(self, plate_img: np.ndarray) -> Optional[str]:
        """
        Read text from license plate image using OCR

        Args:
            plate_img: Cropped plate image

        Returns:
            Plate number text or None
        """
        try:
            # Preprocess image
            processed = self.preprocess_plate_image(plate_img)

            # Run OCR on both original and processed
            results_original = self.ocr_reader.readtext(plate_img)
            results_processed = self.ocr_reader.readtext(processed)

            # Combine results
            all_results = results_original + results_processed

            if not all_results:
                return None

            # Extract text with highest confidence
            texts = []
            for detection in all_results:
                text = detection[1]
                confidence = detection[2]

                if confidence > 0.3:  # Minimum OCR confidence
                    # Clean text
                    cleaned = self.clean_plate_text(text)
                    if cleaned:
                        texts.append((cleaned, confidence))

            if not texts:
                return None

            # Return text with highest confidence
            texts.sort(key=lambda x: x[1], reverse=True)
            plate_number = texts[0][0]

            logger.debug(f"Read plate number: {plate_number}")
            return plate_number

        except Exception as e:
            logger.error(f"Error reading plate text: {e}")
            return None

    def clean_plate_text(self, text: str) -> str:
        """
        Clean and format license plate text

        Args:
            text: Raw OCR text

        Returns:
            Cleaned plate number
        """
        # Remove spaces and special characters
        cleaned = re.sub(r'[^A-Z0-9]', '', text.upper())

        # Basic validation for Indian license plates
        # Format: AA00AA0000 (2 letters, 2 digits, 1-2 letters, 1-4 digits)
        if len(cleaned) < 6 or len(cleaned) > 10:
            return ""

        # Check if it has at least some letters and some digits
        has_letters = any(c.isalpha() for c in cleaned)
        has_digits = any(c.isdigit() for c in cleaned)

        if not (has_letters and has_digits):
            return ""

        return cleaned

    def process_frame(self, frame: np.ndarray) -> List[dict]:
        """
        Process a single frame to detect and read license plates

        Args:
            frame: Input video frame

        Returns:
            List of detected plates with text
        """
        results = []

        # Detect plates
        detections = self.detect_plates(frame)

        for detection in detections:
            bbox = detection['bbox']
            x1, y1, x2, y2 = bbox

            # Add some padding
            height, width = frame.shape[:2]
            padding = 10
            x1 = max(0, x1 - padding)
            y1 = max(0, y1 - padding)
            x2 = min(width, x2 + padding)
            y2 = min(height, y2 + padding)

            # Crop plate
            plate_img = frame[y1:y2, x1:x2]

            if plate_img.size == 0:
                continue

            # Read text
            plate_text = self.read_plate_text(plate_img)

            if plate_text:
                results.append({
                    'plate_number': plate_text,
                    'bbox': bbox,
                    'confidence': detection['confidence'],
                    'plate_image': plate_img
                })

        return results

    def draw_detections(self, frame: np.ndarray, detections: List[dict]) -> np.ndarray:
        """
        Draw detection results on frame

        Args:
            frame: Input frame
            detections: List of detections

        Returns:
            Frame with drawn boxes and text
        """
        result_frame = frame.copy()

        for detection in detections:
            bbox = detection['bbox']
            plate_number = detection.get('plate_number', 'Unknown')
            confidence = detection['confidence']

            x1, y1, x2, y2 = bbox

            # Draw bounding box
            cv2.rectangle(result_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

            # Draw text background
            text = f"{plate_number} ({confidence:.2f})"
            (text_width, text_height), _ = cv2.getTextSize(
                text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
            )

            cv2.rectangle(
                result_frame,
                (x1, y1 - text_height - 10),
                (x1 + text_width, y1),
                (0, 255, 0),
                -1
            )

            # Draw text
            cv2.putText(
                result_frame,
                text,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 0, 0),
                2
            )

        return result_frame
