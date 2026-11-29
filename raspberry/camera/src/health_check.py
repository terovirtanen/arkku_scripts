#!/usr/bin/env python3
"""
Camera health check utilities
Verifies that the camera is reachable and responding
"""

import subprocess
import logging
from typing import Tuple

logger = logging.getLogger(__name__)


def ping_host(host: str, timeout: int = 2) -> bool:
    """
    Check if host is reachable via ping
    
    Args:
        host: IP address or hostname
        timeout: Ping timeout in seconds
        
    Returns:
        True if host responds to ping, False otherwise
    """
    try:
        import platform
        system = platform.system().lower()
        if system == 'windows':
            cmd = ['ping', '-n', '1', '-w', str(timeout * 1000), host]
        elif system == 'darwin':
            cmd = ['ping', '-c', '1', '-W', str(timeout * 1000), host]
        else:
            cmd = ['ping', '-c', '1', '-W', str(timeout), host]

        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=timeout + 1
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
        logger.debug(f"Ping failed for {host}: {e}")
        return False


def check_rtsp_url(rtsp_url: str, timeout: int = 5) -> Tuple[bool, str]:
    """
    Check if RTSP URL is accessible using ffprobe
    
    Args:
        rtsp_url: RTSP URL to check (e.g., rtsp://192.168.1.100/live/ch0)
        timeout: ffprobe timeout in seconds
        
    Returns:
        Tuple of (is_accessible, error_message)
        is_accessible: True if URL is accessible
        error_message: Description of any error
    """
    try:
        result = subprocess.run(
            [
                'ffprobe',
                '-v', 'quiet',
                '-show_entries', 'format',
                '-timeout', f'{timeout * 1000000}',
                rtsp_url
            ],
            capture_output=True,
            timeout=timeout + 2,
            text=True
        )
        
        if result.returncode == 0:
            logger.info(f"RTSP URL is accessible: {rtsp_url}")
            return True, ""
        else:
            error = result.stderr.strip() if result.stderr else "Unknown error"
            logger.warning(f"RTSP URL check failed: {error}")
            return False, error
            
    except FileNotFoundError:
        return False, "ffprobe not found. Install FFmpeg: sudo apt-get install ffmpeg"
    except subprocess.TimeoutExpired:
        return False, f"RTSP connection timed out (>{timeout}s). Camera may be offline or unreachable."
    except Exception as e:
        return False, str(e)


def check_camera_connectivity(ip: str, rtsp_url: str = None) -> Tuple[bool, str]:
    """
    Comprehensive camera connectivity check
    
    Args:
        ip: Camera IP address
        rtsp_url: Full RTSP URL (optional, for detailed check)
        
    Returns:
        Tuple of (is_connected, status_message)
    """
    logger.info(f"Checking camera connectivity for {ip}...")
    
    # First, try ping
    if not ping_host(ip):
        msg = f"Camera {ip} is not responding to ping. Possible causes:\n" \
              f"  - Camera is offline or powered down\n" \
              f"  - IP address is incorrect\n" \
              f"  - Camera is on different network\n" \
              f"  - Firewall blocking ping"
        logger.warning(msg)
        return False, msg
    
    logger.info(f"Camera {ip} is reachable via ping")
    
    # If RTSP URL provided, do detailed check
    if rtsp_url:
        is_ok, error = check_rtsp_url(rtsp_url, timeout=5)
        if is_ok:
            msg = f"Camera {ip} is online and RTSP stream is accessible"
            logger.info(msg)
            return True, msg
        else:
            msg = f"Camera {ip} is reachable but RTSP stream check failed:\n  {error}"
            logger.warning(msg)
            return False, msg
    
    return True, f"Camera {ip} is reachable via ping"
