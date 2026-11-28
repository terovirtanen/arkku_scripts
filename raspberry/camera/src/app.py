#!/usr/bin/env python3
"""
Shelly Camera Stream Viewer for Raspberry Pi
Displays live RTSP stream from Shelly Camera with web interface and zoom support
"""

import os
import logging
from flask import Flask, render_template, request, jsonify
from pathlib import Path
from .health_check import check_camera_connectivity, check_rtsp_url

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Configuration
class Config:
    def __init__(self):
        self.shelly_ip = os.environ.get('SHELLY_IP', '192.168.100.30')
        self.shelly_rtsp_path = os.environ.get('SHELLY_RTSP_PATH', '/live/ch0/aac')
        self.web_port = int(os.environ.get('WEB_PORT', 8000))
        self.host = os.environ.get('HOST', '0.0.0.0')
        self.debug = os.environ.get('DEBUG', 'False').lower() == 'true'

    def get_rtsp_url(self):
        return f'rtsp://{self.shelly_ip}:554{self.shelly_rtsp_path}'

    def __repr__(self):
        return (f"Config(shelly_ip={self.shelly_ip}, "
                f"rtsp_path={self.shelly_rtsp_path}, "
                f"port={self.web_port})")

config = Config()
logger.info(f"Initialized {config}")


@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html', shelly_ip=config.shelly_ip)


@app.route('/api/config', methods=['GET'])
def get_config():
    """Return current configuration"""
    return jsonify({
        'shelly_ip': config.shelly_ip,
        'rtsp_url': config.get_rtsp_url(),
        'web_port': config.web_port,
        'host': config.host
    })


@app.route('/api/config', methods=['POST'])
def update_config():
    """Update configuration"""
    data = request.get_json()
    
    if 'shelly_ip' in data:
        config.shelly_ip = data['shelly_ip']
        logger.info(f"Updated shelly_ip to {config.shelly_ip}")
    
    if 'shelly_rtsp_path' in data:
        config.shelly_rtsp_path = data['shelly_rtsp_path']
        logger.info(f"Updated shelly_rtsp_path to {config.shelly_rtsp_path}")
    
    return jsonify({
        'status': 'success',
        'config': {
            'shelly_ip': config.shelly_ip,
            'rtsp_url': config.get_rtsp_url(),
            'rtsp_path': config.shelly_rtsp_path
        }
    })


@app.route('/api/health', methods=['GET'])
def health_check():
    """Check if camera is reachable"""
    is_connected, status_message = check_camera_connectivity(
        config.shelly_ip, 
        config.get_rtsp_url()
    )
    
    return jsonify({
        'connected': is_connected,
        'status': status_message,
        'ip': config.shelly_ip
    })


@app.route('/api/stream')
def stream():
    """Endpoint for streaming video - will be handled by ffmpeg/gstreamer"""
    return jsonify({
        'rtsp_url': config.get_rtsp_url(),
        'info': 'Use this RTSP URL with a video player or embed with HTML5 video'
    })


@app.route('/api/stream/start', methods=['POST'])
def start_stream():
    """Start RTSP stream conversion"""
    rtsp_url = config.get_rtsp_url()
    
    # Check if camera is reachable
    is_connected, error_msg = check_rtsp_url(rtsp_url, timeout=5)
    
    if not is_connected:
        logger.error(f"Camera offline: {error_msg}")
        return jsonify({
            'status': 'camera_offline',
            'details': error_msg,
            'rtsp_url': rtsp_url
        }), 503
    
    try:
        from stream import stream_manager
        result = stream_manager.start_stream(rtsp_url)
        
        if result['status'] == 'started':
            return jsonify({
                'status': 'started',
                'stream_url': result['stream_url'],
                'format': result['format']
            })
        else:
            return jsonify({
                'status': 'already_running',
                'stream_url': result['stream_url'],
                'format': result['format']
            })
            
    except ImportError as e:
        logger.error(f"Stream converter module not found: {e}")
        return jsonify({
            'status': 'error',
            'error': 'Stream converter not configured'
        }), 500
    except Exception as e:
        logger.error(f"Error starting stream: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    logger.info(f"Starting Shelly Camera Stream Viewer on {config.host}:{config.web_port}")
    app.run(host=config.host, port=config.web_port, debug=config.debug)
