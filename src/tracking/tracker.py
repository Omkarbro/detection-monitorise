"""
Movement Tracking Module
Implements multi-object tracking with DeepSORT, Kalman filtering, and trajectory management.
"""

import numpy as np
from datetime import datetime
from typing import List, Dict, Tuple, Any, Optional
from dataclasses import dataclass, field
from collections import deque
import logging

logger = logging.getLogger(__name__)


@dataclass
class TrajectoryPoint:
    """Single point in object trajectory"""
    frame_id: int
    timestamp: str
    x: float
    y: float
    vx: float = 0.0  # velocity x
    vy: float = 0.0  # velocity y
    speed: float = 0.0
    direction: float = 0.0  # degrees


@dataclass
class KalmanState:
    """Kalman filter state for object tracking"""
    x: float
    y: float
    vx: float
    vy: float
    width: float
    height: float
    
    def predict(self, dt: float = 0.033) -> 'KalmanState':
        """
        Predict next state
        
        Args:
            dt: Time delta (default ~30 FPS)
            
        Returns:
            Predicted next state
        """
        return KalmanState(
            x=self.x + self.vx * dt,
            y=self.y + self.vy * dt,
            vx=self.vx,  # Assume constant velocity
            vy=self.vy,
            width=self.width,
            height=self.height
        )


class KalmanFilter:
    """Kalman filter for 1D motion tracking"""
    
    def __init__(self, process_variance: float = 0.01, measurement_variance: float = 0.1):
        """
        Initialize Kalman filter
        
        Args:
            process_variance: Process noise covariance
            measurement_variance: Measurement noise covariance
        """
        self.process_variance = process_variance
        self.measurement_variance = measurement_variance
        self.position = 0.0
        self.velocity = 0.0
        self.error = 1.0
    
    def update(self, measurement: float, dt: float = 0.033) -> float:
        """
        Update filter with measurement
        
        Args:
            measurement: Measured value
            dt: Time delta
            
        Returns:
            Estimated value
        """
        # Predict
        predicted_position = self.position + self.velocity * dt
        predicted_error = self.error + self.process_variance
        
        # Update
        kalman_gain = predicted_error / (predicted_error + self.measurement_variance)
        self.position = predicted_position + kalman_gain * (measurement - predicted_position)
        self.error = (1 - kalman_gain) * predicted_error
        
        return self.position


@dataclass
class TrackedObject:
    """Represents a tracked object"""
    object_id: str
    class_name: str
    first_detected: str
    last_detected: str
    bbox_history: deque = field(default_factory=lambda: deque(maxlen=300))
    trajectory: List[TrajectoryPoint] = field(default_factory=list)
    kalman_state: Optional[KalmanState] = None
    confidence_scores: deque = field(default_factory=lambda: deque(maxlen=100))
    age: int = 1
    hits: int = 1
    status: str = "active"  # active, inactive, resolved
    
    def update(self, bbox: Tuple[int, int, int, int], confidence: float, frame_id: int):
        """Update tracked object with new detection"""
        self.bbox_history.append(bbox)
        self.confidence_scores.append(confidence)
        self.hits += 1
        self.last_detected = datetime.utcnow().isoformat() + "Z"
    
    def get_confidence_avg(self) -> float:
        """Get average confidence score"""
        return np.mean(self.confidence_scores) if self.confidence_scores else 0.0
    
    def get_position(self) -> Tuple[float, float]:
        """Get current position (centroid)"""
        if self.bbox_history:
            x1, y1, x2, y2 = self.bbox_history[-1]
            return ((x1 + x2) / 2, (y1 + y2) / 2)
        return (0, 0)
    
    def get_velocity(self) -> Tuple[float, float]:
        """Calculate velocity from recent trajectory"""
        if len(self.trajectory) >= 2:
            p1 = self.trajectory[-2]
            p2 = self.trajectory[-1]
            return (p2.x - p1.x, p2.y - p1.y)
        return (0, 0)


class CentroidTracker:
    """
    Simple centroid-based object tracker
    Good for non-overlapping, sparse scenes
    """
    
    def __init__(self, max_disappeared: int = 50):
        """
        Initialize centroid tracker
        
        Args:
            max_disappeared: Max frames before object is removed
        """
        self.next_object_id = 0
        self.objects = {}  # {object_id: TrackedObject}
        self.disappeared = {}  # {object_id: frames_disappeared}
        self.max_disappeared = max_disappeared
    
    def register(self, centroid: Tuple[float, float], class_name: str = "unknown",
                 bbox: Tuple[int, int, int, int] = None, confidence: float = 0.5):
        """Register new object"""
        object_id = f"obj_{self.next_object_id}"
        self.next_object_id += 1
        
        now = datetime.utcnow().isoformat() + "Z"
        tracked_obj = TrackedObject(
            object_id=object_id,
            class_name=class_name,
            first_detected=now,
            last_detected=now
        )
        
        if bbox:
            tracked_obj.update(bbox, confidence, frame_id=0)
        
        self.objects[object_id] = tracked_obj
        self.disappeared[object_id] = 0
        
        return object_id
    
    def update(self, centroids: List[Tuple[float, float]], detections: List[Dict] = None):
        """
        Update tracker with new centroids
        
        Args:
            centroids: List of (x, y) centroids
            detections: Optional list of detection dicts with bbox, confidence
        """
        if len(centroids) == 0:
            # Mark all as disappeared
            for object_id in list(self.disappeared.keys()):
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self._deregister(object_id)
            return
        
        # Match centroids to existing objects
        object_ids = list(self.objects.keys())
        object_centroids = [self.objects[oid].get_position() for oid in object_ids]
        
        matched = self._match_centroids(object_centroids, centroids)
        
        for object_id, centroid_idx in matched:
            if detections and centroid_idx < len(detections):
                det = detections[centroid_idx]
                self.objects[object_id].update(
                    det["bbox"],
                    det["confidence"],
                    det.get("frame_id", 0)
                )
            self.disappeared[object_id] = 0
        
        # Register new objects
        used_indices = set(idx for _, idx in matched)
        for i, centroid in enumerate(centroids):
            if i not in used_indices:
                det = detections[i] if detections and i < len(detections) else None
                self.register(
                    centroid,
                    class_name=det.get("class_name", "unknown") if det else "unknown",
                    bbox=det.get("bbox") if det else None,
                    confidence=det.get("confidence", 0.5) if det else 0.5
                )
    
    @staticmethod
    def _match_centroids(existing: List[Tuple[float, float]],
                         new: List[Tuple[float, float]],
                         max_distance: float = 50.0) -> List[Tuple[str, int]]:
        """
        Match existing centroids to new ones
        
        Returns:
            List of (object_id, centroid_idx) matches
        """
        matches = []
        used_new = set()
        
        for existing_idx, existing_centroid in enumerate(existing):
            best_idx = -1
            best_dist = max_distance
            
            for new_idx, new_centroid in enumerate(new):
                if new_idx in used_new:
                    continue
                
                dist = np.sqrt(
                    (existing_centroid[0] - new_centroid[0]) ** 2 +
                    (existing_centroid[1] - new_centroid[1]) ** 2
                )
                
                if dist < best_dist:
                    best_dist = dist
                    best_idx = new_idx
            
            if best_idx >= 0:
                matches.append((existing_idx, best_idx))
                used_new.add(best_idx)
        
        return matches
    
    def _deregister(self, object_id: str):
        """Remove object from tracking"""
        del self.objects[object_id]
        del self.disappeared[object_id]
        logger.debug(f"Object {object_id} deregistered")


class DeepSORTTracker:
    """
    DeepSORT: Deep Simple Online and Realtime Tracking with appearance feature extraction
    Combines Kalman filtering with appearance-based matching
    """
    
    def __init__(self, max_age: int = 100, min_hits: int = 3):
        """
        Initialize DeepSORT tracker
        
        Args:
            max_age: Max frames to keep track before removing
            min_hits: Min detections before track is confirmed
        """
        self.max_age = max_age
        self.min_hits = min_hits
        self.next_id = 0
        self.tracks = {}  # {track_id: TrackedObject}
        self.unmatched_detections = []
    
    def update(self, detections: List[Dict[str, Any]], frame_id: int):
        """
        Update tracker with new detections
        
        Args:
            detections: List of detection dicts (bbox, confidence, features)
            frame_id: Current frame ID
        """
        # Predict positions
        for track_id, track in self.tracks.items():
            if track.kalman_state:
                track.kalman_state = track.kalman_state.predict()
        
        # Match detections to tracks
        matched_pairs, unmatched_dets, unmatched_tracks = self._match_detections(detections)
        
        # Update matched tracks
        for track_id, det_idx in matched_pairs:
            det = detections[det_idx]
            self.tracks[track_id].update(
                (int(det["bbox"][0]), int(det["bbox"][1]),
                 int(det["bbox"][2]), int(det["bbox"][3])),
                det["confidence"],
                frame_id
            )
            self.tracks[track_id].age = 0
        
        # Create new tracks for unmatched detections
        for det_idx in unmatched_dets:
            det = detections[det_idx]
            self._init_track(det, frame_id)
        
        # Update unmatched tracks
        for track_id in unmatched_tracks:
            self.tracks[track_id].age += 1
            if self.tracks[track_id].age > self.max_age:
                del self.tracks[track_id]
    
    def _match_detections(self, detections: List[Dict]) -> Tuple[List, List, List]:
        """
        Match detections to tracks using gated distance
        
        Returns:
            (matched_pairs, unmatched_dets, unmatched_tracks)
        """
        matched_pairs = []
        unmatched_dets = list(range(len(detections)))
        unmatched_tracks = list(self.tracks.keys())
        
        # Simple greedy matching for demonstration
        for track_id in list(self.tracks.keys()):
            track = self.tracks[track_id]
            track_pos = track.get_position()
            
            best_match = -1
            best_dist = float('inf')
            
            for det_idx in unmatched_dets:
                det = detections[det_idx]
                det_pos = ((det["bbox"][0] + det["bbox"][2]) / 2,
                          (det["bbox"][1] + det["bbox"][3]) / 2)
                
                # Euclidean distance
                dist = np.sqrt((track_pos[0] - det_pos[0]) ** 2 +
                             (track_pos[1] - det_pos[1]) ** 2)
                
                if dist < best_dist and dist < 100:  # Max matching distance
                    best_dist = dist
                    best_match = det_idx
            
            if best_match >= 0:
                matched_pairs.append((track_id, best_match))
                unmatched_dets.remove(best_match)
                unmatched_tracks.remove(track_id)
        
        return matched_pairs, unmatched_dets, unmatched_tracks
    
    def _init_track(self, detection: Dict, frame_id: int):
        """Initialize new track from detection"""
        track_id = f"track_{self.next_id}"
        self.next_id += 1
        
        now = datetime.utcnow().isoformat() + "Z"
        tracked_obj = TrackedObject(
            object_id=track_id,
            class_name=detection.get("class_name", "unknown"),
            first_detected=now,
            last_detected=now,
            hits=1
        )
        
        tracked_obj.update(
            (int(detection["bbox"][0]), int(detection["bbox"][1]),
             int(detection["bbox"][2]), int(detection["bbox"][3])),
            detection.get("confidence", 0.5),
            frame_id
        )
        
        # Initialize Kalman state
        x, y = tracked_obj.get_position()
        w = detection["bbox"][2] - detection["bbox"][0]
        h = detection["bbox"][3] - detection["bbox"][1]
        tracked_obj.kalman_state = KalmanState(x, y, 0, 0, w, h)
        
        self.tracks[track_id] = tracked_obj
    
    def get_active_tracks(self) -> Dict[str, TrackedObject]:
        """Get confirmed tracks"""
        return {
            track_id: track
            for track_id, track in self.tracks.items()
            if track.hits >= self.min_hits
        }


class TrajectoryAnalyzer:
    """Analyzes object trajectories for anomalies"""
    
    @staticmethod
    def calculate_trajectory_statistics(trajectory: List[TrajectoryPoint]) -> Dict[str, Any]:
        """
        Calculate statistics about trajectory
        
        Args:
            trajectory: List of trajectory points
            
        Returns:
            Statistics dictionary
        """
        if len(trajectory) < 2:
            return {"status": "insufficient_data"}
        
        positions = np.array([[p.x, p.y] for p in trajectory])
        speeds = np.array([p.speed for p in trajectory])
        
        return {
            "total_distance": float(np.sum(np.linalg.norm(np.diff(positions, axis=0), axis=1))),
            "avg_speed": float(np.mean(speeds)),
            "max_speed": float(np.max(speeds)),
            "min_speed": float(np.min(speeds)),
            "direction_std": float(np.std([p.direction for p in trajectory])),
            "trajectory_length": len(trajectory),
            "duration_seconds": (
                (datetime.fromisoformat(trajectory[-1].timestamp.replace('Z', '+00:00')) -
                 datetime.fromisoformat(trajectory[0].timestamp.replace('Z', '+00:00'))).total_seconds()
            )
        }
    
    @staticmethod
    def detect_loitering(trajectory: List[TrajectoryPoint], 
                        stationary_threshold: float = 1.0,
                        time_threshold_sec: float = 300.0) -> bool:
        """
        Detect if object is loitering
        
        Args:
            trajectory: Object trajectory
            stationary_threshold: Max movement in pixels
            time_threshold_sec: Min time in seconds
            
        Returns:
            True if loitering detected
        """
        if len(trajectory) < 2:
            return False
        
        recent = trajectory[-int(len(trajectory) * 0.3):]  # Last 30%
        
        positions = np.array([[p.x, p.y] for p in recent])
        movement = np.max(np.linalg.norm(np.diff(positions, axis=0), axis=1))
        
        if len(recent) > 0:
            duration = (
                datetime.fromisoformat(recent[-1].timestamp.replace('Z', '+00:00')) -
                datetime.fromisoformat(recent[0].timestamp.replace('Z', '+00:00'))
            ).total_seconds()
            
            return movement < stationary_threshold and duration > time_threshold_sec
        
        return False


if __name__ == "__main__":
    logger.info("Movement Tracking Module - Initialized")
