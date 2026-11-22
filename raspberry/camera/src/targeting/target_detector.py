#!/usr/bin/env python3
"""
Target Detection for Air Pistol Scoring Table
Detects the circular black target area and identifies bullet holes (hits)
"""

import cv2
import numpy as np
import logging
from typing import Tuple, List, Optional
from dataclasses import dataclass
from time import time

logger = logging.getLogger(__name__)


@dataclass
class TargetCenter:
    """Detected target center coordinates and radius"""
    x: float
    y: float
    radius: float
    confidence: float


@dataclass
class BulletHole:
    """Detected bullet hole (hit)"""
    x: float
    y: float
    radius: float
    detected_time: float
    score_ring: int = 0  # 1-10, calculated based on distance from center


class TargetDetector:
    """Detects air pistol scoring table target in an image"""
    
    def __init__(self):
        self.previous_target: Optional[TargetCenter] = None
        self.kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    
    def detect_target(self, frame: np.ndarray) -> Optional[TargetCenter]:
        """
        Detect the circular black target in the frame
        
        Args:
            frame: Input image frame
            
        Returns:
            TargetCenter if detected, None otherwise
        """
        if frame is None or frame.size == 0:
            return None
        
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Threshold to get black area (target)
        # Black pixels have low intensity values
        _, binary = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY_INV)
        
        # Apply morphological operations to clean up
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, self.kernel, iterations=2)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, self.kernel, iterations=1)
        
        # Find contours
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            logger.debug("No contours found")
            return None
        
        # Find the largest contour (should be the target)
        largest_contour = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest_contour)
        
        # Minimum area check (avoid noise)
        frame_area = frame.shape[0] * frame.shape[1]
        if area < frame_area * 0.01:  # At least 1% of frame
            logger.debug(f"Contour area too small: {area}")
            return None
        
        # Fit circle to contour
        (x, y), radius = cv2.minEnclosingCircle(largest_contour)
        
        # Check if it's circular enough
        area_ratio = area / (np.pi * radius * radius) if radius > 0 else 0
        if area_ratio < 0.6:  # Should be at least 60% circular
            logger.debug(f"Shape not circular enough: {area_ratio}")
            return None
        
        target = TargetCenter(
            x=float(x),
            y=float(y),
            radius=float(radius),
            confidence=float(area_ratio)
        )
        
        self.previous_target = target
        logger.debug(f"Target detected: center=({x:.1f}, {y:.1f}), radius={radius:.1f}")
        
        return target
    
    def detect_bullet_holes(self, frame: np.ndarray, target: TargetCenter,
                           min_hole_area: float = 5.0,
                           max_hole_area: Optional[float] = None) -> List[BulletHole]:
        """
        Detect bullet holes (small black spots) on the target
        
        Args:
            frame: Input image frame
            target: Detected target center and radius
            min_hole_area: Minimum area for a bullet hole (pixels²)
            max_hole_area: Maximum area for a bullet hole (pixels²)
            
        Returns:
            List of detected BulletHole objects
        """
        if frame is None or target is None:
            return []
        
        # Create mask for target area
        h, w = frame.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.circle(mask, (int(target.x), int(target.y)), int(target.radius), 255, -1)
        
        # Convert to HSV for better black detection
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect very dark spots (bullet holes)
        # Bullet holes are very dark, darker than the target itself
        _, holes_binary = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY_INV)
        
        # Apply only to target area
        holes_binary = cv2.bitwise_and(holes_binary, holes_binary, mask=mask)
        
        # Remove noise
        holes_binary = cv2.morphologyEx(holes_binary, cv2.MORPH_OPEN, 
                                        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)),
                                        iterations=1)
        
        # Find contours
        contours, _ = cv2.findContours(holes_binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        bullet_holes: List[BulletHole] = []
        current_time = time()
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Area check
            if area < min_hole_area:
                continue
            
            if max_hole_area and area > max_hole_area:
                continue
            
            # Fit circle to hole
            if len(contour) < 5:
                continue
            
            (x, y), radius = cv2.minEnclosingCircle(contour)
            
            # Check if it's roughly circular
            area_ratio = area / (np.pi * radius * radius) if radius > 0 else 0
            if area_ratio < 0.5:  # At least 50% circular
                continue
            
            # Calculate distance from target center
            dist_from_center = np.sqrt((x - target.x)**2 + (y - target.y)**2)
            
            # Must be within target radius
            if dist_from_center > target.radius:
                continue
            
            hole = BulletHole(
                x=float(x),
                y=float(y),
                radius=float(radius),
                detected_time=current_time
            )
            
            # Calculate score ring (10 = bullseye, 1 = outer ring)
            # Approximate scoring: innermost 20% = 10, next 20% = 8, etc.
            ring_ratio = dist_from_center / target.radius
            if ring_ratio < 0.2:
                hole.score_ring = 10
            elif ring_ratio < 0.4:
                hole.score_ring = 8
            elif ring_ratio < 0.6:
                hole.score_ring = 6
            elif ring_ratio < 0.8:
                hole.score_ring = 4
            else:
                hole.score_ring = 2
            
            bullet_holes.append(hole)
        
        logger.debug(f"Detected {len(bullet_holes)} bullet hole(s)")
        return bullet_holes


class HitTracker:
    """Tracks bullet holes over time and identifies new hits"""
    
    def __init__(self, hit_highlight_duration: float = 7.0):
        """
        Args:
            hit_highlight_duration: How long to highlight new hits in seconds
        """
        self.hit_highlight_duration = hit_highlight_duration
        self.previous_holes: List[BulletHole] = []
        self.new_hits: List[Tuple[BulletHole, float]] = []  # (hole, end_time)
    
    def update(self, current_holes: List[BulletHole]) -> List[BulletHole]:
        """
        Update hole tracking and identify new hits
        
        Args:
            current_holes: Currently detected holes
            
        Returns:
            List of new holes detected in this frame
        """
        new_hits: List[BulletHole] = []
        current_time = time()
        
        # Remove expired highlights
        self.new_hits = [(h, end_t) for h, end_t in self.new_hits if end_t > current_time]
        
        # Find new holes
        for hole in current_holes:
            is_new = True
            
            # Check if this hole was detected before
            for prev_hole in self.previous_holes:
                # Check if holes are close to each other
                dist = np.sqrt((hole.x - prev_hole.x)**2 + (hole.y - prev_hole.y)**2)
                if dist < max(hole.radius, prev_hole.radius) * 2:
                    is_new = False
                    break
            
            if is_new:
                new_hits.append(hole)
                # Add to highlight list with expiration time
                end_time = current_time + self.hit_highlight_duration
                self.new_hits.append((hole, end_time))
                logger.info(f"New hit detected at ({hole.x:.1f}, {hole.y:.1f}), ring {hole.score_ring}")
        
        self.previous_holes = current_holes
        return new_hits
    
    def get_highlighted_holes(self) -> List[Tuple[BulletHole, float]]:
        """
        Get holes that should currently be highlighted with their fade values
        
        Returns:
            List of (hole, alpha) tuples where alpha is 1.0 (solid) initially,
            then fades to 0.0 over the second half of the highlight duration
        """
        current_time = time()
        result = []
        
        for hole, end_t in self.new_hits:
            remaining = end_t - current_time
            
            if remaining > 0:
                # First half: solid color (alpha = 1.0)
                # Second half: fade out from 1.0 to 0.0
                half_duration = self.hit_highlight_duration / 2.0
                
                if remaining > half_duration:
                    # Solid phase
                    alpha = 1.0
                else:
                    # Fade phase: map remaining time to alpha (0 to 1)
                    alpha = remaining / half_duration
                
                result.append((hole, alpha))
        
        return result
    
    def get_highlight_time_remaining(self, hole: BulletHole) -> float:
        """Get remaining highlight time for a hole in seconds"""
        current_time = time()
        
        for h, end_t in self.new_hits:
            if h is hole:
                remaining = max(0, end_t - current_time)
                return remaining
        
        return 0.0


def draw_target_and_hits(frame: np.ndarray, target: Optional[TargetCenter],
                         holes: List[BulletHole],
                         highlighted_holes: Optional[List[Tuple[BulletHole, float]]] = None,
                         draw_target: bool = True,
                         highlight_color: Tuple[int, int, int] = (0, 0, 255)) -> np.ndarray:
    """
    Draw target and bullet holes on frame with fade-out effect for new hits
    
    Args:
        frame: Input frame to draw on
        target: Detected target center
        holes: All detected holes
        highlighted_holes: List of (hole, alpha) tuples for new hits with fade values
        draw_target: Whether to draw target circle
        highlight_color: BGR color for highlight (default red: (0, 0, 255))
        
    Returns:
        Frame with drawn annotations
    """
    output = frame.copy()
    
    if highlighted_holes is None:
        highlighted_holes = []
    
    # Create set of highlighted hole references for quick lookup
    highlighted_set = {hole for hole, _ in highlighted_holes}
    
    # Draw target circle
    if target and draw_target:
        cv2.circle(output, (int(target.x), int(target.y)), int(target.radius),
                   color=(0, 255, 0), thickness=2, lineType=cv2.LINE_AA)
        cv2.circle(output, (int(target.x), int(target.y)), 3,
                   color=(0, 255, 0), thickness=-1)
    
    # Draw all non-highlighted holes in orange
    for hole in holes:
        if hole not in highlighted_set:
            cv2.circle(output, (int(hole.x), int(hole.y)), int(hole.radius) + 2,
                       color=(255, 165, 0), thickness=2, lineType=cv2.LINE_AA)
            cv2.putText(output, str(hole.score_ring),
                       (int(hole.x) - 5, int(hole.y) + 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 165, 0), 1)
    
    # Draw highlighted (new) holes with fade effect
    for hole, alpha in highlighted_holes:
        if alpha > 0:
            # Create overlay for the hole with current alpha
            overlay = output.copy()
            
            # Draw on overlay with full opacity
            cv2.circle(overlay, (int(hole.x), int(hole.y)), int(hole.radius) + 3,
                       color=highlight_color, thickness=3, lineType=cv2.LINE_AA)
            cv2.circle(overlay, (int(hole.x), int(hole.y)), 2,
                       color=highlight_color, thickness=-1)
            cv2.putText(overlay, str(hole.score_ring),
                       (int(hole.x) - 5, int(hole.y) + 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, highlight_color, 2)
            
            # Blend overlay with output using current alpha
            cv2.addWeighted(overlay, alpha, output, 1 - alpha, 0, output)
    
    return output
