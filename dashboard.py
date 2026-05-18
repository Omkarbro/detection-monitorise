"""
Web Dashboard for Detection & Monitoring System
Simple HTML/CSS/JS dashboard for visualization
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template_string
from flask_cors import CORS
import json

app = Flask(__name__)
CORS(app)

# HTML Dashboard Template
DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Detection & Monitoring System Dashboard</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: #333;
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        header {
            background: rgba(255,255,255,0.95);
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 30px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        
        h1 {
            color: #1e3c72;
            font-size: 28px;
            margin-bottom: 10px;
        }
        
        .status-badge {
            display: inline-block;
            padding: 8px 16px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 14px;
        }
        
        .status-badge.operational {
            background: #4CAF50;
            color: white;
        }
        
        .status-badge.warning {
            background: #ff9800;
            color: white;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: white;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            border-left: 5px solid #2a5298;
        }
        
        .stat-card h3 {
            color: #666;
            font-size: 14px;
            font-weight: 600;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .stat-value {
            font-size: 32px;
            font-weight: bold;
            color: #1e3c72;
            margin-bottom: 5px;
        }
        
        .stat-change {
            font-size: 12px;
            color: #999;
        }
        
        .alerts-section {
            background: white;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            margin-bottom: 30px;
        }
        
        .alerts-section h2 {
            color: #1e3c72;
            margin-bottom: 20px;
            font-size: 20px;
        }
        
        .alert-item {
            padding: 15px;
            margin-bottom: 10px;
            border-left: 4px solid #ff9800;
            background: #fff9f5;
            border-radius: 5px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .alert-item.critical {
            border-left-color: #f44336;
            background: #ffebee;
        }
        
        .alert-item.high {
            border-left-color: #ff9800;
        }
        
        .alert-info {
            flex: 1;
        }
        
        .alert-type {
            font-weight: bold;
            color: #1e3c72;
            margin-bottom: 5px;
        }
        
        .alert-time {
            font-size: 12px;
            color: #999;
        }
        
        .config-section {
            background: white;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        
        .config-section h2 {
            color: #1e3c72;
            margin-bottom: 20px;
            font-size: 20px;
        }
        
        .config-item {
            padding: 10px;
            margin-bottom: 8px;
            background: #f5f5f5;
            border-radius: 5px;
            display: grid;
            grid-template-columns: 200px 1fr;
            gap: 20px;
        }
        
        .config-label {
            font-weight: 600;
            color: #1e3c72;
        }
        
        .config-value {
            color: #666;
        }
        
        footer {
            text-align: center;
            color: white;
            margin-top: 40px;
            padding: 20px;
            background: rgba(0,0,0,0.2);
            border-radius: 10px;
        }
        
        .refresh-btn {
            background: #2a5298;
            color: white;
            padding: 10px 20px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 14px;
            margin: 10px 5px;
            transition: background 0.3s;
        }
        
        .refresh-btn:hover {
            background: #1e3c72;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🎥 Detection & Monitoring System</h1>
            <div>
                <span class="status-badge operational" id="status-badge">● OPERATIONAL</span>
                <button class="refresh-btn" onclick="refreshDashboard()">🔄 Refresh</button>
            </div>
        </header>
        
        <div class="stats-grid">
            <div class="stat-card">
                <h3>Frames Processed</h3>
                <div class="stat-value" id="frames-processed">0</div>
                <div class="stat-change">Last update: <span id="last-update">--:--</span></div>
            </div>
            
            <div class="stat-card">
                <h3>Objects Detected</h3>
                <div class="stat-value" id="objects-detected">0</div>
                <div class="stat-change">Total in session</div>
            </div>
            
            <div class="stat-card">
                <h3>Alerts Generated</h3>
                <div class="stat-value" id="alerts-generated">0</div>
                <div class="stat-change">Active alerts</div>
            </div>
            
            <div class="stat-card">
                <h3>System Uptime</h3>
                <div class="stat-value" id="system-uptime">Active</div>
                <div class="stat-change" id="system-time">--:--:--</div>
            </div>
        </div>
        
        <div class="alerts-section">
            <h2>Recent Alerts</h2>
            <div id="alerts-container">
                <div style="text-align: center; color: #999;">No recent alerts</div>
            </div>
        </div>
        
        <div class="config-section">
            <h2>System Configuration</h2>
            <div class="config-item">
                <div class="config-label">Detection Model</div>
                <div class="config-value" id="config-model">--</div>
            </div>
            <div class="config-item">
                <div class="config-label">Tracking Algorithm</div>
                <div class="config-value" id="config-tracking">--</div>
            </div>
            <div class="config-item">
                <div class="config-label">Database Type</div>
                <div class="config-value" id="config-database">--</div>
            </div>
            <div class="config-item">
                <div class="config-label">Confidence Threshold</div>
                <div class="config-value" id="config-threshold">--</div>
            </div>
        </div>
        
        <footer>
            <p>Detection & Monitoring System v1.0.0</p>
            <p>Real-time surveillance with advanced analytics</p>
        </footer>
    </div>
    
    <script>
        function updateDashboard() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    // Update stats
                    document.getElementById('frames-processed').textContent = 
                        data.stats.frames_processed;
                    document.getElementById('objects-detected').textContent = 
                        data.stats.objects_detected;
                    document.getElementById('alerts-generated').textContent = 
                        data.stats.alerts_generated;
                    
                    // Update timestamp
                    const time = new Date().toLocaleTimeString();
                    document.getElementById('last-update').textContent = time;
                    
                    // Update config
                    document.getElementById('config-model').textContent = 
                        data.config.detection.model;
                    document.getElementById('config-tracking').textContent = 
                        data.config.tracking.algorithm;
                    document.getElementById('config-database').textContent = 
                        data.config.database.type;
                    document.getElementById('config-threshold').textContent = 
                        data.config.detection.confidence_threshold;
                })
                .catch(error => console.error('Error:', error));
        }
        
        function refreshDashboard() {
            updateDashboard();
        }
        
        // Initial update
        updateDashboard();
        
        // Auto-refresh every 2 seconds
        setInterval(updateDashboard, 2000);
    </script>
</body>
</html>
"""


@app.route('/')
def dashboard():
    """Render the dashboard"""
    return render_template_string(DASHBOARD_HTML)


@app.route('/api/status')
def get_status():
    """Get system status for dashboard"""
    # This would connect to the actual system
    return {
        "status": "operational",
        "stats": {
            "frames_processed": 0,
            "objects_detected": 0,
            "alerts_generated": 0
        },
        "config": {
            "detection": {"model": "yolov8", "confidence_threshold": 0.5},
            "tracking": {"algorithm": "deepsort"},
            "database": {"type": "sqlite"}
        }
    }


if __name__ == '__main__':
    print("=" * 60)
    print("Detection & Monitoring System - Web Dashboard")
    print("=" * 60)
    print("Dashboard available at: http://localhost:8000")
    print("=" * 60)
    app.run(host='0.0.0.0', port=8000, debug=False)
