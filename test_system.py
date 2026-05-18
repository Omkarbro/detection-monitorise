"""
Comprehensive Test Script for Detection & Monitoring System
Tests all major components and simulates real-world scenarios
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from src.main_system import DetectionMonitoringSystem
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_dummy_frame(width=640, height=480):
    """Generate a dummy video frame"""
    return np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)


def test_system_initialization():
    """Test 1: System Initialization"""
    logger.info("=" * 60)
    logger.info("TEST 1: System Initialization")
    logger.info("=" * 60)
    
    system = DetectionMonitoringSystem()
    status = system.get_system_status()
    
    assert status["status"] == "operational", "System should be operational"
    assert status["stats"]["frames_processed"] == 0, "No frames processed yet"
    logger.info("✓ System initialized successfully")
    
    return system


def test_frame_processing(system, num_frames=5):
    """Test 2: Frame Processing Pipeline"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: Frame Processing Pipeline")
    logger.info("=" * 60)
    
    for i in range(num_frames):
        frame = generate_dummy_frame()
        result = system.process_frame(
            frame=frame,
            camera_id="test_camera_01",
            frame_id=i,
            zone_id="zone_entrance"
        )
        
        logger.info(f"Frame {i}: Detections={len(result['detections'])}, "
                   f"Tracked={len(result['tracked_objects'])}, "
                   f"Alerts={len(result['alerts'])}")
    
    status = system.get_system_status()
    logger.info(f"✓ Processed {num_frames} frames")
    logger.info(f"  Total frames: {status['stats']['frames_processed']}")


def test_alert_generation(system):
    """Test 3: Alert Generation"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 3: Alert Generation")
    logger.info("=" * 60)
    
    recent_alerts = system.get_recent_alerts(hours=1)
    logger.info(f"✓ Retrieved {len(recent_alerts)} recent alerts")
    
    status = system.get_system_status()
    logger.info(f"  Alerts generated: {status['stats']['alerts_generated']}")


def test_system_status(system):
    """Test 4: System Status & Configuration"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 4: System Status & Configuration")
    logger.info("=" * 60)
    
    status = system.get_system_status()
    logger.info(f"✓ System Status: {status['status']}")
    logger.info(f"✓ Detection Model: {status['config']['detection']['model']}")
    logger.info(f"✓ Tracking Algorithm: {status['config']['tracking']['algorithm']}")
    logger.info(f"✓ Alert Rules: {len(system.rule_engine.rules)} rules loaded")
    logger.info(f"✓ Notifications: Email={system.notification_service.channels.get('email', {}).get('enabled')}")


def test_performance(system, num_frames=100):
    """Test 5: Performance Benchmarking"""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 5: Performance Benchmarking")
    logger.info("=" * 60)
    
    import time
    start_time = time.time()
    
    for i in range(num_frames):
        frame = generate_dummy_frame()
        system.process_frame(frame, "test_camera_01", i, "zone_1")
    
    elapsed = time.time() - start_time
    fps = num_frames / elapsed
    
    logger.info(f"✓ Processed {num_frames} frames in {elapsed:.2f} seconds")
    logger.info(f"✓ Average FPS: {fps:.2f}")


def main():
    """Run all tests"""
    logger.info("\n")
    logger.info("╔" + "=" * 58 + "╗")
    logger.info("║ Detection & Monitoring System - Test Suite               ║")
    logger.info("╚" + "=" * 58 + "╝")
    
    try:
        # Test 1: Initialization
        system = test_system_initialization()
        
        # Test 2: Frame Processing
        test_frame_processing(system, num_frames=5)
        
        # Test 3: Alert Generation
        test_alert_generation(system)
        
        # Test 4: System Status
        test_system_status(system)
        
        # Test 5: Performance
        test_performance(system, num_frames=50)
        
        # Final Status
        status = system.get_system_status()
        logger.info("\n" + "=" * 60)
        logger.info("FINAL SYSTEM STATUS")
        logger.info("=" * 60)
        logger.info(f"Status: {status['status']}")
        logger.info(f"Frames Processed: {status['stats']['frames_processed']}")
        logger.info(f"Objects Detected: {status['stats']['objects_detected']}")
        logger.info(f"Alerts Generated: {status['stats']['alerts_generated']}")
        
        # Cleanup
        system.shutdown()
        
        logger.info("\n" + "=" * 60)
        logger.info("✓ ALL TESTS PASSED")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"✗ Test failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
