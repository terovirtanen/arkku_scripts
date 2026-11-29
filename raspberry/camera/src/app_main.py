#!/usr/bin/env python3
"""
Shelly Camera Stream Viewer - Main Application
Displays live RTSP stream from Shelly Camera with web interface and zoom support
"""

import logging
import sys
import time
from pathlib import Path

from flask import Flask, render_template, request, jsonify, send_from_directory, Response
from flask_cors import CORS

from .config import ConfigManager
from .stream.stream_converter import RTSPStreamConverter, MJPEGStreamConverter
from .health_check import check_camera_connectivity

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Flask app
app = Flask(__name__)
CORS(app)
app.config['JSON_SORT_KEYS'] = False

# Global configuration and stream converter
config_manager = ConfigManager()
stream_converter = None


# Routes

@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html',
                          shelly_ip=config_manager.get('shelly_ip'),
                          web_port=config_manager.get('web_port', 8000))


@app.route('/api/config', methods=['GET'])
def get_config():
    """Return current configuration"""
    return jsonify({
        'shelly_ip': config_manager.get('shelly_ip'),
        'rtsp_url': config_manager.get_rtsp_url(),
        'web_port': config_manager.get('web_port'),
        'web_host': config_manager.get('web_host'),
        'stream_format': config_manager.get('stream_format'),
        'stream_url': get_stream_url()
    })


@app.route('/api/config', methods=['POST'])
def update_config():
    """Update configuration"""
    global stream_converter
    
    data = request.get_json()
    
    # Update IP address
    if 'shelly_ip' in data:
        config_manager.set('shelly_ip', data['shelly_ip'])
        logger.info(f"Updated shelly_ip to {data['shelly_ip']}")
    
    # Update RTSP path
    if 'shelly_rtsp_path' in data:
        config_manager.set('shelly_rtsp_path', data['shelly_rtsp_path'])
        logger.info(f"Updated shelly_rtsp_path to {data['shelly_rtsp_path']}")
    
    # Restart stream converter if config changed
    rtsp_url = config_manager.get_rtsp_url()
    if stream_converter and stream_converter.rtsp_url != rtsp_url:
        stop_stream()
    
    return jsonify({
        'status': 'success',
        'config': {
            'shelly_ip': config_manager.get('shelly_ip'),
            'rtsp_url': config_manager.get_rtsp_url(),
            'rtsp_path': config_manager.get('shelly_rtsp_path'),
            'stream_url': get_stream_url()
        }
    })


@app.route('/api/stream/start', methods=['POST'])
def start_stream():
    """Start RTSP stream conversion"""
    global stream_converter
    
    if stream_converter and stream_converter.is_running():
        return jsonify({
            'status': 'already_running',
            'stream_url': get_stream_url()
        })
    
    # Check camera connectivity first
    shelly_ip = config_manager.get('shelly_ip')
    rtsp_url = config_manager.get_rtsp_url()
    
    logger.info(f"Checking camera connectivity: {shelly_ip}")
    is_connected, status_msg = check_camera_connectivity(shelly_ip, rtsp_url)
    
    if not is_connected:
        logger.error(f"Camera connectivity check failed: {status_msg}")
        return jsonify({
            'status': 'camera_offline',
            'error': 'Camera is not reachable',
            'details': status_msg,
            'camera_ip': shelly_ip
        }), 503
    
    stream_format = config_manager.get('stream_format', 'hls')
    
    try:
        if stream_format == 'mjpeg':
            port = config_manager.get('mjpeg_port', 8001)
            stream_converter = MJPEGStreamConverter(rtsp_url, port)
        else:  # hls
            stream_converter = RTSPStreamConverter(rtsp_url, str(get_hls_dir()))
        
        stream_converter.start()
        
        # Wait for playlist or first frame to become ready
        ready = False
        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline and stream_converter.is_running():
            if stream_format == 'hls' and stream_converter.output_path.exists():
                ready = True
                break
            if stream_format == 'mjpeg' and stream_converter.current_frame is not None:
                ready = True
                break
            time.sleep(0.25)
        
        if stream_converter.is_running() and ready:
            return jsonify({
                'status': 'started',
                'stream_url': get_stream_url(),
                'format': stream_format
            })
        else:
            err = stream_converter.last_error
            if not err and hasattr(stream_converter, 'recent_logs') and stream_converter.recent_logs:
                err = '\n'.join(stream_converter.recent_logs)
            if not err:
                err = f"Timed out waiting for {stream_format.upper()} output ({get_hls_dir()})"
            logger.error(f"Stream startup failed: {err}")
            stream_converter.stop()
            stream_converter = None
            return jsonify({
                'status': 'failed',
                'error': err
            }), 500
    
    except Exception as e:
        logger.error(f"Error starting stream: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@app.route('/api/stream/stop', methods=['POST'])
def stop_stream():
    """Stop RTSP stream conversion"""
    global stream_converter
    
    if stream_converter:
        stream_converter.stop()
        stream_converter = None
    
    return jsonify({'status': 'stopped'})


@app.route('/api/stream/status', methods=['GET'])
def stream_status():
    """Get stream status"""
    is_running = stream_converter and stream_converter.is_running()
    
    return jsonify({
        'running': is_running,
        'stream_url': get_stream_url() if is_running else None,
        'format': config_manager.get('stream_format', 'hls')
    })


@app.route('/api/health', methods=['GET'])
def health_check():
    """Check camera health/connectivity"""
    shelly_ip = config_manager.get('shelly_ip')
    rtsp_url = config_manager.get_rtsp_url()
    
    is_connected, status_msg = check_camera_connectivity(shelly_ip, rtsp_url)
    
    return jsonify({
        'camera_ip': shelly_ip,
        'connected': is_connected,
        'status': status_msg,
        'rtsp_url': rtsp_url
    }), (200 if is_connected else 503)


@app.route('/api/stream')
def serve_mjpeg():
    """Serve live MJPEG stream"""
    if not isinstance(stream_converter, MJPEGStreamConverter) or not stream_converter.is_running():
        return jsonify({'error': 'MJPEG stream not running'}), 503

    return Response(
        stream_converter.generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame',
        headers={'Cache-Control': 'no-cache, no-store, must-revalidate'}
    )


@app.route('/hls_stream/<path:filename>')
def serve_hls(filename):
    """Serve HLS playlist and segments"""
    try:
        response = send_from_directory(str(get_hls_dir()), filename)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        return response
    except Exception as e:
        logger.error(f"Error serving HLS file: {e}")
        return jsonify({'error': 'File not found'}), 404



@app.route('/api/zoom', methods=['POST'])
def set_zoom():
    """Handle zoom level (placeholder for future implementation)"""
    data = request.get_json()
    zoom_level = data.get('level', 1.0)
    
    # Zoom will be handled client-side for now
    # In future, this could trigger server-side zoom via PTZ API
    
    return jsonify({
        'status': 'success',
        'zoom_level': zoom_level
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


# Helper functions

def get_hls_dir() -> Path:
    """Resolve HLS output directory consistently for FFmpeg and Flask"""
    return Path(config_manager.get('hls_output_dir', './hls_stream')).resolve()


def get_stream_url():
    """Get current stream URL based on format"""
    if not (stream_converter and stream_converter.is_running()):
        return None
    
    stream_format = config_manager.get('stream_format', 'hls')
    if stream_format == 'mjpeg':
        return stream_converter.get_stream_url()
    else:  # hls
        return stream_converter.get_playlist_url()


def cleanup():
    """Cleanup on shutdown"""
    global stream_converter
    if stream_converter:
        stream_converter.stop()


# Startup
if __name__ == '__main__':
    logger.info(f"Starting Shelly Camera Stream Viewer")
    logger.info(f"Configuration: {config_manager}")
    
    try:
        host = config_manager.get('web_host', '0.0.0.0')
        port = config_manager.get('web_port', 8000)
        debug = config_manager.get('debug', False)
        
        logger.info(f"Starting web server on {host}:{port}")
        app.run(host=host, port=port, debug=debug)
    
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        cleanup()
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        cleanup()
        sys.exit(1)
