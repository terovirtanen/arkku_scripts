#!/usr/bin/env python3
"""
Stream Manager
Manages global stream converter instance
"""

import logging
from .stream_converter import RTSPStreamConverter, MJPEGStreamConverter

logger = logging.getLogger(__name__)


class StreamManager:
    """Manages stream converter lifecycle"""
    
    def __init__(self):
        self.hls_converter = None
        self.mjpeg_converter = None
        self.current_stream_format = None
    
    def start_stream(self, rtsp_url, format='hls', mjpeg_port=8001):
        """
        Start stream conversion
        
        Args:
            rtsp_url: RTSP URL to convert
            format: 'hls' or 'mjpeg' (default: 'hls')
            mjpeg_port: Port for MJPEG stream (default: 8001)
            
        Returns:
            Dict with status, stream_url, and format
        """
        if format == 'hls':
            if self.hls_converter and self.hls_converter.is_running():
                logger.info("HLS stream already running")
                return {
                    'status': 'already_running',
                    'stream_url': self.hls_converter.get_playlist_url(),
                    'format': 'hls'
                }
            
            self.hls_converter = RTSPStreamConverter(rtsp_url)
            if self.hls_converter.start():
                self.current_stream_format = 'hls'
                return {
                    'status': 'started',
                    'stream_url': self.hls_converter.get_playlist_url(),
                    'format': 'hls'
                }
        
        elif format == 'mjpeg':
            if self.mjpeg_converter and self.mjpeg_converter.is_running():
                logger.info("MJPEG stream already running")
                return {
                    'status': 'already_running',
                    'stream_url': self.mjpeg_converter.get_stream_url(),
                    'format': 'mjpeg'
                }
            
            self.mjpeg_converter = MJPEGStreamConverter(rtsp_url, port=mjpeg_port)
            if self.mjpeg_converter.start():
                self.current_stream_format = 'mjpeg'
                return {
                    'status': 'started',
                    'stream_url': self.mjpeg_converter.get_stream_url(),
                    'format': 'mjpeg'
                }
        
        raise ValueError(f"Unknown format: {format}")
    
    def stop_stream(self):
        """Stop all active streams"""
        if self.hls_converter:
            self.hls_converter.stop()
            self.hls_converter = None
        
        if self.mjpeg_converter:
            self.mjpeg_converter.stop()
            self.mjpeg_converter = None
        
        self.current_stream_format = None
        logger.info("All streams stopped")
    
    def is_streaming(self):
        """Check if any stream is active"""
        return (self.hls_converter and self.hls_converter.is_running()) or \
               (self.mjpeg_converter and self.mjpeg_converter.is_running())


# Global stream manager instance
stream_manager = StreamManager()
