# API Reference - Detection & Monitoring System

## Table of Contents
1. [Object Detection API](#object-detection-api)
2. [Tracking API](#tracking-api)
3. [Behavioral Analysis API](#behavioral-analysis-api)
4. [Alert Engine API](#alert-engine-api)
5. [Database API](#database-api)
6. [Main System API](#main-system-api)

---

## Object Detection API

### ObjectDetector Class

```python
class ObjectDetector:
    def __init__(self, model_name: str = "yolov8", confidence_threshold: float = 0.5)
    def detect(self, frame: np.ndarray) -> List[Detection]
    def detect_with_nms(self, frame: np.ndarray, iou_threshold: float = 0.4) -> List[Detection]
    def draw_detections(self, frame: np.ndarray, detections: List[Detection]) -> np.ndarray
```

### Methods

#### `detect(frame: np.ndarray) -> List[Detection]`
Detect objects in a frame without NMS post-processing.

**Parameters:**
- `frame` (np.ndarray): Input image (BGR format)

**Returns:**
- List of `Detection` objects with bounding boxes and confidence scores

**Example:**
```python
detector = ObjectDetector(model_name="yolov8")
detections = detector.detect(frame)
for det in detections:
    print(f"{det.class_name}: {det.confidence:.2f}")
```

#### `detect_with_nms(frame: np.ndarray, iou_threshold: float = 0.4) -> List[Detection]`
Detect objects with Non-Maximum Suppression to remove overlaps.

**Parameters:**
- `frame` (np.ndarray): Input image
- `iou_threshold` (float): IoU threshold for NMS (0-1)

**Returns:**
- Deduplicated list of Detection objects

#### `draw_detections(frame: np.ndarray, detections: List[Detection]) -> np.ndarray`
Draw bounding boxes and labels on frame.

**Parameters:**
- `frame` (np.ndarray): Input image
- `detections` (List[Detection]): Detections to draw

**Returns:**
- Annotated frame with bounding boxes and labels

---

### Detection Dataclass

```python
@dataclass
class Detection:
    class_name: str
    class_id: int
    bbox: BoundingBox
    confidence: float
    object_id: str = None
    timestamp: str = None
    features: Dict[str, Any] = None
```

**Properties:**
- `class_name`: Class name (e.g., "person", "vehicle")
- `bbox`: BoundingBox with x1, y1, x2, y2 coordinates
- `confidence`: Detection confidence (0-1)
- `to_dict()`: Convert to dictionary format

---

## Tracking API

### DeepSORTTracker Class

```python
class DeepSORTTracker:
    def __init__(self, max_age: int = 100, min_hits: int = 3)
    def update(self, detections: List[Dict[str, Any]], frame_id: int)
    def get_active_tracks(self) -> Dict[str, TrackedObject]
```

### Methods

#### `update(detections: List[Dict[str, Any]], frame_id: int)`
Update tracker with new detections.

**Parameters:**
- `detections` (List[Dict]): List with bbox, confidence, features
- `frame_id` (int): Current frame number

**Example:**
```python
tracker = DeepSORTTracker()
for frame_id, frame in enumerate(video):
    detections = detector.detect(frame)
    tracker.update([det.to_dict() for det in detections], frame_id)
    tracks = tracker.get_active_tracks()
```

#### `get_active_tracks() -> Dict[str, TrackedObject]`
Get confirmed active tracks.

**Returns:**
- Dictionary mapping object_id to TrackedObject

---

### TrackedObject Class

```python
@dataclass
class TrackedObject:
    object_id: str
    class_name: str
    trajectory: List[TrajectoryPoint]
    age: int
    hits: int
    status: str
```

**Methods:**
- `get_position()`: Current centroid (x, y)
- `get_velocity()`: Velocity vector (vx, vy)
- `get_confidence_avg()`: Average detection confidence

---

## Behavioral Analysis API

### BehavioralAnalyzer Class

```python
class BehavioralAnalyzer:
    def __init__()
    def analyze_person_behavior(self, tracked_object: Dict) -> AnomalyScore
    def analyze_zone_activity(self, zone_id: str, person_count: int, 
                             hour: int, day: int) -> AnomalyScore
    def detect_crowd_formation(self, tracked_objects: List[Dict]) -> AnomalyScore
```

### Methods

#### `analyze_person_behavior(tracked_object: Dict) -> AnomalyScore`
Analyze individual person's behavior for anomalies.

**Parameters:**
- `tracked_object` (Dict): Object with velocity, acceleration, position data

**Returns:**
- `AnomalyScore` with type, score (0-1), confidence, description

**Example:**
```python
analyzer = BehavioralAnalyzer()
for obj in tracked_objects:
    anomaly = analyzer.analyze_person_behavior({
        "velocity": (0.5, 0.2),
        "acceleration": (0.1, 0.05),
        "time_stationary_sec": 350
    })
    if anomaly.score > 0.5:
        print(f"Anomaly: {anomaly.description}")
```

#### `analyze_zone_activity(...) -> AnomalyScore`
Analyze zone-level activity.

**Parameters:**
- `zone_id` (str): Zone identifier
- `person_count` (int): Current person count
- `hour` (int): Hour (0-23)
- `day` (int): Day of week (0-6)

**Returns:**
- AnomalyScore for zone-level anomaly

#### `detect_crowd_formation(tracked_objects: List[Dict]) -> AnomalyScore`
Detect crowd formations.

**Parameters:**
- `tracked_objects` (List[Dict]): List of tracked person objects

**Returns:**
- AnomalyScore with crowd details

---

### AnomalyScore Dataclass

```python
@dataclass
class AnomalyScore:
    anomaly_type: AnomalyType
    score: float  # 0-1
    confidence: float  # 0-1
    description: str
    timestamp: str
```

**Enum Values:**
- LOITERING, ERRATIC_MOVEMENT, HIGH_SPEED, CROWD_FORMATION
- ZONE_BREACH, OFF_HOURS_ACTIVITY, UNUSUAL_PATTERN, NONE

---

## Alert Engine API

### RuleEngine Class

```python
class RuleEngine:
    def __init__()
    def add_rule(self, rule: AlertRule) -> bool
    def remove_rule(self, rule_id: str) -> bool
    def evaluate_rules(self, data: Dict[str, Any]) -> List[AlertRule]
    def create_alert(self, rule: AlertRule, data: Dict) -> Alert
```

### Methods

#### `evaluate_rules(data: Dict[str, Any]) -> List[AlertRule]`
Evaluate all active rules against data.

**Parameters:**
- `data` (Dict): Event data with object, zone, camera info

**Returns:**
- List of triggered AlertRule objects

**Example:**
```python
engine = RuleEngine()
triggered = engine.evaluate_rules({
    "camera_id": "camera_01",
    "zone_id": "zone_executive",
    "object_id": "person_001",
    "confidence": 0.95,
    "in_restricted_zone": True
})

for rule in triggered:
    alert = engine.create_alert(rule, data)
    print(f"Alert: {alert.description}")
```

#### `create_alert(rule: AlertRule, data: Dict) -> Alert`
Create alert from triggered rule and data.

**Returns:**
- Alert object ready for notification

---

### Alert Dataclass

```python
@dataclass
class Alert:
    alert_id: str
    timestamp: str
    alert_level: AlertLevel
    alert_type: AlertType
    description: str
    source_camera: str
    zone_id: str
```

**Methods:**
- `to_dict()`: Convert to dictionary
- `to_json()`: Convert to JSON string

---

### NotificationService Class

```python
class NotificationService:
    def register_channel(self, channel_name: str, handler: Callable) -> bool
    def send_alert(self, alert: Alert, channels: List[str] = None) -> Dict[str, bool]
```

**Example:**
```python
notifier = NotificationService()

def email_handler(alert):
    # Send email
    return True

notifier.register_channel("email", email_handler)
results = notifier.send_alert(alert, channels=["email", "dashboard"])
```

---

## Database API

### DatabaseManager Class

```python
class DatabaseManager:
    def __init__(self, db_type: str = "sqlite", connection_string: str = None)
    def create_schema(self) -> bool
    def insert_alert(self, alert: Dict) -> bool
    def insert_detection(self, detection: Dict) -> bool
    def get_alerts(self, camera_id: str = None, alert_level: str = None, 
                  hours: int = 24) -> List[Dict]
    def get_trajectory(self, object_id: str, max_points: int = 1000) -> List[Dict]
    def acknowledge_alert(self, alert_id: str, user_id: str) -> bool
    def get_alert_statistics(self, hours: int = 24) -> Dict[str, Any]
    def cleanup_old_data(self, days: int = 30) -> bool
```

### Methods

#### `insert_alert(alert: Dict) -> bool`
Store alert in database.

**Example:**
```python
db = DatabaseManager()
db.insert_alert({
    "alert_id": "ALT-001",
    "timestamp": "2026-05-18T14:32:45Z",
    "alert_level": "HIGH",
    "alert_type": "ZONE_BREACH"
})
```

#### `get_alerts(...) -> List[Dict]`
Retrieve alerts from database.

**Parameters:**
- `camera_id` (str): Filter by camera
- `alert_level` (str): Filter by level
- `hours` (int): Hours to retrieve

**Returns:**
- List of alert dictionaries

**Example:**
```python
recent_alerts = db.get_alerts(alert_level="HIGH", hours=1)
```

#### `get_trajectory(object_id: str, max_points: int = 1000) -> List[Dict]`
Get trajectory history for object.

**Returns:**
- List of trajectory points with position, velocity, timestamp

#### `get_alert_statistics(hours: int = 24) -> Dict[str, Any]`
Get alert statistics.

**Returns:**
```python
{
    "total_alerts": 45,
    "acknowledged": 40,
    "unacknowledged": 5,
    "by_level": {"HIGH": 10, "MEDIUM": 35},
    "period_hours": 24
}
```

---

## Main System API

### DetectionMonitoringSystem Class

```python
class DetectionMonitoringSystem:
    def __init__(self, config_path: str = None)
    def process_frame(self, frame: Any, camera_id: str, frame_id: int, 
                     zone_id: str = None) -> Dict[str, Any]
    def get_system_status(self) -> Dict[str, Any]
    def get_recent_alerts(self, hours: int = 1) -> List[Dict[str, Any]]
    def acknowledge_alert(self, alert_id: str, user_id: str) -> bool
    def shutdown()
```

### Methods

#### `process_frame(...) -> Dict[str, Any]`
Process single video frame through complete pipeline.

**Parameters:**
- `frame` (np.ndarray): Video frame
- `camera_id` (str): Source camera ID
- `frame_id` (int): Frame sequence number
- `zone_id` (str): Zone identifier

**Returns:**
```python
{
    "timestamp": "2026-05-18T14:32:45Z",
    "frame_id": 1234,
    "detections": [...],
    "tracked_objects": [...],
    "anomalies": [...],
    "alerts": [...]
}
```

**Example:**
```python
system = DetectionMonitoringSystem()
for frame in video_stream:
    result = system.process_frame(
        frame=frame,
        camera_id="camera_01",
        frame_id=frame_number,
        zone_id="zone_lobby"
    )
    
    if result["alerts"]:
        print(f"Generated {len(result['alerts'])} alerts")
```

#### `get_system_status() -> Dict[str, Any]`
Get current system status and statistics.

**Returns:**
```python
{
    "status": "operational",
    "stats": {
        "frames_processed": 15000,
        "objects_detected": 2500,
        "alerts_generated": 45
    },
    "uptime": "2 hours"
}
```

#### `get_recent_alerts(hours: int = 1) -> List[Dict]`
Get recent unacknowledged alerts.

---

## Common Data Structures

### BoundingBox
```python
@dataclass
class BoundingBox:
    x1: int
    y1: int
    x2: int
    y2: int
    
    @property
    def width: int
    @property
    def height: int
    @property
    def center: Tuple[int, int]
    @property
    def area: int
```

### TrajectoryPoint
```python
@dataclass
class TrajectoryPoint:
    frame_id: int
    timestamp: str
    x: float
    y: float
    vx: float
    vy: float
    speed: float
    direction: float
```

---

## Error Handling

All API methods include error handling. Check return values:

```python
try:
    result = system.process_frame(frame, camera_id, frame_id)
    if "error" in result:
        logger.error(f"Processing error: {result['error']}")
except Exception as e:
    logger.error(f"System error: {e}")
```

---

## Performance Optimization Tips

1. **Batch Processing**: Process multiple frames for efficiency
2. **GPU Acceleration**: Enable CUDA for detection
3. **Frame Skipping**: Detect every N frames, use tracking between
4. **Database Indexing**: Create indexes on timestamp and object_id
5. **Alert Deduplication**: Prevent alert storms with cooldown periods

---

For more information, see [FRAMEWORK.md](../FRAMEWORK.md) and [README.md](../README.md).
