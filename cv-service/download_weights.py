"""
Download pre-trained model weights
"""

import os
import urllib.request
from loguru import logger


def download_file(url, destination):
    """Download file from URL"""
    try:
        logger.info(f"Downloading {url}...")
        urllib.request.urlretrieve(url, destination)
        logger.info(f"Downloaded to {destination}")
        return True
    except Exception as e:
        logger.error(f"Error downloading {url}: {e}")
        return False


def main():
    """Download all required model weights"""

    # Create weights directory
    weights_dir = "./weights"
    os.makedirs(weights_dir, exist_ok=True)

    logger.info("Starting model weights download...")

    # Download YOLOv8n base model (will be used for plate detection)
    yolo_path = os.path.join(weights_dir, "yolov8n.pt")
    if not os.path.exists(yolo_path):
        yolo_url = "https://github.com/ultralytics/assets/releases/download/v8.1.0/yolov8n.pt"
        download_file(yolo_url, yolo_path)
    else:
        logger.info(f"{yolo_path} already exists")

    # Note: For production, you should fine-tune YOLOv8 on license plate dataset
    # and save it as yolov8n-plates.pt

    # Create placeholder for fine-tuned models
    plates_model_path = os.path.join(weights_dir, "yolov8n-plates.pt")
    if not os.path.exists(plates_model_path):
        logger.warning(f"Fine-tuned plate detection model not found: {plates_model_path}")
        logger.info("Using base YOLOv8n model. For better results, fine-tune on license plate dataset.")
        # Copy base model as placeholder
        import shutil
        shutil.copy(yolo_path, plates_model_path)

    slots_model_path = os.path.join(weights_dir, "resnet50-slots.pth")
    if not os.path.exists(slots_model_path):
        logger.warning(f"Slot classifier model not found: {slots_model_path}")
        logger.info("ResNet50 will be initialized with pretrained ImageNet weights.")
        logger.info("For better results, train on parking slot dataset using train_slot_classifier.py")

    # Create .gitkeep file
    gitkeep_path = os.path.join(weights_dir, ".gitkeep")
    with open(gitkeep_path, 'w') as f:
        f.write("")

    logger.info("Model weights setup complete!")
    logger.info(f"Weights directory: {weights_dir}")

    print("\nNext steps:")
    print("1. Fine-tune YOLOv8 on license plate dataset:")
    print("   - Use a dataset like OpenALPR or create custom annotations")
    print("   - Run: yolo train data=plates_data.yaml model=yolov8n.pt epochs=100")
    print("   - Save trained model as weights/yolov8n-plates.pt")
    print()
    print("2. Train ResNet50 slot classifier:")
    print("   - Use parking slot datasets like PKLot or CNRPark-EXT")
    print("   - Run: python train_slot_classifier.py")
    print("   - Model will be saved to weights/resnet50-slots.pth")


if __name__ == "__main__":
    main()
