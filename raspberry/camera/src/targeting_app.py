#!/usr/bin/env python3
"""
Targeting Web Server
Provides web interface and MJPEG stream for air pistol scoring table detection
Runs on separate port (default 8100) from main camera server
"""

import os
import logging
from flask import Flask, render_template_string, Response, jsonify
from flask_cors import CORS
from pathlib import Path
import threading

from .targeting.stream_processor import TargetingStreamProcessor, mjpeg_generator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)
app.config['JSON_SORT_KEYS'] = False

# Configuration
class TargetingConfig:
    def __init__(self):
        self.rtsp_url = os.environ.get('SHELLY_RTSP_URL', 'rtsp://192.168.100.30/stream/0')
        self.web_port = int(os.environ.get('TARGETING_PORT', 8100))
        self.host = os.environ.get('HOST', '0.0.0.0')
        self.hit_highlight_duration = float(os.environ.get('HIT_HIGHLIGHT_DURATION', 7.0))
        self.highlight_color = self._parse_color(os.environ.get('HIT_HIGHLIGHT_COLOR', 'red'))
        self.debug = os.environ.get('DEBUG', 'False').lower() == 'true'
    
    def _parse_color(self, color_str: str) -> tuple:
        """Parse color string to BGR tuple"""
        color_map = {
            'red': (0, 0, 255),
            'green': (0, 255, 0),
            'blue': (255, 0, 0),
            'yellow': (0, 255, 255),
            'cyan': (255, 255, 0),
            'magenta': (255, 0, 255),
            'white': (255, 255, 255),
            'black': (0, 0, 0),
        }
        
        color_lower = color_str.lower().strip()
        
        # Check named color
        if color_lower in color_map:
            return color_map[color_lower]
        
        # Try to parse as BGR or RGB tuple
        try:
            if ',' in color_lower:
                parts = color_lower.split(',')
                return tuple(int(p.strip()) for p in parts)
        except (ValueError, TypeError):
            pass
        
        # Default to red if parsing fails
        logger.warning(f"Invalid color: {color_str}, using red")
        return (0, 0, 255)

config = TargetingConfig()

# Global stream processor
processor: TargetingStreamProcessor = None


@app.route('/')
def index():
    """Serve main targeting page"""
    html = '''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Target Scoring System</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }

            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
            }

            .container {
                width: 100%;
                max-width: 1200px;
                background: white;
                border-radius: 12px;
                box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
                overflow: hidden;
            }

            .header {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 20px;
                text-align: center;
            }

            .header h1 {
                font-size: 28px;
                font-weight: 600;
            }

            .header p {
                opacity: 0.9;
                margin-top: 5px;
                font-size: 14px;
            }

            .content {
                padding: 30px;
            }

            .stream-container {
                background: #000;
                border-radius: 8px;
                overflow: hidden;
                aspect-ratio: 16 / 9;
                display: flex;
                align-items: center;
                justify-content: center;
                margin-bottom: 20px;
                position: relative;
            }

            .stream-container img {
                width: 100%;
                height: 100%;
                object-fit: contain;
            }

            .stream-status {
                position: absolute;
                top: 10px;
                right: 10px;
                background: rgba(0, 0, 0, 0.7);
                color: white;
                padding: 8px 12px;
                border-radius: 4px;
                font-size: 12px;
            }

            .stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 15px;
                margin-bottom: 20px;
            }

            .stat-card {
                background: #f5f5f5;
                padding: 15px;
                border-radius: 8px;
                border-left: 4px solid #667eea;
            }

            .stat-label {
                font-size: 12px;
                color: #666;
                text-transform: uppercase;
            }

            .stat-value {
                font-size: 24px;
                font-weight: 600;
                color: #333;
                margin-top: 5px;
            }

            .controls {
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
            }

            button {
                padding: 10px 20px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: 500;
                cursor: pointer;
                transition: transform 0.2s;
            }

            button:hover {
                transform: translateY(-2px);
            }

            .info-box {
                background: #e3f2fd;
                border-left: 4px solid #667eea;
                padding: 12px;
                border-radius: 4px;
                margin-top: 10px;
                font-size: 13px;
                color: #1565c0;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🎯 Target Scoring System</h1>
                <p>Air Pistol Scoring Table Detection</p>
            </div>

            <div class="content">
                <div class="stream-container">
                    <img id="streamImage" alt="Target Stream">
                    <div class="stream-status" id="status">Connecting...</div>
                </div>

                <div class="stats">
                    <div class="stat-card">
                        <div class="stat-label">Frames</div>
                        <div class="stat-value" id="frames">0</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">Target</div>
                        <div class="stat-value" id="target">—</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">Total Holes</div>
                        <div class="stat-value" id="holes">0</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">New Hits</div>
                        <div class="stat-value" id="hits" style="color: #d32f2f;">0</div>
                    </div>
                </div>

                <div class="controls">
                    <button onclick="refreshStats()">Refresh Stats</button>
                    <button onclick="toggleStream()">Toggle Stream</button>
                </div>

                <div class="info-box">
                    <strong>🎯 Targeting System Active</strong>
                    <div>Detecting target center and bullet holes. New hits highlighted in red for 7 seconds.</div>
                </div>
            </div>
        </div>

        <script>
            const API_BASE = `${window.location.protocol}//${window.location.hostname}:{{ targeting_port }}`;
            document.getElementById('streamImage').src = `${API_BASE}/api/stream`;

            async function refreshStats() {
                try {
                    const response = await fetch(`${API_BASE}/api/stats`);
                    const stats = await response.json();

                    document.getElementById('frames').textContent = stats.frames_processed || 0;
                    document.getElementById('target').textContent = stats.targets_detected > 0 ? '✓' : '✗';
                    document.getElementById('holes').textContent = stats.holes_detected || 0;
                    document.getElementById('hits').textContent = stats.new_hits || 0;

                    document.getElementById('status').textContent = 'Live';
                    document.getElementById('status').style.color = 'white';
                } catch (error) {
                    console.error('Error fetching stats:', error);
                    document.getElementById('status').textContent = 'Error';
                    document.getElementById('status').style.color = '#ff6b6b';
                }
            }

            function toggleStream() {
                const img = document.getElementById('streamImage');
                if (img.src.includes('?')) {
                    img.src = img.src.split('?')[0] + '?' + Date.now();
                } else {
                    img.src = img.src + '?' + Date.now();
                }
            }

            // Refresh stats every 2 seconds
            setInterval(refreshStats, 2000);
            refreshStats();
        </script>
    </body>
    </html>
    '''
    return render_template_string(html, targeting_port=config.web_port)


@app.route('/api/stream')
def stream():
    """MJPEG stream endpoint"""
    if not processor or not processor.is_running():
        return "Stream not available", 503
    
    return Response(
        mjpeg_generator(processor),
        mimetype='multipart/x-mixed-replace; boundary=frame',
        headers={'Cache-Control': 'no-cache, no-store, must-revalidate'}
    )


@app.route('/api/stats')
def stats():
    """Get current statistics"""
    if not processor:
        return jsonify({
            'status': 'not_initialized',
            'frames_processed': 0,
            'targets_detected': 0,
            'holes_detected': 0,
            'new_hits': 0
        })
    
    stats_data = processor.get_stats()
    return jsonify(stats_data)


@app.route('/api/health')
def health():
    """Check if processor is running"""
    return jsonify({
        'running': processor is not None and processor.is_running(),
        'rtsp_url': config.rtsp_url,
        'port': config.web_port
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


def initialize_processor():
    """Initialize stream processor"""
    global processor
    
    try:
        processor = TargetingStreamProcessor(
            config.rtsp_url,
            hit_highlight_duration=config.hit_highlight_duration,
            highlight_color=config.highlight_color
        )
        
        if processor.start():
            logger.info("Stream processor initialized successfully")
            return True
        else:
            logger.error("Failed to start stream processor")
            return False
    
    except Exception as e:
        logger.error(f"Error initializing processor: {e}", exc_info=True)
        return False


if __name__ == '__main__':
    logger.info(f"Targeting server config: {config.__dict__}")
    
    if not initialize_processor():
        logger.warning("Could not initialize processor, starting server anyway...")
    
    logger.info(f"Starting Targeting Server on {config.host}:{config.web_port}")
    app.run(host=config.host, port=config.web_port, debug=config.debug, threaded=True)
