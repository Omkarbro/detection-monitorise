"""
Alerting and Trigger Mechanisms Module
Implements alert rules, trigger evaluation, and multi-channel notifications.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Any, Callable, Optional
from dataclasses import dataclass, field, asdict
import logging
import json
from collections import defaultdict

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """Alert severity levels"""
    CRITICAL = 5
    HIGH = 4
    MEDIUM = 3
    LOW = 2
    INFO = 1


class AlertType(Enum):
    """Types of security alerts"""
    ZONE_BREACH = "zone_breach"
    LOITERING = "loitering"
    CROWD_FORMATION = "crowd_formation"
    OFF_HOURS_ACTIVITY = "off_hours_activity"
    ABSENCE = "absence"
    BEHAVIORAL_ANOMALY = "behavioral_anomaly"
    HIGH_SPEED_MOVEMENT = "high_speed_movement"
    ERRATIC_MOVEMENT = "erratic_movement"
    UNAUTHORIZED_ACCESS = "unauthorized_access"


@dataclass
class Alert:
    """Alert data structure"""
    alert_id: str
    timestamp: str
    alert_level: AlertLevel
    alert_type: AlertType
    description: str
    source_camera: str
    zone_id: str
    object_id: str = None
    confidence: float = 0.0
    bbox: Dict[str, int] = None
    context: Dict[str, Any] = field(default_factory=dict)
    actions_triggered: List[str] = field(default_factory=list)
    acknowledged: bool = False
    acknowledged_by: str = None
    acknowledged_at: str = None
    resolution: str = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "alert_id": self.alert_id,
            "timestamp": self.timestamp,
            "alert_level": self.alert_level.name,
            "alert_type": self.alert_type.name,
            "description": self.description,
            "source": {
                "camera_id": self.source_camera,
                "zone_id": self.zone_id,
            },
            "object": {
                "object_id": self.object_id,
                "confidence": self.confidence,
                "bbox": self.bbox
            },
            "context": self.context,
            "actions_triggered": self.actions_triggered,
            "acknowledged": self.acknowledged,
            "acknowledged_by": self.acknowledged_by,
            "acknowledged_at": self.acknowledged_at,
            "resolution": self.resolution
        }
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class AlertRule:
    """Rule for triggering alerts"""
    rule_id: str
    name: str
    rule_type: AlertType
    condition: Callable[[Dict[str, Any]], bool]
    alert_level: AlertLevel
    enabled: bool = True
    priority: int = 0  # Higher priority triggers first
    cooldown_sec: float = 0  # Minimum time between alerts for same object
    
    def evaluate(self, data: Dict[str, Any]) -> bool:
        """Evaluate rule condition"""
        if not self.enabled:
            return False
        try:
            return self.condition(data)
        except Exception as e:
            logger.error(f"Error evaluating rule {self.rule_id}: {e}")
            return False


class RuleEngine:
    """Evaluates rules and generates alerts"""
    
    def __init__(self):
        """Initialize rule engine"""
        self.rules: Dict[str, AlertRule] = {}
        self.alert_history: List[Alert] = []
        self.cooldown_tracker: Dict[str, datetime] = {}  # Track rule cooldowns per object
        self.max_history = 10000
        self._setup_default_rules()
    
    def _setup_default_rules(self):
        """Set up default alert rules"""
        
        # Zone breach rule
        self.add_rule(AlertRule(
            rule_id="rule_zone_breach",
            name="Zone Breach",
            rule_type=AlertType.ZONE_BREACH,
            condition=lambda data: (
                data.get("in_restricted_zone", False) and
                data.get("confidence", 0) > 0.7
            ),
            alert_level=AlertLevel.HIGH,
            priority=10,
            cooldown_sec=30
        ))
        
        # Loitering rule
        self.add_rule(AlertRule(
            rule_id="rule_loitering",
            name="Loitering Detected",
            rule_type=AlertType.LOITERING,
            condition=lambda data: (
                data.get("time_stationary_sec", 0) > 300 and
                data.get("speed", 0) < 0.1
            ),
            alert_level=AlertLevel.MEDIUM,
            priority=5,
            cooldown_sec=60
        ))
        
        # High speed movement rule
        self.add_rule(AlertRule(
            rule_id="rule_high_speed",
            name="High Speed Movement",
            rule_type=AlertType.HIGH_SPEED_MOVEMENT,
            condition=lambda data: (
                data.get("speed", 0) > 3.0 and
                data.get("confidence", 0) > 0.85
            ),
            alert_level=AlertLevel.HIGH,
            priority=8,
            cooldown_sec=5
        ))
        
        # Erratic movement rule
        self.add_rule(AlertRule(
            rule_id="rule_erratic",
            name="Erratic Movement",
            rule_type=AlertType.ERRATIC_MOVEMENT,
            condition=lambda data: (
                data.get("acceleration_magnitude", 0) > 5.0 or
                data.get("direction_changes_per_sec", 0) > 2
            ),
            alert_level=AlertLevel.MEDIUM,
            priority=5,
            cooldown_sec=10
        ))
        
        # Crowd formation rule
        self.add_rule(AlertRule(
            rule_id="rule_crowd",
            name="Crowd Formation",
            rule_type=AlertType.CROWD_FORMATION,
            condition=lambda data: (
                data.get("crowd_size", 0) > 5 and
                data.get("avg_person_distance", 0) < 1.5
            ),
            alert_level=AlertLevel.MEDIUM,
            priority=6,
            cooldown_sec=30
        ))
        
        # Off-hours activity rule
        self.add_rule(AlertRule(
            rule_id="rule_off_hours",
            name="Off-Hours Activity",
            rule_type=AlertType.OFF_HOURS_ACTIVITY,
            condition=lambda data: (
                (data.get("hour", 12) < 6 or data.get("hour", 12) > 22) and
                data.get("person_count", 0) > 0
            ),
            alert_level=AlertLevel.MEDIUM,
            priority=4,
            cooldown_sec=60
        ))
        
        logger.info(f"Default rules initialized: {len(self.rules)} rules")
    
    def add_rule(self, rule: AlertRule) -> bool:
        """
        Add new alert rule
        
        Args:
            rule: AlertRule instance
            
        Returns:
            True if added successfully
        """
        self.rules[rule.rule_id] = rule
        logger.info(f"Rule added: {rule.rule_id} - {rule.name}")
        return True
    
    def remove_rule(self, rule_id: str) -> bool:
        """Remove alert rule"""
        if rule_id in self.rules:
            del self.rules[rule_id]
            logger.info(f"Rule removed: {rule_id}")
            return True
        return False
    
    def evaluate_rules(self, data: Dict[str, Any]) -> List[AlertRule]:
        """
        Evaluate all rules against data
        
        Args:
            data: Event data dictionary
            
        Returns:
            List of triggered rules
        """
        triggered_rules = []
        
        # Sort by priority
        sorted_rules = sorted(self.rules.values(), key=lambda r: r.priority, reverse=True)
        
        for rule in sorted_rules:
            # Check cooldown
            cooldown_key = f"{rule.rule_id}_{data.get('object_id', 'global')}"
            if cooldown_key in self.cooldown_tracker:
                if datetime.utcnow() < self.cooldown_tracker[cooldown_key]:
                    continue
            
            # Evaluate condition
            if rule.evaluate(data):
                triggered_rules.append(rule)
                
                # Set cooldown
                if rule.cooldown_sec > 0:
                    self.cooldown_tracker[cooldown_key] = (
                        datetime.utcnow() + timedelta(seconds=rule.cooldown_sec)
                    )
        
        return triggered_rules
    
    def create_alert(self, rule: AlertRule, data: Dict[str, Any]) -> Alert:
        """
        Create alert from triggered rule
        
        Args:
            rule: Triggered AlertRule
            data: Event data
            
        Returns:
            Alert instance
        """
        alert_id = f"ALT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{len(self.alert_history):05d}"
        
        alert = Alert(
            alert_id=alert_id,
            timestamp=datetime.utcnow().isoformat() + "Z",
            alert_level=rule.alert_level,
            alert_type=rule.rule_type,
            description=rule.name + ": " + data.get("description", ""),
            source_camera=data.get("camera_id", "unknown"),
            zone_id=data.get("zone_id", "unknown"),
            object_id=data.get("object_id"),
            confidence=data.get("confidence", 0.0),
            bbox=data.get("bbox"),
            context={
                "rule_id": rule.rule_id,
                "baseline_activity": data.get("baseline_activity"),
                "current_activity": data.get("current_activity"),
                **data
            }
        )
        
        self.alert_history.append(alert)
        
        # Maintain history size
        if len(self.alert_history) > self.max_history:
            self.alert_history = self.alert_history[-self.max_history:]
        
        logger.info(f"Alert created: {alert_id} - {rule.name}")
        return alert
    
    def get_active_alerts(self, minutes: int = 5) -> List[Alert]:
        """Get recent unacknowledged alerts"""
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        cutoff_str = cutoff.isoformat() + "Z"
        
        return [
            alert for alert in self.alert_history
            if not alert.acknowledged and alert.timestamp > cutoff_str
        ]
    
    def acknowledge_alert(self, alert_id: str, user_id: str = "system") -> bool:
        """Acknowledge an alert"""
        for alert in self.alert_history:
            if alert.alert_id == alert_id:
                alert.acknowledged = True
                alert.acknowledged_by = user_id
                alert.acknowledged_at = datetime.utcnow().isoformat() + "Z"
                logger.info(f"Alert acknowledged: {alert_id} by {user_id}")
                return True
        return False
    
    def resolve_alert(self, alert_id: str, resolution: str) -> bool:
        """Resolve an alert"""
        for alert in self.alert_history:
            if alert.alert_id == alert_id:
                alert.resolution = resolution
                logger.info(f"Alert resolved: {alert_id}")
                return True
        return False


class AlertDeduplicator:
    """Deduplicates and consolidates alerts"""
    
    def __init__(self, window_sec: float = 60):
        """
        Initialize deduplicator
        
        Args:
            window_sec: Time window for deduplication
        """
        self.window_sec = window_sec
        self.alert_buffer: Dict[str, List[Alert]] = defaultdict(list)
    
    def add_alert(self, alert: Alert) -> Optional[Alert]:
        """
        Add alert and check for duplicates
        
        Args:
            alert: Alert instance
            
        Returns:
            Original alert if not duplicate, None if duplicate
        """
        key = f"{alert.alert_type.name}_{alert.source_camera}_{alert.object_id}"
        
        # Clean old alerts from buffer
        cutoff = datetime.utcnow() - timedelta(seconds=self.window_sec)
        cutoff_str = cutoff.isoformat() + "Z"
        
        self.alert_buffer[key] = [
            a for a in self.alert_buffer[key]
            if a.timestamp > cutoff_str
        ]
        
        # Check for duplicates
        if self.alert_buffer[key]:
            # Duplicate found, extend duration instead of creating new alert
            logger.debug(f"Alert deduplicated: {key}")
            return None
        
        # New alert, add to buffer
        self.alert_buffer[key].append(alert)
        return alert


class NotificationService:
    """Handles alert notifications"""
    
    def __init__(self):
        """Initialize notification service"""
        self.channels = {}
        self.notification_history = []
    
    def register_channel(self, channel_name: str, handler: Callable) -> bool:
        """
        Register notification channel
        
        Args:
            channel_name: Channel name (email, sms, webhook, etc.)
            handler: Callable that sends notification
            
        Returns:
            True if registered
        """
        self.channels[channel_name] = handler
        logger.info(f"Notification channel registered: {channel_name}")
        return True
    
    def send_alert(self, alert: Alert, channels: List[str] = None) -> Dict[str, bool]:
        """
        Send alert through specified channels
        
        Args:
            alert: Alert to send
            channels: List of channel names (uses all if None)
            
        Returns:
            Dictionary mapping channel names to success status
        """
        if channels is None:
            channels = list(self.channels.keys())
        
        results = {}
        
        for channel in channels:
            if channel not in self.channels:
                logger.warning(f"Channel not registered: {channel}")
                results[channel] = False
                continue
            
            try:
                success = self.channels[channel](alert)
                results[channel] = success
                logger.info(f"Alert sent via {channel}: {alert.alert_id}")
                alert.actions_triggered.append(channel)
            except Exception as e:
                logger.error(f"Failed to send alert via {channel}: {e}")
                results[channel] = False
        
        self.notification_history.append({
            "alert_id": alert.alert_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "channels": results
        })
        
        return results


def create_default_notification_handlers() -> Dict[str, Callable]:
    """Create default notification handlers"""
    
    def email_handler(alert: Alert) -> bool:
        """Send email notification (simulated)"""
        logger.info(f"[EMAIL] To: security@company.com - {alert.alert_type.name}")
        return True
    
    def sms_handler(alert: Alert) -> bool:
        """Send SMS notification (simulated)"""
        logger.info(f"[SMS] [{alert.alert_level.name}] {alert.alert_type.name}")
        return True
    
    def webhook_handler(alert: Alert) -> bool:
        """Send webhook notification (simulated)"""
        logger.info(f"[WEBHOOK] POST /alerts - {alert.alert_id}")
        return True
    
    def dashboard_handler(alert: Alert) -> bool:
        """Send to dashboard (simulated)"""
        logger.info(f"[DASHBOARD] Update: {alert.alert_type.name}")
        return True
    
    def database_handler(alert: Alert) -> bool:
        """Store in database (simulated)"""
        logger.info(f"[DATABASE] Store alert: {alert.alert_id}")
        return True
    
    return {
        "email": email_handler,
        "sms": sms_handler,
        "webhook": webhook_handler,
        "dashboard": dashboard_handler,
        "database": database_handler
    }


if __name__ == "__main__":
    logger.info("Alerting Module - Initialized")
