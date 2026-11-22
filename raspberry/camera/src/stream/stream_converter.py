#!/usr/bin/env python3
"""
RTSP to HLS/MJPEG Converter for Shelly Camera
Converts RTSP stream to formats compatible with HTML5 video tag
"""

import threading
import subprocess
import os
import logging
from pathlib import Path
from time import sleep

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
        
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def start(self):
        """Start RTSP to HLS conversion"""
        if self.running:
            logger.warning("Stream converter already running")
            return False
        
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
            '-rtsp_transport', 'tcp',
            '-i', self.rtsp_url,
            '-c:v', 'copy',
            '-c:a', 'aac',
            '-hls_time', '2',
            '-hls_list_size', '5',
            '-hls_flags', 'delete_segments',
            '-start_number', '0',
            str(self.output_path)
        ]
        
        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait for process
            stdout, stderr = self.process.communicate()
            if stdout:
                logger.debug(f"FFmpeg stdout: {stdout}")
            if stderr:
                logger.debug(f"FFmpeg stderr: {stderr}")
        
        except FileNotFoundError:
            logger.error("FFmpeg not found. Install with: sudo apt-get install ffmpeg")
        except Exception as e:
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
    """Converts RTSP stream to MJPEG using FFmpeg"""
    
    def __init__(self, rtsp_url, port=8001):
        self.rtsp_url = rtsp_url
        self.port = port
        self.process = None
        self.running = False
        self.thread = None
    
    def start(self):
        """Start RTSP to MJPEG conversion"""
        if self.running:
            logger.warning("MJPEG converter already running")
            return False
        
        self.running = True
        self.thread = threading.Thread(target=self._run_ffmpeg, daemon=True)
        self.thread.start()
        logger.info(f"Started MJPEG stream on port {self.port}")
        return True
    
    def stop(self):
        """Stop MJPEG conversion"""
        if not self.running:
            return
        
        self.running = False
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
        
        logger.info("Stopped MJPEG stream")
    
    def _run_ffmpeg(self):
        """Run FFmpeg process for MJPEG"""
        cmd = [
            'ffmpeg',
            '-rtsp_transport', 'tcp',
            '-i', self.rtsp_url,
            '-c:v', 'mpeg4',
            '-q:v', '5',
            '-f', 'mjpeg',
            f'http://127.0.0.1:{self.port}'
        ]
        
        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = self.process.communicate()
            if stdout:
                logger.debug(f"FFmpeg stdout: {stdout}")
            if stderr:
                logger.debug(f"FFmpeg stderr: {stderr}")
        
        except FileNotFoundError:
            logger.error("FFmpeg not found. Install with: sudo apt-get install ffmpeg")
        except Exception as e:
            logger.error(f"Error running FFmpeg: {e}")
        finally:
            self.running = False
    
    def is_running(self):
        """Check if converter is running"""
        return self.running and (self.process is None or self.process.poll() is None)
    
    def get_stream_url(self):
        """Get MJPEG stream URL"""
        return f"http://127.0.0.1:{self.port}"
