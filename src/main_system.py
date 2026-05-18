"""
Detection & Monitoring System - Main Integration
Coordinates all components for real-time surveillance and alerting.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
import json
import numpy as np

# Import modules (assuming they're in the Python path)
from src.detection.detector import ObjectDetector, DetectionFrameProcessor
from src.tracking.tracker import DeepSORTTracker, TrajectoryAnalyzer
from src.analytics.behavioral_analyzer import BehavioralAnalyzer, RealTimeAnomalyDetector
from src.alerting.alert_engine import RuleEngine, AlertDeduplicator, NotificationService
from src.database.db_manager import DatabaseManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DetectionMonitoringSystem:
    """
    Main system coordinator for detection and monitoring
    Integrates all components into a unified pipeline
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialize the complete system
        
        Args:
            config_path: Path to configuration file
        """
        self.config = self._load_config(config_path)
        
        # Initialize components
        logger.info("Initializing Detection & Monitoring System...")
        
        # Detection layer
        self.detector = ObjectDetector(
            model_name=self.config.get("detection", {}).get("model", "yolov8"),
            confidence_threshold=self.config.get("detection", {}).get("confidence_threshold", 0.5)
        )
        self.frame_processor = DetectionFrameProcessor(self.detector)
        
        # Tracking layer
        self.tracker = DeepSORTTracker(
            max_age=self.config.get("tracking", {}).get("max_age", 100),
            min_hits=self.config.get("tracking", {}).get("min_hits", 3)
        )
        self.trajectory_analyzer = TrajectoryAnalyzer()
        
        # Behavioral analysis layer
        self.behavior_analyzer = BehavioralAnalyzer()
        self.anomaly_detector = RealTimeAnomalyDetector()
        
        # Alerting layer
        self.rule_engine = RuleEngine()
        self.alert_deduplicator = AlertDeduplicator(
            window_sec=self.config.get("alerts", {}).get("deduplication_window_sec", 60)
        )
        self.notification_service = NotificationService()
        
        # Database layer
        self.database = DatabaseManager(
            db_type=self.config.get("database", {}).get("type", "sqlite"),
            connection_string=self.config.get("database", {}).get("connection_string")
        )
        self.database.create_schema()
        
        # Statistics
        self.stats = {
            "frames_processed": 0,
            "objects_detected": 0,
            "alerts_generated": 0,
            "start_time": datetime.utcnow().isoformat() + "Z"
        }
        
        logger.info("System initialization complete")
    
    def _load_config(self, config_path: str = None) -> Dict[str, Any]:
        """Load configuration from file or use defaults"""
        default_config = {
            "system": {
                "name": "Detection & Monitoring System",
                "version": "1.0.0"
            },
            "detection": {
                "model": "yolov8",
                "confidence_threshold": 0.5,
                "gpu_acceleration": True
            },
            "tracking": {
                "algorithm": "deepsort",
                "max_age": 100,
                "min_hits": 3
            },
            "alerts": {
                "enabled": True,
                "deduplication_window_sec": 60,
                "escalation_enabled": True
            },
            "notifications": {
                "email": {"enabled": True},
                "sms": {"enabled": True},
                "webhook": {"enabled": True},
                "dashboard": {"enabled": True}
            },
            "database": {
                "type": "sqlite",
                "connection_string": "detection_monitoring.db"
            }
        }
        
        if config_path:
            try:
                with open(config_path, 'r') as f:
                    loaded_config = json.load(f)
                    default_config.update(loaded_config)
                    logger.info(f"Configuration loaded from {config_path}")
            except Exception as e:
                logger.warning(f"Failed to load config from {config_path}, using defaults: {e}")
        
        return default_config
    
    def process_frame(self, frame: Any, camera_id: str, frame_id: int, 
                     zone_id: str = None) -> Dict[str, Any]:
        """
        Process a video frame through the complete pipeline
        
        Args:
            frame: Video frame (numpy array)
            camera_id: Source camera identifier
            frame_id: Frame sequence number
            zone_id: Optional zone identifier
            
        Returns:
            Processing result with detections and alerts
        """
        result = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "frame_id": frame_id,
            "camera_id": camera_id,
            "zone_id": zone_id,
            "detections": [],
            "tracked_objects": [],
            "anomalies": [],
            "alerts": []
        }
        
        try:
            # Step 1: Object Detection
            detections = self.frame_processor.process_frame(frame)
            result["detections"] = detections["detections"]
            self.stats["frames_processed"] += 1
            self.stats["objects_detected"] += len(result["detections"])
            
            # Step 2: Multi-Object Tracking
            tracked_objects = self.tracker.get_active_tracks()
            result["tracked_objects"] = [
                {
                    "object_id": obj.object_id,
                    "class": obj.class_name,
                    "position": obj.get_position(),
                    "velocity": obj.get_velocity(),
                    "confidence": obj.get_confidence_avg()
                }
                for obj in tracked_objects.values()
            ]
            
            # Step 3: Behavioral Analysis
            current_hour = datetime.utcnow().hour
            current_day = datetime.utcnow().weekday()
            
            for obj_data in result["tracked_objects"]:
                anomaly = self.behavior_analyzer.analyze_person_behavior(obj_data)
                if anomaly.score > 0.5:
                    result["anomalies"].append({
                        "object_id": obj_data["object_id"],
                        "anomaly_type": anomaly.anomaly_type.value,
                        "score": anomaly.score,
                        "description": anomaly.description
                    })
            
            # Step 4: Rule Evaluation & Alert Generation
            for obj_data in result["tracked_objects"]:
                event_data = {
                    "camera_id": camera_id,
                    "zone_id": zone_id,
                    "object_id": obj_data["object_id"],
                    "confidence": obj_data["confidence"],
                    "in_restricted_zone": zone_id and "restricted" in zone_id,
                    "speed": np.linalg.norm(obj_data["velocity"]),
                    "hour": current_hour,
                    "person_count": len(result["tracked_objects"])
                }
                
                triggered_rules = self.rule_engine.evaluate_rules(event_data)
                
                for rule in triggered_rules:
                    alert = self.rule_engine.create_alert(rule, event_data)
                    
                    # Deduplication
                    if self.alert_deduplicator.add_alert(alert):
                        # New alert
                        result["alerts"].append(alert.to_dict())
                        self.stats["alerts_generated"] += 1
                        
                        # Send notifications
                        channels = self._get_alert_channels(alert.alert_level)
                        self.notification_service.send_alert(alert, channels)
                        
                        # Store in database
                        self.database.insert_alert(alert.to_dict())
            
        except Exception as e:
            logger.error(f"Frame processing error: {e}")
            result["error"] = str(e)
        
        return result
    
    def _get_alert_channels(self, alert_level: Any) -> List[str]:
        """Determine notification channels based on alert level"""
        # Simulated channel selection
        channels = ["database"]
        
        if alert_level.value >= 3:  # MEDIUM and above
            channels.extend(["email", "dashboard"])
        
        if alert_level.value >= 4:  # HIGH and above
            channels.append("sms")
        
        if alert_level.value >= 5:  # CRITICAL
            channels.append("webhook")
        
        return channels
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status and statistics"""
        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "status": "operational",
            "stats": self.stats,
            "config": self.config
        }
    
    def get_recent_alerts(self, hours: int = 1) -> List[Dict[str, Any]]:
        """Get recent alerts"""
        return self.database.get_alerts(hours=hours)
    
    def acknowledge_alert(self, alert_id: str, user_id: str) -> bool:
        """Acknowledge an alert"""
        return self.database.acknowledge_alert(alert_id, user_id)
    
    def shutdown(self):
        """Gracefully shutdown system"""
        logger.info("Shutting down Detection & Monitoring System...")
        self.database.close()
        logger.info("System shutdown complete")


def main():
    """Example usage"""
    logger.info("=" * 60)
    logger.info("Detection & Monitoring System v1.0.0")
    logger.info("=" * 60)
    
    # Initialize system
    system = DetectionMonitoringSystem()
    
    # Display system status
    status = system.get_system_status()
    logger.info(f"\nSystem Status:")
    logger.info(json.dumps(status, indent=2))
    
    # Example configuration
    logger.info(f"\nSystem Configuration:")
    logger.info(json.dumps(system.config, indent=2))
    
    # Cleanup
    system.shutdown()


if __name__ == "__main__":
    main()
