#!/usr/bin/env python3
"""
Targeting Stream Processor
Processes RTSP stream from camera to detect scoring table target and bullet holes
Streams processed video with annotations over HTTP MJPEG
"""

import cv2
import threading
import logging
import math
import time
from typing import Optional, Tuple
import numpy as np
from os import getenv
from . import TargetDetector, TargetCenter, HitChangeDetector, HitTracker, draw_target_and_hits

logger = logging.getLogger(__name__)


class TargetingStreamProcessor:
    """Processes video stream to detect and annotate target"""
    
    def __init__(self, rtsp_url: str, hit_highlight_duration: float = 7.0,
                 highlight_color: Tuple[int, int, int] = (0, 0, 255)):
        """
        Args:
            rtsp_url: RTSP stream URL
            hit_highlight_duration: How long to highlight new hits in seconds
            highlight_color: BGR color for new hits highlight (default: red)
        """
        self.rtsp_url = rtsp_url
        self.hit_highlight_duration = hit_highlight_duration
        self.highlight_color = highlight_color
        
        self.detector = TargetDetector()
        self.change_detector = HitChangeDetector()
        self.tracker = HitTracker(hit_highlight_duration)
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        self.current_frame: Optional[np.ndarray] = None
        self.frame_lock = threading.Lock()
        
        self.frame_count = 0
        self.stats = {
            'frames_processed': 0,
            'targets_detected': 0,
            'holes_detected': 0,
            'new_hits': 0
        }
    
    def start(self) -> bool:
        """Start processing stream"""
        if self.running:
            logger.warning("Stream processor already running")
            return False
        
        self.change_detector = HitChangeDetector()
        self.tracker = HitTracker(self.hit_highlight_duration)
        self.running = True
        self.thread = threading.Thread(target=self._process_stream, daemon=True)
        self.thread.start()
        logger.info(f"Started targeting stream processor: {self.rtsp_url}")
        return True
    
    def stop(self):
        """Stop processing"""
        self.running = False
        if self.cap:
            self.cap.release()
        
        if self.thread:
            self.thread.join(timeout=5)
        
        logger.info("Stopped targeting stream processor")
    
    def _process_stream(self):
        """Main stream processing loop"""
        try:
            self.cap = self._open_capture()
            if self.cap is None:
                logger.error(f"Failed to open RTSP stream: {self.rtsp_url}")
                self.running = False
                return

            while self.running:
                if self.cap is None:
                    self.cap = self._open_capture()
                    if self.cap is None:
                        logger.warning("Failed to reconnect to RTSP stream")
                        time.sleep(1)
                        continue

                ret, frame = self.cap.read()
                
                if not ret or frame is None:
                    logger.warning("Failed to read frame; reconnecting to RTSP stream")
                    self.cap.release()
                    self.cap = None
                    time.sleep(1)
                    continue

                # Detect target
                target = self.detector.detect_target(frame)
                holes = []
                new_hits = []
                
                if target:
                    self.stats['targets_detected'] += 1
                    holes = self.change_detector.update(frame, target)
                    self.stats['holes_detected'] += len(holes)
                    new_hits = self.tracker.record_hits(holes)
                    self.stats['new_hits'] += len(new_hits)
                else:
                    self.change_detector.reset_pending()
                
                # Get holes to highlight
                highlighted = self.tracker.get_highlighted_holes()
                
                # Draw annotations
                annotated = draw_target_and_hits(
                    frame, target, holes,
                    highlighted_holes=highlighted,
                    draw_target=False,
                    highlight_color=self.highlight_color
                )
                annotated = self.apply_zoom(annotated, target)
                
                # Add stats overlay
                annotated = self._draw_stats(annotated, target, len(new_hits))
                
                # Update current frame
                with self.frame_lock:
                    self.current_frame = annotated
                
                self.stats['frames_processed'] += 1
                
        except Exception as e:
            logger.error(f"Error in stream processing: {e}", exc_info=True)
        finally:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.running = False

    def _open_capture(self) -> Optional[cv2.VideoCapture]:
        """Open an RTSP capture and configure it for low-latency streaming."""
        capture = cv2.VideoCapture(self.rtsp_url)
        if not capture.isOpened():
            capture.release()
            return None

        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        logger.info("RTSP stream opened successfully")
        return capture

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

    def _draw_stats(self, frame: np.ndarray, target, new_hit_count: int) -> np.ndarray:
        """Draw statistics on frame"""
        h, w = frame.shape[:2]
        
        # Semi-transparent background for stats
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (300, 110), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
        
        # Text
        y = 30
        color = (0, 255, 0)
        cv2.putText(frame, f"Target: {'DETECTED' if target else 'NOT FOUND'}",
                   (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        y += 25
        cv2.putText(frame, f"Total Hits: {self.stats['new_hits']}",
                   (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        y += 25
        if new_hit_count > 0:
            color = (0, 0, 255)
        cv2.putText(frame, f"New Hits: {new_hit_count}",
                   (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        return frame
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Get current annotated frame"""
        with self.frame_lock:
            return self.current_frame.copy() if self.current_frame is not None else None
    
    def is_running(self) -> bool:
        """Check if processor is running"""
        return self.running
    
    def get_stats(self) -> dict:
        """Get processing statistics"""
        return self.stats.copy()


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
