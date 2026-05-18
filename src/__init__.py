"""
Detection & Monitoring System Package
"""

__version__ = "1.0.0"
__author__ = "Security Systems Team"
__description__ = "Comprehensive detection and monitoring framework with object detection, tracking, and behavioral analysis"

# Core modules
from .main_system import DetectionMonitoringSystem

__all__ = [
    "DetectionMonitoringSystem",
    "__version__",
    "__author__"
]
