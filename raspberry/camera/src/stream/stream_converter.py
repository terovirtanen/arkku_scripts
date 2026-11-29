#!/usr/bin/env python3
"""
RTSP to HLS/MJPEG Converter for Shelly Camera
Converts RTSP stream to formats compatible with HTML5 video tag
"""

import threading
import subprocess
import os
import logging
from collections import deque
from pathlib import Path
from time import sleep

import cv2

logger = logging.getLogger(__name__)


class RTSPStreamConverter:
    """Converts RTSP stream to HLS format using FFmpeg"""
    
    def __init__(self, rtsp_url, output_dir='./hls_stream', playlist_file='stream.m3u8'):
        self.rtsp_url = rtsp_url
        self.output_dir = Path(output_dir)
        self.playlist_file = playlist_file
        self.output_path = self.output_dir / playlist_file
        self.process = None
        self.running = False
        self.thread = None
        self.last_error = None
        self.recent_logs = deque(maxlen=20)
        
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def start(self):
        """Start RTSP to HLS conversion"""
        if self.running:
            logger.warning("Stream converter already running")
            return False

        # Clean up stale playlist/segments before starting
        self.last_error = None
        self.recent_logs.clear()
        for pattern in (self.playlist_file, '*.ts'):
            for old_file in self.output_dir.glob(pattern):
                try:
                    old_file.unlink()
                except OSError:
                    pass
        
        self.running = True
        self.thread = threading.Thread(target=self._run_ffmpeg, daemon=True)
        self.thread.start()
        logger.info(f"Started RTSP stream conversion: {self.rtsp_url}")
        return True
    
    def stop(self):
        """Stop RTSP stream conversion"""
        if not self.running:
            return
        
        self.running = False
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
        
        logger.info("Stopped RTSP stream conversion")
    
    def _run_ffmpeg(self):
        """Run FFmpeg process"""
        cmd = [
            'ffmpeg',
            '-hide_banner',
            '-loglevel', 'warning',
            '-fflags', '+nobuffer',
            '-analyzeduration', '1000000',
            '-probesize', '1000000',
            '-rtsp_transport', 'tcp',
            '-i', self.rtsp_url,
            '-map', '0:v:0',
            '-c:v', 'copy',
            '-an',
            '-hls_time', '1',
            '-hls_list_size', '5',
            '-hls_flags', 'delete_segments',
            '-start_number', '0',
            str(self.output_path)
        ]
        
        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            for line in self.process.stderr:
                msg = line.strip()
                if msg:
                    self.recent_logs.append(msg)
                    logger.warning(f"FFmpeg: {msg}")
            
            returncode = self.process.wait()
            if returncode not in (0, None) and self.running:
                self.last_error = '\n'.join(self.recent_logs) or f"FFmpeg exited with code {returncode}"
                logger.error(f"FFmpeg failed: {self.last_error}")
        
        except FileNotFoundError:
            self.last_error = "FFmpeg not found. Install with: sudo apt-get install ffmpeg"
            logger.error(self.last_error)
        except Exception as e:
            self.last_error = str(e)
            logger.error(f"Error running FFmpeg: {e}")
        finally:
            self.running = False
    
    def is_running(self):
        """Check if converter is running"""
        return self.running and (self.process is None or self.process.poll() is None)
    
    def get_playlist_path(self):
        """Get path to HLS playlist"""
        return str(self.output_path)
    
    def get_playlist_url(self):
        """Get URL to HLS playlist"""
        return f"/hls_stream/{self.playlist_file}"


class MJPEGStreamConverter:
    """Converts RTSP stream to MJPEG served via Flask"""
    
    def __init__(self, rtsp_url, port=8001):
        self.rtsp_url = rtsp_url
        self.port = port
        self.cap = None
        self.running = False
        self.thread = None
        self.current_frame = None
        self.frame_lock = threading.Lock()
        self.last_error = None
    
    def start(self):
        """Start RTSP to MJPEG conversion"""
        if self.running:
            logger.warning("MJPEG converter already running")
            return False
        
        self.last_error = None
        self.current_frame = None
        self.running = True
        self.thread = threading.Thread(target=self._capture_frames, daemon=True)
        self.thread.start()
        logger.info("Started MJPEG stream converter")
        return True
    
    def stop(self):
        """Stop MJPEG conversion"""
        if not self.running:
            return
        
        self.running = False
        if self.cap:
            self.cap.release()
            self.cap = None
        if self.thread:
            self.thread.join(timeout=5)
        
        logger.info("Stopped MJPEG stream")
    
    def _capture_frames(self):
        """Read RTSP frames with OpenCV"""
        try:
            self.cap = cv2.VideoCapture(self.rtsp_url)
            if not self.cap.isOpened():
                self.last_error = f"Failed to open RTSP stream: {self.rtsp_url}"
                logger.error(self.last_error)
                self.running = False
                return

            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            while self.running:
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    sleep(0.05)
                    continue
                with self.frame_lock:
                    self.current_frame = frame
        except Exception as e:
            self.last_error = str(e)
            logger.error(f"Error capturing MJPEG frames: {e}")
        finally:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.running = False

    def generate_frames(self):
        """Yield multipart MJPEG frames"""
        while self.running:
            with self.frame_lock:
                frame = None if self.current_frame is None else self.current_frame.copy()
            if frame is None:
                sleep(0.05)
                continue
            success, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if not success:
                continue
            jpeg_data = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n'
                   b'Content-Length: ' + str(len(jpeg_data)).encode() + b'\r\n\r\n'
                   + jpeg_data + b'\r\n')
    
    def is_running(self):
        """Check if converter is running"""
        return self.running
    
    def get_stream_url(self):
        """Get MJPEG stream URL"""
        return "/api/stream"
