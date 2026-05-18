"""
Behavioral Analysis Module
Detects anomalies in behavior patterns using statistical analysis and machine learning.
"""

import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class AnomalyType(Enum):
    """Types of behavioral anomalies"""
    LOITERING = "loitering"
    ERRATIC_MOVEMENT = "erratic_movement"
    HIGH_SPEED = "high_speed"
    CROWD_FORMATION = "crowd_formation"
    ZONE_BREACH = "zone_breach"
    OFF_HOURS_ACTIVITY = "off_hours_activity"
    UNUSUAL_PATTERN = "unusual_pattern"
    NONE = "none"


@dataclass
class BehavioralBaseline:
    """Baseline behavior pattern for a zone"""
    zone_id: str
    hour_of_day: int
    day_of_week: int
    avg_person_count: float = 0.0
    max_person_count: int = 0
    typical_activities: List[str] = field(default_factory=list)
    last_updated: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    
    def is_peak_hour(self, threshold: float = 0.7) -> bool:
        """Check if this is a peak activity hour"""
        return self.avg_person_count > threshold * self.max_person_count


@dataclass
class AnomalyScore:
    """Score indicating anomaly severity"""
    anomaly_type: AnomalyType
    score: float  # 0-1, higher is more anomalous
    confidence: float  # 0-1, confidence in score
    description: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    
    @property
    def is_anomalous(self, threshold: float = 0.5) -> bool:
        """Check if score indicates anomaly"""
        return self.score > threshold and self.confidence > 0.6


class BehavioralAnalyzer:
    """Analyzes object behavior for anomalies"""
    
    def __init__(self):
        """Initialize behavioral analyzer"""
        self.baselines: Dict[str, BehavioralBaseline] = {}
        self.activity_history: Dict[str, List[Dict]] = {}  # zone_id -> list of activity records
        self.anomaly_thresholds = {
            "loitering_time_sec": 300,
            "loitering_movement_threshold": 1.0,
            "high_speed_threshold": 3.0,  # m/s
            "erratic_acceleration": 5.0,  # m/s²
            "crowd_size_threshold": 5,
            "crowd_distance_threshold": 1.5,  # meters
            "stationary_velocity": 0.1  # m/s
        }
    
    def set_baseline(self, zone_id: str, hour: int, day: int, 
                     avg_count: float, max_count: int, activities: List[str]):
        """Set behavioral baseline for a zone at specific time"""
        baseline = BehavioralBaseline(
            zone_id=zone_id,
            hour_of_day=hour,
            day_of_week=day,
            avg_person_count=avg_count,
            max_person_count=max_count,
            typical_activities=activities
        )
        
        key = f"{zone_id}_{hour}_{day}"
        self.baselines[key] = baseline
        logger.info(f"Baseline set for {key}: avg={avg_count}, max={max_count}")
    
    def get_baseline(self, zone_id: str, hour: int, day: int) -> Optional[BehavioralBaseline]:
        """Get baseline for zone at specific time"""
        key = f"{zone_id}_{hour}_{day}"
        return self.baselines.get(key)
    
    def analyze_person_behavior(self, tracked_object: Dict[str, Any]) -> AnomalyScore:
        """
        Analyze single person's behavior
        
        Args:
            tracked_object: Dictionary with object tracking data
            
        Returns:
            AnomalyScore indicating behavior anomaly
        """
        # Extract features
        velocity = tracked_object.get("velocity", (0, 0))
        acceleration = tracked_object.get("acceleration", (0, 0))
        time_stationary = tracked_object.get("time_stationary_sec", 0)
        trajectory_points = tracked_object.get("trajectory_points", [])
        
        # Calculate metrics
        speed = np.sqrt(velocity[0] ** 2 + velocity[1] ** 2)
        accel_magnitude = np.sqrt(acceleration[0] ** 2 + acceleration[1] ** 2)
        
        # Check for loitering
        if self._is_loitering(speed, time_stationary, trajectory_points):
            return AnomalyScore(
                anomaly_type=AnomalyType.LOITERING,
                score=min(time_stationary / self.anomaly_thresholds["loitering_time_sec"], 1.0),
                confidence=0.85,
                description=f"Person stationary for {time_stationary:.0f} seconds"
            )
        
        # Check for high speed
        if speed > self.anomaly_thresholds["high_speed_threshold"]:
            return AnomalyScore(
                anomaly_type=AnomalyType.HIGH_SPEED,
                score=min(speed / (self.anomaly_thresholds["high_speed_threshold"] * 2), 1.0),
                confidence=0.9,
                description=f"High speed movement: {speed:.2f} m/s"
            )
        
        # Check for erratic movement
        if accel_magnitude > self.anomaly_thresholds["erratic_acceleration"]:
            return AnomalyScore(
                anomaly_type=AnomalyType.ERRATIC_MOVEMENT,
                score=min(accel_magnitude / (self.anomaly_thresholds["erratic_acceleration"] * 2), 1.0),
                confidence=0.75,
                description=f"Erratic movement with acceleration: {accel_magnitude:.2f} m/s²"
            )
        
        # No anomaly detected
        return AnomalyScore(
            anomaly_type=AnomalyType.NONE,
            score=0.0,
            confidence=1.0,
            description="Normal behavior"
        )
    
    def _is_loitering(self, speed: float, time_stationary: float, 
                     trajectory_points: List = None) -> bool:
        """Check if speed and time suggest loitering"""
        speed_check = speed < self.anomaly_thresholds["stationary_velocity"]
        time_check = time_stationary > self.anomaly_thresholds["loitering_time_sec"]
        
        if trajectory_points:
            positions = np.array(trajectory_points)
            if len(positions) > 1:
                movement = np.max(np.linalg.norm(np.diff(positions, axis=0)))
                movement_check = movement < self.anomaly_thresholds["loitering_movement_threshold"]
                return speed_check and time_check and movement_check
        
        return speed_check and time_check
    
    def analyze_zone_activity(self, zone_id: str, current_person_count: int,
                             hour: int, day: int, zone_type: str = "normal") -> AnomalyScore:
        """
        Analyze zone-level activity
        
        Args:
            zone_id: Zone identifier
            current_person_count: Current number of people in zone
            hour: Current hour (0-23)
            day: Current day of week (0-6)
            zone_type: Type of zone (normal, restricted, critical)
            
        Returns:
            AnomalyScore for zone activity
        """
        baseline = self.get_baseline(zone_id, hour, day)
        
        # Off-hours activity detection
        if hour < 6 or hour > 22:  # Night hours
            if current_person_count > 0:
                return AnomalyScore(
                    anomaly_type=AnomalyType.OFF_HOURS_ACTIVITY,
                    score=min(current_person_count / 5.0, 1.0),
                    confidence=0.8,
                    description=f"Activity detected during off-hours: {current_person_count} people"
                )
        
        # Baseline comparison
        if baseline:
            expected = baseline.avg_person_count
            if expected > 0:
                deviation = abs(current_person_count - expected) / max(expected, 1)
                
                if current_person_count < expected * 0.1:
                    return AnomalyScore(
                        anomaly_type=AnomalyType.UNUSUAL_PATTERN,
                        score=min(deviation, 1.0),
                        confidence=0.7,
                        description=f"Significantly lower than baseline: {current_person_count} vs {expected:.1f}"
                    )
                
                if current_person_count > expected * 3:
                    return AnomalyScore(
                        anomaly_type=AnomalyType.UNUSUAL_PATTERN,
                        score=min(deviation / 3, 1.0),
                        confidence=0.7,
                        description=f"Significantly higher than baseline: {current_person_count} vs {expected:.1f}"
                    )
        
        return AnomalyScore(
            anomaly_type=AnomalyType.NONE,
            score=0.0,
            confidence=1.0,
            description="Normal zone activity"
        )
    
    def detect_crowd_formation(self, tracked_objects: List[Dict[str, Any]],
                              zone_id: str = None) -> AnomalyScore:
        """
        Detect crowd formations
        
        Args:
            tracked_objects: List of tracked person objects
            zone_id: Zone identifier (optional filter)
            
        Returns:
            AnomalyScore if crowd detected
        """
        threshold = self.anomaly_thresholds["crowd_size_threshold"]
        max_distance = self.anomaly_thresholds["crowd_distance_threshold"]
        
        if len(tracked_objects) < threshold:
            return AnomalyScore(
                anomaly_type=AnomalyType.NONE,
                score=0.0,
                confidence=1.0,
                description="No crowd formation"
            )
        
        # Calculate pairwise distances
        positions = np.array([obj.get("position", (0, 0)) for obj in tracked_objects])
        
        # Count close pairs
        close_pairs = 0
        for i in range(len(positions)):
            for j in range(i + 1, len(positions)):
                dist = np.linalg.norm(positions[i] - positions[j])
                if dist < max_distance:
                    close_pairs += 1
        
        if close_pairs > (len(tracked_objects) * 0.3):  # 30% of possible pairs are close
            crowd_score = min(len(tracked_objects) / (threshold * 2), 1.0)
            return AnomalyScore(
                anomaly_type=AnomalyType.CROWD_FORMATION,
                score=crowd_score,
                confidence=0.85,
                description=f"Crowd formation detected: {len(tracked_objects)} people clustered"
            )
        
        return AnomalyScore(
            anomaly_type=AnomalyType.NONE,
            score=0.0,
            confidence=1.0,
            description="No crowd formation"
        )
    
    def analyze_temporal_pattern(self, zone_id: str, hour: int) -> Dict[str, Any]:
        """
        Analyze temporal patterns for a zone
        
        Returns:
            Dictionary with temporal analysis
        """
        return {
            "hour": hour,
            "zone_id": zone_id,
            "is_peak_hour": hour in [9, 10, 12, 13, 14, 15],  # Configurable
            "is_off_hours": hour < 6 or hour > 22,
            "activity_level": self._get_expected_activity_level(hour),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    
    @staticmethod
    def _get_expected_activity_level(hour: int) -> str:
        """Get expected activity level for hour"""
        if 7 <= hour <= 9:
            return "high"  # Morning rush
        elif 12 <= hour <= 14:
            return "medium"  # Lunch
        elif 15 <= hour <= 18:
            return "high"  # Afternoon
        elif 22 <= hour or hour < 6:
            return "low"  # Night
        else:
            return "medium"
    
    def calculate_z_score(self, value: float, mean: float, std: float) -> float:
        """Calculate Z-score for anomaly detection"""
        if std == 0:
            return 0.0
        return abs((value - mean) / std)
    
    def is_statistical_anomaly(self, value: float, mean: float, std: float,
                              threshold: float = 2.5) -> bool:
        """
        Check if value is statistical anomaly (Z-score based)
        
        Args:
            value: Measurement value
            mean: Expected mean
            std: Standard deviation
            threshold: Z-score threshold
            
        Returns:
            True if anomalous
        """
        z_score = self.calculate_z_score(value, mean, std)
        return z_score > threshold


class RealTimeAnomalyDetector:
    """Real-time anomaly detection system"""
    
    def __init__(self):
        """Initialize detector"""
        self.analyzer = BehavioralAnalyzer()
        self.anomaly_buffer = []  # Rolling window of anomalies
        self.alert_queue = []
    
    def process_frame_data(self, tracked_objects: List[Dict[str, Any]],
                          zone_id: str, hour: int, day: int) -> List[AnomalyScore]:
        """
        Process frame data for anomalies
        
        Args:
            tracked_objects: List of tracked objects
            zone_id: Zone identifier
            hour: Current hour
            day: Current day
            
        Returns:
            List of detected anomalies
        """
        anomalies = []
        
        # Analyze individual behaviors
        for obj in tracked_objects:
            anomaly = self.analyzer.analyze_person_behavior(obj)
            if anomaly.score > 0.5:
                anomalies.append(anomaly)
        
        # Analyze zone-level activity
        zone_anomaly = self.analyzer.analyze_zone_activity(
            zone_id, len(tracked_objects), hour, day
        )
        if zone_anomaly.score > 0.5:
            anomalies.append(zone_anomaly)
        
        # Detect crowd formations
        crowd_anomaly = self.analyzer.detect_crowd_formation(tracked_objects, zone_id)
        if crowd_anomaly.score > 0.5:
            anomalies.append(crowd_anomaly)
        
        # Buffer and return high-confidence anomalies
        high_confidence = [a for a in anomalies if a.confidence > 0.7]
        self.anomaly_buffer.extend(high_confidence)
        
        # Keep only recent anomalies in buffer
        if len(self.anomaly_buffer) > 1000:
            self.anomaly_buffer = self.anomaly_buffer[-1000:]
        
        return high_confidence


if __name__ == "__main__":
    logger.info("Behavioral Analysis Module - Initialized")
