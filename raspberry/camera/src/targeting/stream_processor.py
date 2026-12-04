#!/usr/bin/env python3
"""
Targeting Stream Processor
Processes the camera RTSP stream to detect and automatically zoom in on the target.
Streams the zoomed video over HTTP MJPEG.
"""

import cv2
import threading
import logging
import math
import time
from typing import Optional, Tuple
import numpy as np
from . import TargetDetector, TargetCenter

logger = logging.getLogger(__name__)

IDLE_CHECK_INTERVAL_SECONDS = 30
RECONNECT_WINDOW_SECONDS = 60
RECONNECT_INTERVAL_SECONDS = 1


class TargetingStreamProcessor:
    """Processes video frames to detect and automatically zoom in on the target."""
    
    def __init__(self, rtsp_url: str):
        """
        Args:
            rtsp_url: RTSP stream URL
        """
        self.rtsp_url = rtsp_url
        
        self.detector = TargetDetector()
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.running = False
        self.state = 'stopped'
        self.current_target_detected = False
        self.stop_event = threading.Event()
        self.thread: Optional[threading.Thread] = None
        
        self.current_frame: Optional[np.ndarray] = None
        self.frame_lock = threading.Lock()
        
        self.frame_count = 0
        self.stats = {
            'frames_processed': 0,
            'targets_detected': 0
        }
    
    def start(self) -> bool:
        """Start processing stream"""
        if self.running:
            logger.warning("Stream processor already running")
            return False
        
        self.stop_event.clear()
        self.state = 'idle'
        self.current_target_detected = False
        with self.frame_lock:
            self.current_frame = None
        self.running = True
        self.thread = threading.Thread(target=self._process_stream, daemon=True)
        self.thread.start()
        logger.info(f"Started targeting stream processor: {self.rtsp_url}")
        return True
    
    def stop(self):
        """Stop processing"""
        self.running = False
        self.stop_event.set()
        if self.cap:
            self.cap.release()
        
        if self.thread:
            self.thread.join(timeout=5)
        
        logger.info("Stopped targeting stream processor")
    
    def _process_stream(self):
        """Monitor camera availability and process frames while connected."""
        try:
            reconnecting = False
            while self.running:
                if reconnecting:
                    connection = self._connect_for(RECONNECT_WINDOW_SECONDS)
                    reconnecting = False
                    if connection is None:
                        if not self.running:
                            break
                        self.state = 'idle'
                        self._clear_frame()
                        if not self._wait(IDLE_CHECK_INTERVAL_SECONDS):
                            break
                        continue
                else:
                    self.state = 'idle'
                    connection = self._open_capture()
                    if connection is None:
                        self._clear_frame()
                        if not self._wait(IDLE_CHECK_INTERVAL_SECONDS):
                            break
                        continue

                if not self.running:
                    connection[0].release()
                    break

                self.cap, frame = connection
                self.state = 'streaming'
                disconnected = self._process_connection(frame)
                if not disconnected:
                    break

                if self.cap:
                    self.cap.release()
                    self.cap = None
                self._clear_frame()
                self.state = 'reconnecting'
                reconnecting = True
        except Exception as e:
            logger.error(f"Error in stream processing: {e}", exc_info=True)
        finally:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.running = False
            self.current_target_detected = False
            self.state = 'stopped'

    def _open_capture(self) -> Optional[Tuple[cv2.VideoCapture, np.ndarray]]:
        """Open the stream and verify it by reading its first frame."""
        capture = cv2.VideoCapture(self.rtsp_url)
        if not capture.isOpened():
            capture.release()
            return None

        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        ret, frame = capture.read()
        if not ret or frame is None:
            capture.release()
            return None

        logger.info("RTSP stream opened successfully")
        return capture, frame

    def _connect_for(self, duration: float) -> Optional[Tuple[cv2.VideoCapture, np.ndarray]]:
        """Retry opening the camera until the reconnection window expires."""
        deadline = time.monotonic() + duration
        while self.running:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not self._wait(
                    min(RECONNECT_INTERVAL_SECONDS, remaining)):
                return None

            if time.monotonic() >= deadline:
                return None

            connection = self._open_capture()
            if connection is not None:
                if time.monotonic() < deadline:
                    return connection
                connection[0].release()
                return None
        return None

    def _wait(self, seconds: float) -> bool:
        """Wait interruptibly, returning whether processing should continue."""
        return self.running and not self.stop_event.wait(seconds)

    def _process_connection(self, frame: np.ndarray) -> bool:
        """Process frames until the camera disconnects; return True on disconnect."""
        self._process_frame(frame)
        while self.running:
            if self.cap is None:
                return False
            ret, frame = self.cap.read()
            if not ret or frame is None:
                logger.warning("Failed to read frame; reconnecting to RTSP stream")
                return True
            self._process_frame(frame)
        return False

    def _process_frame(self, frame: np.ndarray) -> None:
        target = self.detector.detect_target(frame)
        self.current_target_detected = target is not None
        if target:
            self.stats['targets_detected'] += 1

        zoomed = self.apply_zoom(frame, target)
        with self.frame_lock:
            self.current_frame = zoomed

        self.stats['frames_processed'] += 1

    def _clear_frame(self) -> None:
        with self.frame_lock:
            self.current_frame = None
        self.current_target_detected = False

    def apply_zoom(self, frame: np.ndarray, target: Optional[TargetCenter]) -> np.ndarray:
        """Zoom towards the target while keeping the scoring rings visible."""
        if target is None or target.radius <= 0:
            return frame

        height, width = frame.shape[:2]
        # On an air pistol target, the outer scoring ring is about 2.6 times
        # the radius of the black center detected by TargetDetector.
        target_diameter = 2 * target.radius * 2.6
        zoom_factor = min(3.0, max(1.0, 0.85 * min(width, height) / target_diameter))
        if zoom_factor <= 1.0:
            return frame

        crop_width = min(width, math.ceil(width / zoom_factor))
        crop_height = min(height, math.ceil(height / zoom_factor))
        x1 = max(0, min(width - crop_width, round(target.x - crop_width / 2)))
        y1 = max(0, min(height - crop_height, round(target.y - crop_height / 2)))
        cropped = frame[y1:y1 + crop_height, x1:x1 + crop_width]
        return cv2.resize(cropped, (width, height), interpolation=cv2.INTER_LINEAR)

    def get_frame(self) -> Optional[np.ndarray]:
        """Get the current zoomed frame."""
        with self.frame_lock:
            return self.current_frame.copy() if self.current_frame is not None else None
    
    def is_running(self) -> bool:
        """Check if the camera monitor thread is running."""
        return self.running
    
    def is_streaming(self) -> bool:
        """Check if camera frames are currently being processed."""
        return self.state == 'streaming'

    def get_stats(self) -> dict:
        """Get processing statistics"""
        stats = self.stats.copy()
        stats['state'] = self.state
        stats['target_detected'] = self.current_target_detected
        return stats


def encode_frame_for_mjpeg(frame: np.ndarray, quality: int = 80) -> bytes:
    """
    Encode frame as JPEG for MJPEG streaming
    
    Args:
        frame: OpenCV frame
        quality: JPEG quality (0-100)
        
    Returns:
        JPEG encoded bytes
    """
    success, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if success:
        return buffer.tobytes()
    return b''


def mjpeg_generator(processor: TargetingStreamProcessor):
    """
    Generator for MJPEG streaming
    
    Args:
        processor: TargetingStreamProcessor instance
        
    Yields:
        MJPEG frame data
    """
    while processor.is_running():
        frame = processor.get_frame()
        
        if frame is None:
            time.sleep(0.05)
            continue
        
        # Resize if needed (optional, for bandwidth)
        h, w = frame.shape[:2]
        if w > 1280:
            scale = 1280 / w
            frame = cv2.resize(frame, (1280, int(h * scale)))
        
        # Encode as JPEG
        jpeg_data = encode_frame_for_mjpeg(frame, quality=85)
        
        # MJPEG format
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n'
               b'Content-Length: ' + str(len(jpeg_data)).encode() + b'\r\n\r\n'
               + jpeg_data + b'\r\n')
