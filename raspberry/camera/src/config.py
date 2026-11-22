#!/usr/bin/env python3
"""
Configuration management for Shelly Camera Stream Viewer
Loads configuration from: .env file → environment variables → JSON file → defaults
"""

import os
import json
import logging
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages application configuration"""
    
    DEFAULT_CONFIG = {
        'shelly_ip': '192.168.100.30',
        'shelly_rtsp_path': '/live/ch0/aac',
        'web_port': 8000,
        'web_host': '0.0.0.0',
        'debug': False,
        'stream_format': 'hls',  # 'hls' or 'mjpeg'
        'mjpeg_port': 8001,
        'hls_output_dir': './hls_stream',
    }
    
    def __init__(self, config_file: Optional[str] = None, env_file: Optional[str] = None):
        # Load .env file first
        env_path = Path(env_file or '.env')
        if env_path.exists():
            load_dotenv(env_path)
            logger.info(f"Loaded environment from {env_path}")
        
        self.config_file = Path(config_file or 'camera_config.json')
        self.config = self.DEFAULT_CONFIG.copy()
        self.load_from_file()
        self.load_from_env()
    
    def load_from_file(self):
        """Load configuration from JSON file"""
        if self.config_file.exists():
            try:
                with open(self.config_file) as f:
                    file_config = json.load(f)
                self.config.update(file_config)
                logger.info(f"Loaded configuration from {self.config_file}")
            except Exception as e:
                logger.warning(f"Failed to load config file: {e}")
    
    def load_from_env(self):
        """Load configuration from environment variables"""
        env_vars = {
            'SHELLY_IP': 'shelly_ip',
            'SHELLY_RTSP_PATH': 'shelly_rtsp_path',
            'WEB_PORT': 'web_port',
            'WEB_HOST': 'web_host',
            'DEBUG': 'debug',
            'STREAM_FORMAT': 'stream_format',
            'MJPEG_PORT': 'mjpeg_port',
            'HLS_OUTPUT_DIR': 'hls_output_dir',
        }
        
        for env_var, config_key in env_vars.items():
            value = os.environ.get(env_var)
            if value is not None:
                # Convert type if needed
                if config_key in ['web_port', 'mjpeg_port']:
                    self.config[config_key] = int(value)
                elif config_key == 'debug':
                    self.config[config_key] = value.lower() in ['true', '1', 'yes']
                else:
                    self.config[config_key] = value
        
        if os.environ.get('DEBUG'):
            logger.info("Loaded configuration from environment variables")
    
    def save_to_file(self):
        """Save configuration to JSON file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            logger.info(f"Saved configuration to {self.config_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to save config file: {e}")
            return False
    
    def get(self, key: str, default=None):
        """Get configuration value"""
        return self.config.get(key, default)
    
    def set(self, key: str, value):
        """Set configuration value"""
        self.config[key] = value
    
    def get_rtsp_url(self) -> str:
        """Get full RTSP URL"""
        ip = self.config['shelly_ip']
        path = self.config['shelly_rtsp_path']
        return f'rtsp://{ip}:554{path}'
    
    def to_dict(self) -> dict:
        """Get configuration as dictionary"""
        return self.config.copy()
    
    def __repr__(self) -> str:
        return (f"ConfigManager(shelly_ip={self.config['shelly_ip']}, "
                f"port={self.config['web_port']}, "
                f"format={self.config['stream_format']})")
