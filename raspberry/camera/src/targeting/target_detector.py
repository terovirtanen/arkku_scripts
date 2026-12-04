#!/usr/bin/env python3
"""Detect the circular black target area in camera frames."""

import cv2
import logging
import numpy as np
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TargetCenter:
    """Detected target center coordinates and radius."""
    x: float
    y: float
    radius: float
    confidence: float


class TargetDetector:
    """Detect the air-pistol target in an image."""

    def __init__(self):
        self.previous_target: Optional[TargetCenter] = None
        self.kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    def detect_target(self, frame: np.ndarray) -> Optional[TargetCenter]:
        """Return the detected circular black target, if present."""
        if frame is None or frame.size == 0:
            return None

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frame_area = frame.shape[0] * frame.shape[1]
        min_area = frame_area * 0.003
        best_candidate: Optional[TargetCenter] = None
        best_area = 0.0

        for open_first in (False, True):
            _, binary = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY_INV)
            if open_first:
                binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, self.kernel, iterations=1)
                binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, self.kernel, iterations=2)
            else:
                binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, self.kernel, iterations=2)
                binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, self.kernel, iterations=1)

            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                area = cv2.contourArea(contour)
                if area < min_area:
                    continue

                (x, y), radius = cv2.minEnclosingCircle(contour)
                area_ratio = area / (np.pi * radius * radius) if radius > 0 else 0
                if area_ratio < 0.6:
                    continue

                if area > best_area:
                    best_area = area
                    best_candidate = TargetCenter(
                        x=float(x),
                        y=float(y),
                        radius=float(radius),
                        confidence=float(area_ratio)
                    )
            if best_candidate is not None:
                break

        if best_candidate is None:
            logger.debug("No sufficiently large circular target contour found")
            return None

        target = best_candidate
        self.previous_target = target
        logger.debug(
            f"Target detected: center=({target.x:.1f}, {target.y:.1f}), "
            f"radius={target.radius:.1f}"
        )
        return target
