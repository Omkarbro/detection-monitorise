"""
Database Management Module
Handles event storage, retrieval, and query operations.
"""

import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class DatabaseSchema:
    """Database schema definitions"""
    
    @staticmethod
    def get_sql_schema() -> str:
        """Get SQL schema definition"""
        return """
        -- Core Tables
        CREATE TABLE IF NOT EXISTS cameras (
            camera_id VARCHAR(50) PRIMARY KEY,
            name VARCHAR(255),
            location VARCHAR(255),
            fps INT,
            resolution_width INT,
            resolution_height INT,
            status VARCHAR(20),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS zones (
            zone_id VARCHAR(50) PRIMARY KEY,
            camera_id VARCHAR(50),
            name VARCHAR(255),
            zone_type VARCHAR(50),
            is_restricted BOOLEAN,
            coordinates JSON,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (camera_id) REFERENCES cameras(camera_id)
        );

        CREATE TABLE IF NOT EXISTS detections (
            detection_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME NOT NULL,
            camera_id VARCHAR(50),
            frame_id INT,
            class_name VARCHAR(50),
            confidence FLOAT,
            bbox_x1 INT,
            bbox_y1 INT,
            bbox_x2 INT,
            bbox_y2 INT
        );

        CREATE TABLE IF NOT EXISTS tracked_objects (
            object_id VARCHAR(50) PRIMARY KEY,
            class_name VARCHAR(50),
            first_detected DATETIME,
            last_detected DATETIME,
            total_detections INT,
            confidence_avg FLOAT,
            status VARCHAR(20)
        );

        CREATE TABLE IF NOT EXISTS trajectories (
            trajectory_id INTEGER PRIMARY KEY AUTOINCREMENT,
            object_id VARCHAR(50),
            frame_id INT,
            timestamp DATETIME,
            x INT,
            y INT,
            vx FLOAT,
            vy FLOAT,
            speed FLOAT,
            direction FLOAT,
            FOREIGN KEY (object_id) REFERENCES tracked_objects(object_id)
        );

        CREATE TABLE IF NOT EXISTS alerts (
            alert_id VARCHAR(50) PRIMARY KEY,
            timestamp DATETIME NOT NULL,
            alert_level VARCHAR(20),
            alert_type VARCHAR(50),
            description TEXT,
            camera_id VARCHAR(50),
            zone_id VARCHAR(50),
            object_id VARCHAR(50),
            confidence FLOAT,
            acknowledged BOOLEAN DEFAULT 0,
            acknowledged_by VARCHAR(100),
            acknowledged_at DATETIME,
            resolution VARCHAR(255),
            context TEXT
        );

        CREATE TABLE IF NOT EXISTS behavioral_baseline (
            baseline_id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone_id VARCHAR(50),
            hour_of_day INT,
            day_of_week INT,
            avg_person_count FLOAT,
            max_person_count INT,
            typical_activities TEXT,
            last_updated DATETIME,
            FOREIGN KEY (zone_id) REFERENCES zones(zone_id)
        );

        CREATE TABLE IF NOT EXISTS events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME,
            event_type VARCHAR(100),
            event_data TEXT,
            camera_id VARCHAR(50),
            severity VARCHAR(20)
        );

        CREATE INDEX IF NOT EXISTS idx_detection_timestamp ON detections(timestamp);
        CREATE INDEX IF NOT EXISTS idx_detection_camera ON detections(camera_id);
        CREATE INDEX IF NOT EXISTS idx_trajectory_object ON trajectories(object_id);
        CREATE INDEX IF NOT EXISTS idx_alert_timestamp ON alerts(timestamp);
        CREATE INDEX IF NOT EXISTS idx_alert_level ON alerts(alert_level);
        CREATE INDEX IF NOT EXISTS idx_event_timestamp ON events(timestamp);
        """


class DatabaseManager:
    """Manages database operations"""
    
    def __init__(self, db_type: str = "sqlite", connection_string: str = None):
        """
        Initialize database manager
        
        Args:
            db_type: Database type (sqlite, mysql, postgresql)
            connection_string: Database connection string
        """
        self.db_type = db_type
        self.connection_string = connection_string or "detection_monitoring.db"
        self.connection = None
        self._connect()
    
    def _connect(self):
        """Establish database connection"""
        try:
            if self.db_type == "sqlite":
                import sqlite3
                self.connection = sqlite3.connect(self.connection_string)
                logger.info(f"SQLite database connected: {self.connection_string}")
            # Add other database types as needed
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
    
    def create_schema(self) -> bool:
        """Create database schema"""
        try:
            schema = DatabaseSchema.get_sql_schema()
            for statement in schema.split(';'):
                if statement.strip():
                    self.connection.execute(statement)
            self.connection.commit()
            logger.info("Database schema created successfully")
            return True
        except Exception as e:
            logger.error(f"Schema creation failed: {e}")
            return False
    
    def insert_alert(self, alert: Dict[str, Any]) -> bool:
        """Insert alert into database"""
        try:
            query = """
            INSERT INTO alerts 
            (alert_id, timestamp, alert_level, alert_type, description, 
             camera_id, zone_id, object_id, confidence, context)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            self.connection.execute(query, (
                alert["alert_id"],
                alert["timestamp"],
                alert["alert_level"],
                alert["alert_type"],
                alert["description"],
                alert.get("camera_id"),
                alert.get("zone_id"),
                alert.get("object_id"),
                alert.get("confidence", 0),
                json.dumps(alert.get("context", {}))
            ))
            self.connection.commit()
            logger.debug(f"Alert stored: {alert['alert_id']}")
            return True
        except Exception as e:
            logger.error(f"Failed to insert alert: {e}")
            return False
    
    def insert_detection(self, detection: Dict[str, Any]) -> bool:
        """Insert detection into database"""
        try:
            query = """
            INSERT INTO detections
            (timestamp, camera_id, frame_id, class_name, confidence,
             bbox_x1, bbox_y1, bbox_x2, bbox_y2)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            self.connection.execute(query, (
                detection["timestamp"],
                detection.get("camera_id"),
                detection.get("frame_id"),
                detection["class_name"],
                detection["confidence"],
                detection["bbox"][0],
                detection["bbox"][1],
                detection["bbox"][2],
                detection["bbox"][3]
            ))
            self.connection.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to insert detection: {e}")
            return False
    
    def insert_trajectory_point(self, trajectory_point: Dict[str, Any]) -> bool:
        """Insert trajectory point into database"""
        try:
            query = """
            INSERT INTO trajectories
            (object_id, frame_id, timestamp, x, y, vx, vy, speed, direction)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            self.connection.execute(query, (
                trajectory_point["object_id"],
                trajectory_point.get("frame_id"),
                trajectory_point["timestamp"],
                trajectory_point["x"],
                trajectory_point["y"],
                trajectory_point.get("vx", 0),
                trajectory_point.get("vy", 0),
                trajectory_point.get("speed", 0),
                trajectory_point.get("direction", 0)
            ))
            self.connection.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to insert trajectory point: {e}")
            return False
    
    def get_alerts(self, camera_id: str = None, alert_level: str = None,
                  hours: int = 24) -> List[Dict[str, Any]]:
        """
        Retrieve alerts from database
        
        Args:
            camera_id: Filter by camera (optional)
            alert_level: Filter by alert level (optional)
            hours: Number of hours to retrieve (default 24)
            
        Returns:
            List of alert dictionaries
        """
        try:
            cutoff = datetime.utcnow() - timedelta(hours=hours)
            
            query = "SELECT * FROM alerts WHERE timestamp > ?"
            params = [cutoff.isoformat()]
            
            if camera_id:
                query += " AND camera_id = ?"
                params.append(camera_id)
            
            if alert_level:
                query += " AND alert_level = ?"
                params.append(alert_level)
            
            query += " ORDER BY timestamp DESC"
            
            cursor = self.connection.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            
            alerts = []
            for row in cursor.fetchall():
                alert = dict(zip(columns, row))
                if alert["context"]:
                    alert["context"] = json.loads(alert["context"])
                alerts.append(alert)
            
            logger.debug(f"Retrieved {len(alerts)} alerts")
            return alerts
        except Exception as e:
            logger.error(f"Failed to retrieve alerts: {e}")
            return []
    
    def get_detections_by_timerange(self, camera_id: str, start_time: datetime,
                                   end_time: datetime) -> List[Dict[str, Any]]:
        """Get detections within time range"""
        try:
            query = """
            SELECT * FROM detections 
            WHERE camera_id = ? AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp
            """
            
            cursor = self.connection.execute(query, (
                camera_id,
                start_time.isoformat(),
                end_time.isoformat()
            ))
            
            columns = [desc[0] for desc in cursor.description]
            detections = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            return detections
        except Exception as e:
            logger.error(f"Failed to retrieve detections: {e}")
            return []
    
    def get_trajectory(self, object_id: str, max_points: int = 1000) -> List[Dict[str, Any]]:
        """Get trajectory for object"""
        try:
            query = """
            SELECT * FROM trajectories 
            WHERE object_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
            """
            
            cursor = self.connection.execute(query, (object_id, max_points))
            columns = [desc[0] for desc in cursor.description]
            trajectory = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            return list(reversed(trajectory))  # Chronological order
        except Exception as e:
            logger.error(f"Failed to retrieve trajectory: {e}")
            return []
    
    def acknowledge_alert(self, alert_id: str, user_id: str) -> bool:
        """Acknowledge an alert"""
        try:
            query = """
            UPDATE alerts 
            SET acknowledged = 1, acknowledged_by = ?, acknowledged_at = ?
            WHERE alert_id = ?
            """
            
            self.connection.execute(query, (
                user_id,
                datetime.utcnow().isoformat(),
                alert_id
            ))
            self.connection.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to acknowledge alert: {e}")
            return False
    
    def get_alert_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get alert statistics"""
        try:
            cutoff = datetime.utcnow() - timedelta(hours=hours)
            
            # Total alerts
            query = "SELECT COUNT(*) FROM alerts WHERE timestamp > ?"
            total = self.connection.execute(query, (cutoff.isoformat(),)).fetchone()[0]
            
            # Alerts by level
            query = """
            SELECT alert_level, COUNT(*) FROM alerts 
            WHERE timestamp > ?
            GROUP BY alert_level
            """
            by_level = dict(self.connection.execute(query, (cutoff.isoformat(),)).fetchall())
            
            # Acknowledged
            query = "SELECT COUNT(*) FROM alerts WHERE timestamp > ? AND acknowledged = 1"
            acknowledged = self.connection.execute(query, (cutoff.isoformat(),)).fetchone()[0]
            
            return {
                "total_alerts": total,
                "acknowledged": acknowledged,
                "unacknowledged": total - acknowledged,
                "by_level": by_level,
                "period_hours": hours
            }
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {}
    
    def cleanup_old_data(self, days: int = 30) -> bool:
        """Delete old data older than specified days"""
        try:
            cutoff = datetime.utcnow() - timedelta(days=days)
            
            tables = ["detections", "events", "trajectories"]
            for table in tables:
                query = f"DELETE FROM {table} WHERE timestamp < ?"
                self.connection.execute(query, (cutoff.isoformat(),))
            
            self.connection.commit()
            logger.info(f"Cleaned up data older than {days} days")
            return True
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")


if __name__ == "__main__":
    logger.info("Database Management Module - Initialized")
