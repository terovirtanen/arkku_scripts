# Target detection and automatic zoom module
from .target_detector import TargetDetector, TargetCenter
from .stream_processor import (
    TargetingStreamProcessor,
    encode_frame_for_mjpeg,
    mjpeg_generator
)

__all__ = [
    'TargetDetector',
    'TargetCenter',
    'TargetingStreamProcessor',
    'encode_frame_for_mjpeg',
    'mjpeg_generator'
]
