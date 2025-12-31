"""
Parking Slot Occupancy Classifier using ResNet50
"""

import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image
import numpy as np
import cv2
from loguru import logger
from typing import List, Tuple


class SlotOccupancyClassifier:
    """Binary classifier for parking slot occupancy (Empty/Occupied)"""

    def __init__(self, model_path: str, device: str = 'cpu'):
        """
        Initialize the slot occupancy classifier

        Args:
            model_path: Path to trained model weights
            device: Device to run model on ('cpu' or 'cuda')
        """
        self.device = torch.device(device)
        self.model = self._build_model()

        # Load weights if available
        try:
            if model_path and os.path.exists(model_path):
                checkpoint = torch.load(model_path, map_location=self.device)
                self.model.load_state_dict(checkpoint['model_state_dict'])
                logger.info(f"Loaded model weights from {model_path}")
            else:
                logger.warning(f"Model weights not found at {model_path}, using untrained model")
        except Exception as e:
            logger.warning(f"Could not load model weights: {e}")

        self.model.to(self.device)
        self.model.eval()

        # Image preprocessing pipeline
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])

        logger.info(f"Slot classifier initialized on {device}")

    def _build_model(self) -> nn.Module:
        """
        Build ResNet50 model for binary classification

        Returns:
            PyTorch model
        """
        # Load pretrained ResNet50
        model = models.resnet50(pretrained=True)

        # Modify final layer for binary classification
        num_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(num_features, 512),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(512, 2)  # 2 classes: Empty, Occupied
        )

        return model

    def preprocess_image(self, image: np.ndarray) -> torch.Tensor:
        """
        Preprocess image for model input

        Args:
            image: Input image as numpy array (BGR)

        Returns:
            Preprocessed tensor
        """
        try:
            # Convert BGR to RGB
            if len(image.shape) == 3 and image.shape[2] == 3:
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                image_rgb = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)

            # Convert to PIL Image
            pil_image = Image.fromarray(image_rgb)

            # Apply transforms
            tensor = self.transform(pil_image)

            return tensor

        except Exception as e:
            logger.error(f"Error preprocessing image: {e}")
            raise

    def predict(self, image: np.ndarray) -> Tuple[str, float]:
        """
        Predict if parking slot is occupied or empty

        Args:
            image: Slot ROI image

        Returns:
            Tuple of (prediction, confidence)
            prediction: 'occupied' or 'empty'
            confidence: float between 0 and 1
        """
        try:
            # Preprocess
            input_tensor = self.preprocess_image(image)
            input_batch = input_tensor.unsqueeze(0).to(self.device)

            # Predict
            with torch.no_grad():
                outputs = self.model(input_batch)
                probabilities = torch.nn.functional.softmax(outputs, dim=1)
                confidence, predicted = torch.max(probabilities, 1)

            # Map to class names
            class_names = ['empty', 'occupied']
            prediction = class_names[predicted.item()]
            confidence_score = confidence.item()

            return prediction, confidence_score

        except Exception as e:
            logger.error(f"Error during prediction: {e}")
            return 'empty', 0.0

    def predict_batch(self, images: List[np.ndarray]) -> List[Tuple[str, float]]:
        """
        Predict for a batch of slot images

        Args:
            images: List of slot ROI images

        Returns:
            List of (prediction, confidence) tuples
        """
        try:
            if not images:
                return []

            # Preprocess all images
            tensors = [self.preprocess_image(img) for img in images]
            batch_tensor = torch.stack(tensors).to(self.device)

            # Batch prediction
            with torch.no_grad():
                outputs = self.model(batch_tensor)
                probabilities = torch.nn.functional.softmax(outputs, dim=1)
                confidences, predictions = torch.max(probabilities, 1)

            # Map results
            class_names = ['empty', 'occupied']
            results = [
                (class_names[pred.item()], conf.item())
                for pred, conf in zip(predictions, confidences)
            ]

            return results

        except Exception as e:
            logger.error(f"Error during batch prediction: {e}")
            return [('empty', 0.0) for _ in images]

    def enhance_image(self, image: np.ndarray) -> np.ndarray:
        """
        Enhance image quality for better classification

        Args:
            image: Input image

        Returns:
            Enhanced image
        """
        try:
            # Convert to LAB color space
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)

            # Apply CLAHE to L channel
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            l = clahe.apply(l)

            # Merge channels
            enhanced_lab = cv2.merge([l, a, b])

            # Convert back to BGR
            enhanced = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

            return enhanced

        except Exception as e:
            logger.error(f"Error enhancing image: {e}")
            return image


import os
