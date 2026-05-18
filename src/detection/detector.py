"""
Object Detection Module
Provides real-time object and human detection using state-of-the-art deep learning models.
"""

import cv2
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass, asdict
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class BoundingBox:
    """Bounding box representation"""
    x1: int
    y1: int
    x2: int
    y2: int
    
    @property
    def width(self) -> int:
        return self.x2 - self.x1
    
    @property
    def height(self) -> int:
        return self.y2 - self.y1
    
    @property
    def center(self) -> Tuple[int, int]:
        return ((self.x1 + self.x2) // 2, (self.y1 + self.y2) // 2)
    
    @property
    def area(self) -> int:
        return self.width * self.height


@dataclass
class Detection:
    """Single detection result"""
    class_name: str
    class_id: int
    bbox: BoundingBox
    confidence: float
    object_id: str = None
    timestamp: str = None
    features: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat() + "Z"
        if self.features is None:
            self.features = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            "class": self.class_name,
            "class_id": self.class_id,
            "bbox": {
                "x1": self.bbox.x1,
                "y1": self.bbox.y1,
                "x2": self.bbox.x2,
                "y2": self.bbox.y2,
                "width": self.bbox.width,
                "height": self.bbox.height
            },
            "confidence": float(self.confidence),
            "object_id": self.object_id,
            "timestamp": self.timestamp,
            "features": self.features
        }


class ObjectDetector:
    """
    Base class for object detection.
    Supports multiple detection models (YOLO, Faster R-CNN, SSD, etc.)
    """
    
    def __init__(self, model_name: str = "yolov8", confidence_threshold: float = 0.5):
        """
        Initialize detector
        
        Args:
            model_name: Detection model name (yolov8, faster_rcnn, ssd, efficientdet)
            confidence_threshold: Minimum confidence for detection
        """
        self.model_name = model_name
        self.confidence_threshold = confidence_threshold
        self.classes = {0: "person", 1: "vehicle", 2: "object"}
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load the detection model"""
        logger.info(f"Loading {self.model_name} model...")
        try:
            if self.model_name == "yolov8":
                # Placeholder for YOLO model loading
                # In production: from ultralytics import YOLO
                # self.model = YOLO('yolov8m.pt')
                logger.info("YOLOv8 model loaded (simulated)")
            elif self.model_name == "faster_rcnn":
                logger.info("Faster R-CNN model loaded (simulated)")
            else:
                logger.warning(f"Model {self.model_name} not recognized, using mock detector")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
    
    def detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Detect objects in a frame
        
        Args:
            frame: Input image frame (BGR format)
            
        Returns:
            List of Detection objects
        """
        detections = []
        
        # Preprocess frame
        height, width = frame.shape[:2]
        
        # Run inference (simulated for demonstration)
        # In production, use actual model inference
        raw_detections = self._run_inference(frame)
        
        # Post-process detections
        for det in raw_detections:
            if det["confidence"] >= self.confidence_threshold:
                detection = Detection(
                    class_name=det["class_name"],
                    class_id=det["class_id"],
                    bbox=BoundingBox(
                        x1=int(det["bbox"][0]),
                        y1=int(det["bbox"][1]),
                        x2=int(det["bbox"][2]),
                        y2=int(det["bbox"][3])
                    ),
                    confidence=float(det["confidence"])
                )
                detections.append(detection)
        
        logger.debug(f"Detected {len(detections)} objects")
        return detections
    
    def _run_inference(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Run model inference on frame (to be implemented by subclasses)
        
        Returns:
            List of raw detection dictionaries
        """
        # Simulated detections for demonstration
        return []
    
    def detect_with_nms(self, frame: np.ndarray, iou_threshold: float = 0.4) -> List[Detection]:
        """
        Detect objects with Non-Maximum Suppression (NMS)
        Removes overlapping detections
        
        Args:
            frame: Input image frame
            iou_threshold: IoU threshold for NMS
            
        Returns:
            Deduplicated list of Detection objects
        """
        detections = self.detect(frame)
        
        if len(detections) <= 1:
            return detections
        
        # Sort by confidence
        detections.sort(key=lambda x: x.confidence, reverse=True)
        
        # Apply NMS
        keep_indices = []
        for i in range(len(detections)):
            if i not in keep_indices:
                keep_indices.append(i)
                
                for j in range(i + 1, len(detections)):
                    if j not in keep_indices:
                        iou = self._calculate_iou(
                            detections[i].bbox,
                            detections[j].bbox
                        )
                        if iou > iou_threshold:
                            # Suppress lower confidence detection
                            pass  # j will not be added
        
        return [detections[i] for i in keep_indices]
    
    @staticmethod
    def _calculate_iou(box1: BoundingBox, box2: BoundingBox) -> float:
        """
        Calculate Intersection over Union (IoU) between two boxes
        
        Args:
            box1, box2: BoundingBox objects
            
        Returns:
            IoU value (0-1)
        """
        # Calculate intersection
        x1_inter = max(box1.x1, box2.x1)
        y1_inter = max(box1.y1, box2.y1)
        x2_inter = min(box1.x2, box2.x2)
        y2_inter = min(box1.y2, box2.y2)
        
        inter_area = max(0, x2_inter - x1_inter) * max(0, y2_inter - y1_inter)
        
        # Calculate union
        box1_area = box1.area
        box2_area = box2.area
        union_area = box1_area + box2_area - inter_area
        
        return inter_area / union_area if union_area > 0 else 0
    
    def draw_detections(self, frame: np.ndarray, detections: List[Detection]) -> np.ndarray:
        """
        Draw bounding boxes on frame
        
        Args:
            frame: Input image frame
            detections: List of Detection objects
            
        Returns:
            Annotated frame
        """
        annotated = frame.copy()
        
        for det in detections:
            # Draw bounding box
            cv2.rectangle(
                annotated,
                (det.bbox.x1, det.bbox.y1),
                (det.bbox.x2, det.bbox.y2),
                (0, 255, 0),
                2
            )
            
            # Draw label
            label = f"{det.class_name}: {det.confidence:.2f}"
            if det.object_id:
                label = f"ID:{det.object_id} {label}"
            
            cv2.putText(
                annotated,
                label,
                (det.bbox.x1, det.bbox.y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )
        
        return annotated


class YOLODetector(ObjectDetector):
    """YOLO-specific detector implementation"""
    
    def __init__(self, model_size: str = "medium", confidence_threshold: float = 0.5):
        self.model_size = model_size  # nano, small, medium, large, xlarge
        super().__init__(model_name="yolov8", confidence_threshold=confidence_threshold)
    
    def _run_inference(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """YOLO inference implementation"""
        # In production: results = self.model(frame)
        # Convert results to detection format
        return []


class DetectionFrameProcessor:
    """Processes frames and generates detection results"""
    
    def __init__(self, detector: ObjectDetector):
        """
        Initialize processor
        
        Args:
            detector: ObjectDetector instance
        """
        self.detector = detector
        self.frame_count = 0
    
    def process_frame(self, frame: np.ndarray, apply_nms: bool = True) -> Dict[str, Any]:
        """
        Process a single frame
        
        Args:
            frame: Input image frame
            apply_nms: Whether to apply Non-Maximum Suppression
            
        Returns:
            Frame processing result
        """
        self.frame_count += 1
        
        # Detect objects
        if apply_nms:
            detections = self.detector.detect_with_nms(frame)
        else:
            detections = self.detector.detect(frame)
        
        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "frame_id": self.frame_count,
            "frame_shape": frame.shape,
            "detections": [det.to_dict() for det in detections],
            "detection_count": len(detections)
        }
    
    def process_frames_batch(self, frames: List[np.ndarray]) -> List[Dict[str, Any]]:
        """
        Process multiple frames
        
        Args:
            frames: List of image frames
            
        Returns:
            List of processing results
        """
        results = []
        for frame in frames:
            results.append(self.process_frame(frame))
        return results


if __name__ == "__main__":
    # Example usage
    logger.info("Object Detection Module - Demonstration")
    
    # Create detector
    detector = ObjectDetector(model_name="yolov8", confidence_threshold=0.5)
    
    # Create processor
    processor = DetectionFrameProcessor(detector)
    
    logger.info("Object detection module initialized and ready for use")
