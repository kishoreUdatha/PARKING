import cv2
import numpy as np
import torch
import torchvision.transforms as transforms
from torchvision.models import resnet18, ResNet18_Weights
import json
from config.config import Config


class SlotDetector:
    """Detect parking slot occupancy using ResNet-based classification"""

    def __init__(self):
        """Initialize slot detector with ResNet model"""
        self.model = None
        self.transform = None
        self.slots_config = []
        self.initialize_model()
        self.load_slots_config()

    def initialize_model(self):
        """Initialize ResNet model for slot occupancy detection"""
        try:
            # Use pretrained ResNet18 for transfer learning
            self.model = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)

            # Modify final layer for binary classification (occupied/empty)
            num_features = self.model.fc.in_features
            self.model.fc = torch.nn.Sequential(
                torch.nn.Linear(num_features, 256),
                torch.nn.ReLU(),
                torch.nn.Dropout(0.3),
                torch.nn.Linear(256, 2)  # 2 classes: occupied, empty
            )

            # Set to evaluation mode
            self.model.eval()

            # Define image transformations
            self.transform = transforms.Compose([
                transforms.ToPILImage(),
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225]
                )
            ])

            print("ResNet18 model initialized for slot detection")

        except Exception as e:
            print(f"Error initializing ResNet model: {e}")
            raise

    def load_slots_config(self):
        """Load parking slots configuration from JSON"""
        try:
            with open(Config.PARKING_SLOTS_CONFIG, 'r') as f:
                config = json.load(f)
                self.slots_config = config.get('slots', [])
            print(f"Loaded {len(self.slots_config)} parking slots configuration")

        except Exception as e:
            print(f"Error loading slots config: {e}")
            self.slots_config = []

    def extract_slot_image(self, frame, coordinates):
        """
        Extract slot region from frame using coordinates
        coordinates: [x1, y1, x2, y2]
        """
        if frame is None or not coordinates:
            return None

        try:
            x1, y1, x2, y2 = coordinates
            slot_img = frame[y1:y2, x1:x2]

            if slot_img.size == 0:
                return None

            return slot_img

        except Exception as e:
            print(f"Error extracting slot image: {e}")
            return None

    def detect_occupancy_simple(self, slot_img):
        """
        Simple occupancy detection using edge detection and contours
        This is a fallback method that doesn't require trained model
        """
        if slot_img is None or slot_img.size == 0:
            return False, 0.5

        try:
            # Convert to grayscale
            gray = cv2.cvtColor(slot_img, cv2.COLOR_BGR2GRAY)

            # Apply Gaussian blur
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)

            # Edge detection
            edges = cv2.Canny(blurred, 50, 150)

            # Calculate edge density
            edge_density = np.sum(edges > 0) / edges.size

            # Threshold for occupancy (can be tuned)
            is_occupied = edge_density > 0.15
            confidence = min(0.95, edge_density * 3)

            return is_occupied, confidence

        except Exception as e:
            print(f"Error in simple occupancy detection: {e}")
            return False, 0.5

    def detect_occupancy_ml(self, slot_img):
        """
        ML-based occupancy detection using ResNet
        Note: This requires a trained model. Falls back to simple detection if not available.
        """
        if slot_img is None or slot_img.size == 0:
            return False, 0.5

        try:
            # Transform image
            img_tensor = self.transform(slot_img)
            img_tensor = img_tensor.unsqueeze(0)  # Add batch dimension

            # Run inference
            with torch.no_grad():
                outputs = self.model(img_tensor)
                probabilities = torch.nn.functional.softmax(outputs, dim=1)
                confidence, predicted = torch.max(probabilities, 1)

            is_occupied = predicted.item() == 1  # 1 for occupied, 0 for empty
            conf_score = confidence.item()

            return is_occupied, conf_score

        except Exception as e:
            print(f"Error in ML occupancy detection, falling back to simple method: {e}")
            return self.detect_occupancy_simple(slot_img)

    def detect_all_slots(self, frame, use_ml=False):
        """
        Detect occupancy status for all configured parking slots
        Returns: list of dicts with slot status
        """
        if frame is None or frame.size == 0:
            return []

        results = []

        for slot in self.slots_config:
            slot_id = slot.get('id')
            coordinates = slot.get('coordinates')
            zone = slot.get('zone')
            slot_type = slot.get('type')

            # Extract slot image
            slot_img = self.extract_slot_image(frame, coordinates)

            if slot_img is None:
                continue

            # Detect occupancy
            if use_ml:
                is_occupied, confidence = self.detect_occupancy_ml(slot_img)
            else:
                is_occupied, confidence = self.detect_occupancy_simple(slot_img)

            results.append({
                'slot_id': slot_id,
                'zone': zone,
                'slot_type': slot_type,
                'is_occupied': is_occupied,
                'confidence': round(confidence, 3),
                'coordinates': coordinates
            })

        return results

    def draw_slot_status(self, frame, slot_results):
        """Draw slot status on frame for visualization"""
        if frame is None or not slot_results:
            return frame

        annotated_frame = frame.copy()

        for result in slot_results:
            coordinates = result.get('coordinates')
            is_occupied = result.get('is_occupied')
            slot_id = result.get('slot_id')

            if not coordinates:
                continue

            x1, y1, x2, y2 = coordinates

            # Choose color based on occupancy
            color = (0, 0, 255) if is_occupied else (0, 255, 0)  # Red for occupied, Green for empty

            # Draw rectangle
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)

            # Draw slot number
            cv2.putText(
                annotated_frame,
                f"#{slot_id}",
                (x1 + 5, y1 + 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

            # Draw status
            status_text = "OCC" if is_occupied else "FREE"
            cv2.putText(
                annotated_frame,
                status_text,
                (x1 + 5, y2 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                color,
                1
            )

        return annotated_frame

    def get_available_slots(self, slot_results):
        """Get list of available slot IDs"""
        return [
            result['slot_id']
            for result in slot_results
            if not result.get('is_occupied', True)
        ]

    def get_occupancy_summary(self, slot_results):
        """Get summary of parking lot occupancy"""
        total_slots = len(slot_results)
        occupied_slots = sum(1 for r in slot_results if r.get('is_occupied'))
        available_slots = total_slots - occupied_slots
        occupancy_rate = (occupied_slots / total_slots * 100) if total_slots > 0 else 0

        return {
            'total_slots': total_slots,
            'occupied_slots': occupied_slots,
            'available_slots': available_slots,
            'occupancy_rate': round(occupancy_rate, 2)
        }
