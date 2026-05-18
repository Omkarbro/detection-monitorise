"""
REST API for Detection & Monitoring System
Provides endpoints for monitoring, alerts, and system control
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify, request
from flask_cors import CORS
from src.main_system import DetectionMonitoringSystem
import logging
from datetime import datetime

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize system
system = DetectionMonitoringSystem()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==================== Health & Status Endpoints ====================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    })


@app.route('/api/status', methods=['GET'])
def get_status():
    """Get system status"""
    status = system.get_system_status()
    return jsonify(status)


@app.route('/api/config', methods=['GET'])
def get_config():
    """Get system configuration"""
    return jsonify(system.config)


# ==================== Alert Endpoints ====================

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get recent alerts"""
    hours = request.args.get('hours', 1, type=int)
    alerts = system.get_recent_alerts(hours=hours)
    return jsonify({
        "count": len(alerts),
        "alerts": alerts
    })


@app.route('/api/alerts/<alert_id>/acknowledge', methods=['POST'])
def acknowledge_alert(alert_id):
    """Acknowledge an alert"""
    user_id = request.json.get('user_id')
    success = system.acknowledge_alert(alert_id, user_id)
    return jsonify({
        "success": success,
        "alert_id": alert_id
    })


# ==================== Stats Endpoints ====================

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get system statistics"""
    status = system.get_system_status()
    return jsonify(status['stats'])


@app.route('/api/rules', methods=['GET'])
def get_rules():
    """Get alert rules"""
    rules = []
    for rule_name, rule in system.rule_engine.rules.items():
        rules.append({
            "name": rule_name,
            "description": rule.get("description", ""),
            "conditions": rule.get("conditions", {})
        })
    return jsonify({
        "count": len(rules),
        "rules": rules
    })


# ==================== System Control Endpoints ====================

@app.route('/api/system/shutdown', methods=['POST'])
def shutdown_system():
    """Shutdown the system"""
    system.shutdown()
    return jsonify({
        "message": "System shutdown initiated",
        "timestamp": datetime.utcnow().isoformat()
    })


# ==================== Error Handlers ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


def main():
    """Run the REST API server"""
    logger.info("=" * 60)
    logger.info("Detection & Monitoring System - REST API")
    logger.info("=" * 60)
    logger.info("Server starting on http://localhost:5000")
    logger.info("API Documentation:")
    logger.info("  GET  /api/health        - Health check")
    logger.info("  GET  /api/status        - System status")
    logger.info("  GET  /api/config        - System configuration")
    logger.info("  GET  /api/stats         - System statistics")
    logger.info("  GET  /api/alerts        - Get recent alerts")
    logger.info("  POST /api/alerts/<id>/acknowledge - Acknowledge alert")
    logger.info("  GET  /api/rules         - Get alert rules")
    logger.info("  POST /api/system/shutdown - Shutdown system")
    logger.info("=" * 60)
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    except KeyboardInterrupt:
        logger.info("API server stopped")
        system.shutdown()


if __name__ == '__main__':
    main()
