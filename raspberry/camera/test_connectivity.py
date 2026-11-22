#!/usr/bin/env python3
"""
Test script for camera connectivity and error handling logic
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from health_check import check_camera_connectivity, check_rtsp_url, ping_host
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_ping():
    """Test ping functionality"""
    print("\n=== Testing Ping ===")
    
    # Test reachable host (usually localhost or router)
    print("\n1. Testing localhost (should succeed):")
    result = ping_host('127.0.0.1', timeout=1)
    print(f"   Result: {result}")
    
    # Test unreachable IP (commonly reserved)
    print("\n2. Testing unreachable IP 192.0.2.1 (should fail):")
    result = ping_host('192.0.2.1', timeout=1)
    print(f"   Result: {result}")

def test_rtsp_check():
    """Test RTSP URL check"""
    print("\n=== Testing RTSP URL Check ===")
    
    # Test invalid RTSP URL
    print("\n1. Testing invalid RTSP URL (should fail):")
    is_ok, error = check_rtsp_url('rtsp://192.0.2.1/invalid', timeout=2)
    print(f"   Connected: {is_ok}")
    print(f"   Error: {error[:100]}...")
    
def test_camera_connectivity():
    """Test camera connectivity check"""
    print("\n=== Testing Camera Connectivity ===")
    
    # Test with unreachable IP
    print("\n1. Testing unreachable camera (192.0.2.1):")
    is_connected, msg = check_camera_connectivity('192.0.2.1')
    print(f"   Connected: {is_connected}")
    print(f"   Status: {msg[:100]}...")

def main():
    """Run all tests"""
    print("=" * 60)
    print("CAMERA CONNECTIVITY & ERROR HANDLING TEST")
    print("=" * 60)
    
    try:
        test_ping()
        test_rtsp_check()
        test_camera_connectivity()
        
        print("\n" + "=" * 60)
        print("Tests completed!")
        print("=" * 60)
        
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
