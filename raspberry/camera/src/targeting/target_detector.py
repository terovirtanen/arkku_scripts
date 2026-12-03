#!/usr/bin/env python3
"""
Target Detection for Air Pistol Scoring Table
Detects the circular black target area and identifies bullet holes (hits)
"""

import cv2
import numpy as np
import logging
import math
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


def _score_ring(distance: float, target_radius: float) -> int:
    # The black center ends at the 7-ring; ring spacing is about 0.27 radii.
    return max(0, min(10, 7 - math.ceil((distance / target_radius - 1) / 0.27)))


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
        
        # Try the original morphology first, then open first if no circular target is found.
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
    
    def detect_bullet_holes(self, frame: np.ndarray, target: TargetCenter,
                           min_hole_area: float = 5.0,
                           max_hole_area: Optional[float] = None) -> List[BulletHole]:
        """
        Detect dark, approximately 4.5 mm holes on the 170 mm reference target.
        
        Args:
            frame: Input image frame
            target: Detected black center and radius
            min_hole_area: Minimum area for a bullet hole (pixels²)
            max_hole_area: Maximum area for a bullet hole (pixels²)
            
        Returns:
            List of detected BulletHole objects
        """
        if frame is None or target is None or target.radius <= 0:
            return []

        # The reference paper is about 2.85 times the black center's diameter.
        paper_half_width = target.radius * 2.85
        expected_radius = paper_half_width * 4.5 / 170.0
        h, w = frame.shape[:2]
        x1 = max(0, math.floor(target.x - paper_half_width))
        y1 = max(0, math.floor(target.y - paper_half_width))
        x2 = min(w, math.ceil(target.x + paper_half_width))
        y2 = min(h, math.ceil(target.y + paper_half_width))
        if x1 >= x2 or y1 >= y2:
            logger.warning("Detected target lies outside the frame")
            return []

        gray = cv2.cvtColor(frame[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
        background = cv2.GaussianBlur(gray, (0, 0), max(1.0, expected_radius * 2))
        contrast = cv2.subtract(background, gray)
        _, holes_binary = cv2.threshold(contrast, 35, 255, cv2.THRESH_BINARY)

        # Remove thin printed rings while retaining approximately round holes.
        kernel_size = max(3, round(expected_radius * 0.8) * 2 + 1)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
        holes_binary = cv2.morphologyEx(holes_binary, cv2.MORPH_OPEN, kernel)
        contours, _ = cv2.findContours(holes_binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        min_area = max(min_hole_area, np.pi * (expected_radius * 0.5) ** 2)
        max_area = np.pi * (expected_radius * 1.7) ** 2
        if max_hole_area is not None:
            max_area = min(max_area, max_hole_area)
        bullet_holes: List[BulletHole] = []
        current_time = time()

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area or area > max_area:
                continue

            (x, y), radius = cv2.minEnclosingCircle(contour)
            area_ratio = area / (np.pi * radius * radius) if radius > 0 else 0
            if area_ratio < 0.5:
                continue

            x += x1
            y += y1
            distance = math.hypot(x - target.x, y - target.y)
            if distance > paper_half_width:
                continue
            # A blurred black-center edge can otherwise resemble a small hole.
            if target.radius - 2 * expected_radius < distance < target.radius:
                inner_distance = max(0, target.radius - 3 * expected_radius)
                inner_x = round(target.x + (x - target.x) * inner_distance / distance)
                inner_y = round(target.y + (y - target.y) * inner_distance / distance)
                if (x1 <= inner_x < x2 and y1 <= inner_y < y2 and
                        int(gray[round(y) - y1, round(x) - x1]) >=
                        int(gray[inner_y - y1, inner_x - x1]) - 25):
                    continue
            bullet_holes.append(BulletHole(
                x=float(x), y=float(y), radius=float(radius),
                detected_time=current_time, score_ring=_score_ring(distance, target.radius)
            ))
        
        logger.debug(f"Detected {len(bullet_holes)} bullet hole(s)")
        return bullet_holes


class HitChangeDetector:
    """Detect persistent, pellet-sized changes relative to the first target frame."""

    def __init__(self):
        self.reference: Optional[np.ndarray] = None
        self.reference_target: Optional[TargetCenter] = None
        self.origin: Tuple[int, int] = (0, 0)
        self.stability: Optional[np.ndarray] = None

    def reset_pending(self) -> None:
        """Discard incomplete changes when the target is temporarily lost."""
        if self.stability is not None:
            self.stability.fill(0)

    def update(self, frame: np.ndarray, target: TargetCenter) -> List[BulletHole]:
        if target.radius <= 0:
            logger.warning("Cannot compare frames with a non-positive target radius")
            return []

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self.reference is None:
            h, w = gray.shape
            half_width = target.radius * 2.85
            x1 = max(0, math.floor(target.x - half_width))
            y1 = max(0, math.floor(target.y - half_width))
            x2 = min(w, math.ceil(target.x + half_width))
            y2 = min(h, math.ceil(target.y + half_width))
            if x1 >= x2 or y1 >= y2:
                logger.warning("Cannot initialize hit detection outside the frame")
                return []
            self.origin = (x1, y1)
            self.reference_target = target
            self.reference = cv2.GaussianBlur(gray[y1:y2, x1:x2], (3, 3), 0)
            self.stability = np.zeros(self.reference.shape, dtype=np.uint8)
            return []

        assert self.reference_target is not None
        assert self.stability is not None
        ref_target = self.reference_target
        x1, y1 = self.origin
        height, width = self.reference.shape
        expected_radius = ref_target.radius * 2.85 * 4.5 / 170.0
        paper_radius = ref_target.radius * 2.85
        paper_mask = np.zeros(self.reference.shape, dtype=np.uint8)
        paper_center = (round(ref_target.x - x1), round(ref_target.y - y1))
        cv2.circle(paper_mask, paper_center,
                   max(0, math.floor(paper_radius - expected_radius)), 255, -1)

        scale = ref_target.radius / target.radius
        transform = np.float32([[scale, 0, ref_target.x - scale * target.x - x1],
                                [0, scale, ref_target.y - scale * target.y - y1]])
        aligned = cv2.warpAffine(gray, transform, (width, height))
        aligned = cv2.GaussianBlur(aligned, (3, 3), 0)
        valid = cv2.warpAffine(np.full(gray.shape, 255, dtype=np.uint8), transform,
                               (width, height), flags=cv2.INTER_NEAREST)
        valid = cv2.erode(valid, np.ones((3, 3), dtype=np.uint8),
                          borderType=cv2.BORDER_CONSTANT, borderValue=0)
        valid_paper = (valid > 0) & (paper_mask > 0)
        sample_valid = valid_paper[::4, ::4]
        if not np.any(sample_valid):
            logger.warning("Target is outside the visible frame")
            self.reset_pending()
            return []
        samples = (aligned[::4, ::4].astype(np.int16) -
                   self.reference[::4, ::4].astype(np.int16))
        offset = int(np.median(samples[sample_valid]))
        adjusted = np.clip(aligned.astype(np.int16) - offset, 0, 255).astype(np.uint8)
        changed = (cv2.absdiff(adjusted, self.reference) >= 35) & valid_paper

        if np.count_nonzero(changed) > np.count_nonzero(valid_paper) * 0.1:
            self.reset_pending()
            logger.debug("Ignoring extensive target image change")
            return []
        self.stability = np.where(changed, np.minimum(self.stability + 1, 3), 0).astype(np.uint8)
        stable = (self.stability >= 3).astype(np.uint8)
        count, _, stats, centroids = cv2.connectedComponentsWithStats(stable, connectivity=8)
        min_area = max(3, np.pi * expected_radius ** 2 * 0.2)
        max_area = np.pi * (expected_radius * 1.6) ** 2
        max_size = math.ceil(expected_radius * 3.2)
        hits = []
        for i in range(1, count):
            left, top, component_width, component_height, area = stats[i]
            if (area < min_area or area > max_area or
                    component_width > max_size or component_height > max_size):
                continue
            ref_x = float(centroids[i][0]) + x1
            ref_y = float(centroids[i][1]) + y1
            x = target.x + (ref_x - ref_target.x) / scale
            y = target.y + (ref_y - ref_target.y) / scale
            distance = math.hypot(ref_x - ref_target.x, ref_y - ref_target.y)
            hits.append(BulletHole(
                x=x, y=y, radius=expected_radius / scale, detected_time=time(),
                score_ring=_score_ring(distance, ref_target.radius)
            ))
            # Commit only this change, so unrelated pending changes are retained.
            left = max(0, left - 2)
            top = max(0, top - 2)
            right = min(width, stats[i, cv2.CC_STAT_LEFT] + component_width + 2)
            bottom = min(height, stats[i, cv2.CC_STAT_TOP] + component_height + 2)
            self.reference[top:bottom, left:right] = adjusted[top:bottom, left:right]
            self.stability[top:bottom, left:right] = 0
        return hits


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
        
        self.previous_holes = current_holes
        return self.record_hits(new_hits)

    def record_hits(self, hits: List[BulletHole]) -> List[BulletHole]:
        """Highlight already-confirmed hit events without deduplicating by position."""
        current_time = time()
        self.new_hits = [(h, end_t) for h, end_t in self.new_hits if end_t > current_time]
        for hole in hits:
            self.new_hits.append((hole, current_time + self.hit_highlight_duration))
            logger.info(f"New hit detected at ({hole.x:.1f}, {hole.y:.1f}), ring {hole.score_ring}")
        return hits
    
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
    
    highlighted = [hole for hole, _ in highlighted_holes]
    
    # Draw target circle
    if target and draw_target:
        cv2.circle(output, (int(target.x), int(target.y)), int(target.radius),
                   color=(0, 255, 0), thickness=2, lineType=cv2.LINE_AA)
        cv2.circle(output, (int(target.x), int(target.y)), 3,
                   color=(0, 255, 0), thickness=-1)
    
    # Draw all non-highlighted holes in orange
    for hole in holes:
        if hole not in highlighted:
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
