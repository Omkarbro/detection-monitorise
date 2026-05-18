# Detection & Monitoring Framework
## Comprehensive System for Object Detection, Tracking, and Behavioral Analysis

---

## Table of Contents
1. [Object Detection](#object-detection)
2. [Movement Tracking](#movement-tracking)
3. [Behavioral Analysis](#behavioral-analysis)
4. [Trigger Mechanisms](#trigger-mechanisms)
5. [Integration and Alerting](#integration-and-alerting)
6. [System Architecture](#system-architecture)

---

## Object Detection

### Overview
Accurate identification and localization of humans and objects within a monitored scene using state-of-the-art deep learning models.

### Methodologies

#### 1. **Detection Models**
- **YOLO (You Only Look Once)**: Real-time detection, ~30-60 FPS, excellent for continuous monitoring
- **Faster R-CNN**: High accuracy (~90%+), moderate speed (~5-15 FPS)
- **SSD (Single Shot Detector)**: Balance between speed and accuracy
- **EfficientDet**: Optimized for edge deployment with high accuracy

#### 2. **Confidence Thresholding**
- **Primary Threshold**: 0.5-0.7 (filter obvious false positives)
- **Secondary Threshold**: 0.3-0.5 (for secondary analysis with lower confidence)
- **Quality Metrics**: Precision, Recall, F1-Score monitoring

#### 3. **Bounding Box Structure**
```
Detection Output Format:
{
  "timestamp": "2026-05-18T14:32:45.123Z",
  "frame_id": 1234,
  "source_id": "camera_01",
  "detections": [
    {
      "class": "person",
      "class_id": 0,
      "bbox": {
        "x1": 150,
        "y1": 200,
        "x2": 320,
        "y2": 450,
        "width": 170,
        "height": 250
      },
      "confidence": 0.95,
      "object_id": "person_001",
      "features": {
        "color": [128, 64, 200],
        "pose_keypoints": [...],
        "embedding": [...]
      }
    }
  ]
}
```

#### 4. **Multi-Class Detection Support**
- **Person**: Primary target, critical for behavioral analysis
- **Vehicle**: Detection and classification (car, truck, motorcycle)
- **Objects**: Bags, weapons, packages (configurable per deployment)
- **Groups/Crowds**: Aggregated person detection into crowd formations

#### 5. **Performance Optimization**
- GPU acceleration (CUDA/TensorRT)
- Model quantization (INT8, FP16) for edge devices
- Batch processing for multiple camera streams
- Frame skipping strategies (detect every N frames + tracking)

---

## Movement Tracking

### Overview
Continuous tracking of detected objects across frames with trajectory mapping, ensuring object identity persistence and reliable motion estimation.

### Core Algorithms

#### 1. **Centroid Tracking**
Simple but effective approach:
- Calculate detection centroid: `(center_x, center_y) = ((x1+x2)/2, (y1+y2)/2)`
- Match centroids between frames based on Euclidean distance
- Threshold for maximum displacement between frames
- Suitable for non-overlapping, sparse scenes

```
Centroid Matching:
distance = sqrt((cx1-cx2)² + (cy1-cy2)²)
if distance < MAX_DISTANCE:
    object_id_new = object_id_old
```

#### 2. **Kalman Filtering**
Probabilistic filtering for robust tracking:
- **State Vector**: [x, y, vx, vy, width, height]
- **Prediction**: Estimate next position based on velocity
- **Update**: Correct prediction with actual detection
- Handles temporary occlusions and missed detections

```
State Transition Model:
x_t = x_t-1 + vx * dt
y_t = y_t-1 + vy * dt
vx_t = vx_t-1 + ax * dt
vy_t = vy_t-1 + ay * dt
```

#### 3. **Hungarian Algorithm**
Optimal bipartite matching between predicted and detected objects:
- Minimize total assignment cost
- Handle complex multi-object scenarios
- Prevent ID switching in dense crowds
- Computational complexity: O(n³)

#### 4. **DeepSORT (Deep Simple Online and Realtime Tracking)**
Advanced tracking combining motion and appearance:
- Kalman filter for motion prediction
- Cosine distance for appearance-based matching
- ReID (Re-Identification) embeddings from deep CNN
- Optimal for long-term tracking in complex scenes

**DeepSORT Process:**
```
1. Detect objects in current frame
2. Predict object positions (Kalman)
3. Extract appearance features (CNN embeddings)
4. Match predictions to detections:
   a. Calculate motion-based distance
   b. Calculate appearance-based distance
   c. Use gated distance: combine both metrics
5. Update Kalman filters with matched detections
6. Manage track lifecycle (initialization, confirmation, deletion)
```

### Trajectory Mapping

#### 1. **Position History**
```
Trajectory Structure:
{
  "object_id": "person_001",
  "class": "person",
  "trajectory": [
    {"frame": 100, "timestamp": "2026-05-18T14:32:45.100Z", "x": 150, "y": 200},
    {"frame": 101, "timestamp": "2026-05-18T14:32:45.133Z", "x": 155, "y": 205},
    {"frame": 102, "timestamp": "2026-05-18T14:32:45.166Z", "x": 160, "y": 210}
  ]
}
```

#### 2. **Motion Metrics**
- **Velocity**: dx/dt, dy/dt (pixels per second)
- **Speed**: sqrt(vx² + vy²)
- **Acceleration**: change in velocity over time
- **Direction**: atan2(dy, dx) in degrees
- **Heading**: normalized direction vector

#### 3. **Anomaly Detection in Trajectories**
- **Sudden Direction Changes**: |Δdirection| > 90° indicates sharp turn
- **Impossible Velocities**: Speed > threshold (impossible for humans: ~5 m/s)
- **Teleportation**: Gap between consecutive detections > expected max distance
- **Path Smoothness**: High-frequency oscillations indicate noise or tracking errors

---

## Behavioral Analysis

### Overview
Detection and classification of normal vs. anomalous behavior through statistical analysis, pattern learning, and real-time rule evaluation.

### Baseline Establishment

#### 1. **Activity Pattern Learning (24-Hour Cycle)**
```
Baseline Model:
{
  "location": "zone_01",
  "hourly_patterns": {
    "00:00-01:00": {"avg_persons": 0.2, "peak_hours": false, "typical_activities": ["stationary"]},
    "09:00-10:00": {"avg_persons": 45, "peak_hours": true, "typical_activities": ["walking", "stationary"]},
    "14:00-15:00": {"avg_persons": 30, "peak_hours": true, "typical_activities": ["walking"]},
    "22:00-23:00": {"avg_persons": 0.5, "peak_hours": false, "typical_activities": ["stationary"]},
    ...
  }
}
```

#### 2. **Spatial Heat Maps**
- Divide monitored area into grid cells
- Track person density over time
- Identify high-traffic zones vs. restricted areas
- Expected occupancy statistics: mean, median, percentiles (p95)

#### 3. **Temporal Patterns**
- Morning rush (7-9 AM): high activity expected
- Lunch hours (12-1 PM): moderate activity
- Afternoon (2-5 PM): variable
- Evening (6-10 PM): declining
- Night (10 PM-6 AM): minimal expected activity

### Anomaly Detection

#### 1. **Spatial Anomalies**
```
Rule: ZONE_BREACH
Condition: Object_detected_in_restricted_zone
    AND confidence > 0.7
Response: Alert Level = HIGH
Action: Immediate notification, detailed tracking

Rule: CROWD_FORMATION
Condition: N_persons_in_zone > threshold
    AND distance_between_persons < 1.0 meter
Response: Alert Level = MEDIUM
Action: Monitor for potential security threat
```

#### 2. **Temporal Anomalies**
```
Rule: OFF_HOURS_ACTIVITY
Condition: Activity detected during expected_low_activity_hours
    AND activity_count > baseline * 2.0
Response: Alert Level = MEDIUM
Action: Log event, notify supervisor

Rule: UNUSUAL_TIME_ACTIVITY
Condition: Person in typically_low_traffic_area
    AND hour NOT IN peak_hours
Response: Alert Level = LOW
Action: Monitor, log for pattern analysis
```

#### 3. **Behavioral Anomalies**

**LOITERING Detection:**
```
Rule: LOITERING
Condition: Person_stationary > THRESHOLD_SECONDS (300s)
    AND velocity < 0.1 m/s
    AND change_in_position < 1.0 meter
Response: Alert Level = MEDIUM
Action: Flag person, increase monitoring frequency
```

**ERRATIC MOVEMENT Detection:**
```
Rule: ERRATIC_MOVEMENT
Condition: abs(acceleration) > threshold (5 m/s²)
    OR direction_changes > N_per_second (2 changes)
Response: Alert Level = MEDIUM-HIGH
Action: Analyze for suspicious behavior
```

**RUNNING/FLEEING Detection:**
```
Rule: HIGH_SPEED_MOVEMENT
Condition: velocity > 3.0 m/s (human running speed)
    AND confidence_score > 0.85
Response: Alert Level = HIGH
Action: Immediate alert, continuous tracking
```

#### 4. **Statistical Methods**

**Z-Score Normalization:**
```
z_score = (value - mean) / standard_deviation
Threshold: |z_score| > 2.5 indicates anomaly (99.4% confidence)

Application:
- Detect unusual activity volumes
- Identify statistically rare events
- Compare against historical baselines
```

**Isolation Forest:**
```
Algorithm: Isolate anomalies in multi-dimensional feature space
Features: [velocity, acceleration, bbox_size, confidence, time_of_day]
Advantage: Handles complex anomaly patterns
Disadvantage: Requires training phase
```

**Local Outlier Factor (LOF):**
```
Measures local density deviation
Identifies objects behaving differently from local neighborhood
Effective for localized anomalies
```

### Feature Extraction

```
Behavior Feature Vector:
{
  "temporal": {
    "hour_of_day": 14,
    "day_of_week": "Tuesday",
    "is_peak_hour": true
  },
  "spatial": {
    "zone_id": "zone_01",
    "x_normalized": 0.45,
    "y_normalized": 0.62,
    "distance_to_boundary": 1.5
  },
  "motion": {
    "velocity": 0.5,
    "acceleration": 0.1,
    "direction": 45.0,
    "speed_normalized": 0.2
  },
  "appearance": {
    "color_histogram": [...],
    "pose_confidence": 0.92,
    "embedding": [...]
  },
  "contextual": {
    "crowd_density": 0.3,
    "nearby_objects": 2,
    "time_in_zone": 30
  }
}
```

---

## Trigger Mechanisms

### Alert Level Classification

```
CRITICAL (Level 5):
- Weapon detection
- Intruder in high-security zone
- Person in danger zone
- Violent behavior detected
Response: Immediate multi-channel alert

HIGH (Level 4):
- Zone breach in restricted area
- High-speed movement in sensitive zone
- Unauthorized access
- Potential security threat
Response: Alert within 5 seconds

MEDIUM (Level 3):
- Loitering in monitored zone
- Crowd formation (>5 people)
- Unusual time activity
- Behavior deviation (2-sigma)
Response: Alert within 30 seconds

LOW (Level 2):
- Off-peak minimal activity
- New person in low-sensitivity zone
- Minor pattern deviation
Response: Log, no immediate alert

INFO (Level 1):
- Normal activity
- Standard detections
Response: Log only
```

### Rule Engine

#### 1. **Zone-Based Rules**
```
ZONE_BREACH:
  if object.class == "person" 
     AND object.location IN restricted_zones 
     AND confidence > 0.7:
    alert_level = HIGH
    send_alert("Unauthorized person in restricted zone")
    start_continuous_tracking(object_id)
    notify_security_team()
```

#### 2. **Absence Detection**
```
ABSENCE_ALERT:
  baseline_activity = get_baseline(zone_id, current_hour)
  current_activity = count_persons_in_zone(zone_id)
  
  if current_activity < baseline_activity * 0.1 
     AND time_since_last_detection > 30 * 60:  # 30 minutes
    alert_level = MEDIUM
    send_alert("Unusual absence in critical zone")
```

#### 3. **Behavior-Based Rules**
```
LOITERING_DETECTION:
  if person.stationary_time > 300  # 5 minutes
     AND person.movement_range < 1.0  # meters
     AND person.velocity < 0.1:
    alert_level = MEDIUM
    send_alert("Loitering detected")
    increase_monitoring_frequency(person_id, 1x per second)
```

```
CROWD_FORMATION:
  crowd_size = count_nearby_persons(threshold=1.5m)
  if crowd_size > 5
     AND avg_distance_between_persons < 1.0:
    alert_level = MEDIUM
    send_alert(f"Crowd formation: {crowd_size} people")
    monitor_for_escalation(crowd_id)
```

#### 4. **Temporal Rules**
```
OFF_HOURS_ALERT:
  if is_off_hours(current_time) 
     AND person_count > 0:
    if person_count > baseline_off_hours * 3:
      alert_level = MEDIUM
      send_alert("Unusual activity during off-hours")
```

#### 5. **Composite Rules (Multi-Condition)**
```
POTENTIAL_THREAT:
  if (HIGH_SPEED_MOVEMENT 
      OR ERRATIC_MOVEMENT) 
     AND (CROWD_NEARBY 
      OR ZONE_BREACH)
     AND confidence > 0.85:
    alert_level = HIGH
    escalate_monitoring()
    notify_all_channels()
```

### Alert Suppression & Deduplication

```
Deduplication Strategy:
- Same alert type within 60 seconds: suppress duplicate
- Similar alerts (different objects): consolidate
- Repeated alerts (same object): escalate level instead of duplicate

Suppression Example:
Alert_1: "Zone breach detected - person_001"
Alert_2: "Zone breach detected - person_001" (within 30s)
Result: Alert_2 suppressed, duration updated for Alert_1
```

---

## Integration and Alerting

### Real-Time Data Processing Pipeline

```
PROCESSING FLOW:
Video Source
    ↓ (Frame extraction @ 30 FPS)
Object Detection (GPU-accelerated)
    ↓ (Detections with confidence scores)
Multi-Object Tracking
    ↓ (Object IDs, trajectories)
Feature Extraction
    ↓ (Motion, appearance, spatial features)
Behavioral Analysis
    ↓ (Anomaly scoring, pattern matching)
Rule Evaluation
    ↓ (Trigger mechanism execution)
Alert Generation
    ↓ (Priority, channel selection)
Database Storage
    ↓ (Event logging, historical analysis)
Notification Service
    ↓ (Email, SMS, Dashboard, API)
    ↓
End Users / Security Systems
```

### Alert Generation System

#### 1. **Alert Structure**
```json
{
  "alert_id": "ALT-2026051814324501",
  "timestamp": "2026-05-18T14:32:45.123Z",
  "alert_level": "HIGH",
  "alert_type": "ZONE_BREACH",
  "description": "Unauthorized person detected in restricted zone",
  "source": {
    "camera_id": "camera_01",
    "zone_id": "zone_executive",
    "location": {"x": 250, "y": 180}
  },
  "object": {
    "object_id": "person_001",
    "class": "person",
    "confidence": 0.94,
    "bbox": [200, 150, 300, 450]
  },
  "context": {
    "baseline_activity": 2,
    "current_activity": 1,
    "crowd_size": 0,
    "related_alerts": []
  },
  "actions_triggered": [
    "database_log",
    "email_notification",
    "dashboard_update",
    "sms_alert"
  ],
  "acknowledged": false,
  "resolution": null
}
```

#### 2. **Multi-Channel Notification**

**Email Notifications:**
```
To: security@company.com
Subject: [HIGH] Zone Breach - Camera 01 at 14:32:45
Body: Unauthorized person detected in executive area
      Image: [snapshot with bounding box]
      Time: 2026-05-18 14:32:45
      Recommended Action: Dispatch to zone
```

**SMS Alerts:**
```
Message: [HIGH] Zone Breach: Camera 01, Executive Area, 14:32:45 UTC
Character limit: 160 chars
Priority: Immediate for HIGH/CRITICAL alerts
```

**Dashboard Real-Time Updates:**
```
WebSocket connection to update security dashboard:
- Live video with annotated detections
- Alert counter and history
- Heat maps of activity
- Tracking visualizations
- System status indicators
```

**API Webhooks:**
```
POST /webhooks/security-alert
{
  "alert_id": "ALT-2026051814324501",
  "event": "zone_breach",
  "severity": "high",
  "timestamp": "2026-05-18T14:32:45.123Z",
  "data": {...}
}

External systems can subscribe to alerts and take automated actions
```

### System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    VIDEO INPUT SOURCES                       │
│  (IP Cameras, USB Cameras, Video Files, Streams)            │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────────────────────────┐
│              FRAME EXTRACTION & PREPROCESSING                │
│  (Resolution, Format, Normalization)                         │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────────────────────────┐
│           OBJECT DETECTION LAYER (GPU-Accelerated)          │
│  (YOLO/Faster R-CNN, Confidence Filtering)                  │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────────────────────────┐
│          MULTI-OBJECT TRACKING LAYER                         │
│  (DeepSORT, Kalman Filtering, ID Management)                │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────────────────────────┐
│           FEATURE EXTRACTION ENGINE                          │
│  (Motion, Appearance, Spatial, Temporal)                    │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────────────────────────┐
│        BEHAVIORAL ANALYSIS & ANOMALY DETECTION              │
│  (Statistical Models, ML Classifiers)                       │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────────────────────────┐
│           RULE ENGINE & TRIGGER SYSTEM                       │
│  (Alert Decision Logic, Prioritization)                     │
└────────────────┬────────────────────────────────────────────┘
                 │
        ┌────────┴────────────────────┐
        ↓                             ↓
┌──────────────────┐        ┌──────────────────┐
│ ALERT GENERATION │        │ DATA PERSISTENCE │
│ (Deduplication,  │        │ (Time-Series DB) │
│  Aggregation)    │        │                  │
└────────┬─────────┘        └──────────┬───────┘
         │                             │
    ┌────┴─────┬──────────────────────┘
    ↓          ↓
┌──────────────────────┐    ┌─────────────────┐
│ NOTIFICATION SERVICE │    │ ANALYTICS ENGINE│
│ (Email, SMS, Web,    │    │ (Reports,       │
│  API, Webhooks)      │    │  Insights)      │
└──────────────────────┘    └─────────────────┘
    │
    ↓
┌──────────────────────┐
│  END USERS / SYSTEMS │
│  (Dashboard, Mobile, │
│   External Systems)  │
└──────────────────────┘
```

### Database Schema

```sql
-- Core Tables
CREATE TABLE cameras (
    camera_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(255),
    location VARCHAR(255),
    fps INT,
    resolution_width INT,
    resolution_height INT,
    status VARCHAR(20)
);

CREATE TABLE zones (
    zone_id VARCHAR(50) PRIMARY KEY,
    camera_id VARCHAR(50),
    name VARCHAR(255),
    zone_type VARCHAR(50),  -- restricted, normal, critical
    is_restricted BOOLEAN,
    coordinates POLYGON,  -- JSON array of points
    FOREIGN KEY (camera_id) REFERENCES cameras(camera_id)
);

CREATE TABLE detections (
    detection_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    timestamp DATETIME NOT NULL,
    camera_id VARCHAR(50),
    frame_id INT,
    class_name VARCHAR(50),
    confidence FLOAT,
    bbox_x1 INT,
    bbox_y1 INT,
    bbox_x2 INT,
    bbox_y2 INT,
    INDEX (timestamp, camera_id)
);

CREATE TABLE tracked_objects (
    object_id VARCHAR(50) PRIMARY KEY,
    class_name VARCHAR(50),
    first_detected DATETIME,
    last_detected DATETIME,
    total_detections INT,
    confidence_avg FLOAT,
    status VARCHAR(20)  -- active, inactive, resolved
);

CREATE TABLE trajectories (
    trajectory_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    object_id VARCHAR(50),
    frame_id INT,
    timestamp DATETIME,
    x INT,
    y INT,
    vx FLOAT,
    vy FLOAT,
    speed FLOAT,
    direction FLOAT,
    FOREIGN KEY (object_id) REFERENCES tracked_objects(object_id),
    INDEX (object_id, timestamp)
);

CREATE TABLE alerts (
    alert_id VARCHAR(50) PRIMARY KEY,
    timestamp DATETIME NOT NULL,
    alert_level VARCHAR(20),
    alert_type VARCHAR(50),
    description TEXT,
    camera_id VARCHAR(50),
    zone_id VARCHAR(50),
    object_id VARCHAR(50),
    confidence FLOAT,
    acknowledged BOOLEAN DEFAULT FALSE,
    acknowledged_by VARCHAR(100),
    acknowledged_at DATETIME,
    resolution VARCHAR(255),
    INDEX (timestamp, alert_level, camera_id)
);

CREATE TABLE alert_history (
    history_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    alert_id VARCHAR(50),
    action VARCHAR(100),
    details TEXT,
    timestamp DATETIME,
    user_id VARCHAR(50),
    FOREIGN KEY (alert_id) REFERENCES alerts(alert_id)
);

CREATE TABLE behavioral_baseline (
    baseline_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    zone_id VARCHAR(50),
    hour_of_day INT,
    day_of_week INT,
    avg_person_count FLOAT,
    max_person_count INT,
    typical_activities TEXT,  -- JSON array
    last_updated DATETIME,
    FOREIGN KEY (zone_id) REFERENCES zones(zone_id)
);

CREATE TABLE events (
    event_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    timestamp DATETIME,
    event_type VARCHAR(100),
    event_data JSON,
    camera_id VARCHAR(50),
    severity VARCHAR(20),
    INDEX (timestamp, event_type)
);
```

### Performance Metrics

```
Key Metrics to Monitor:
1. Detection Accuracy: Precision, Recall, F1-Score
2. Tracking Stability: ID switches, tracking loss rate
3. Latency: Detection → Alert (target: <500ms)
4. False Positive Rate: Target <1% per hour
5. System CPU/GPU: Monitor utilization
6. Database Query Time: Alert retrieval should be <100ms
7. Notification Delivery: <5 seconds to user
```

### Configuration Management

```yaml
# config/system_config.yml

system:
  name: "Detection & Monitoring System"
  version: "1.0.0"
  environment: "production"

detection:
  model: "yolov8"
  confidence_threshold: 0.7
  gpu_acceleration: true
  batch_size: 4
  input_size: [640, 640]

tracking:
  algorithm: "deepsort"
  max_age: 100
  min_hits: 3
  iou_threshold: 0.3

alerts:
  enabled: true
  default_level: "MEDIUM"
  deduplication_window_sec: 60
  escalation_enabled: true

notifications:
  email:
    enabled: true
    smtp_server: "smtp.company.com"
    from: "alerts@company.com"
  sms:
    enabled: true
    provider: "twilio"
  webhook:
    enabled: true
    timeout_sec: 5

zones:
  - zone_id: "zone_01"
    name: "Executive Area"
    type: "restricted"
    alert_level: "HIGH"
  - zone_id: "zone_02"
    name: "Main Lobby"
    type: "normal"
    alert_level: "MEDIUM"
```

---

## Security Considerations

1. **Data Privacy**: Encrypt video streams, mask sensitive areas
2. **Access Control**: Role-based access to alerts and footage
3. **Audit Logging**: Track all system actions and user interactions
4. **Encryption**: TLS for network communication, AES for storage
5. **Authentication**: Multi-factor authentication for admin access
6. **Rate Limiting**: Prevent abuse of alert API endpoints

---

## Deployment Recommendations

- **GPU Servers**: For real-time detection (NVIDIA A100/RTX series)
- **Load Balancing**: Distribute multiple camera streams
- **Redundancy**: Backup systems, failover mechanisms
- **Scalability**: Microservices architecture, containerization (Docker/Kubernetes)
- **Monitoring**: System health checks, performance dashboards

---

## Expected Performance

| Component | Latency | Accuracy | Notes |
|-----------|---------|----------|-------|
| Detection | 30-50ms | 92%+ | GPU-accelerated |
| Tracking | 10-20ms | 95%+ | DeepSORT algorithm |
| Behavioral Analysis | 50-100ms | 85%+ | Real-time ML models |
| Alert Generation | <5ms | 99%+ | Rule engine |
| Notification | 100-500ms | 99%+ | Dependent on channel |
| **Total E2E** | **200-700ms** | **85%+** | Highly configurable |

