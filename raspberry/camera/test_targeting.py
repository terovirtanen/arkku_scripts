#!/usr/bin/env python3
"""
Test script for targeting system components
Tests target detection logic without needing a live camera
"""

import sys
import os
import cv2
import numpy as np

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from targeting import TargetDetector, HitTracker, draw_target_and_hits
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def create_test_target_image(width=640, height=480):
    """Create a test image with a fake ammunta-taulu (target)"""
    # Cream/beige background
    img = np.ones((height, width, 3), dtype=np.uint8) * 220
    img[:, :, 0] = 230  # B
    img[:, :, 1] = 220  # G
    img[:, :, 2] = 200  # R (more beige)
    
    # Draw concentric circles (target rings)
    center = (width // 2, height // 2)
    base_radius = 150
    
    # Draw light gray rings first
    for i in range(1, 7):
        radius = int(base_radius * (1 - i * 0.15))
        cv2.circle(img, center, radius, (200, 200, 200), 2)
    
    # Draw black center area (target)
    cv2.circle(img, center, int(base_radius * 0.3), (75, 75, 75), -1)
    
    # Draw some bullet holes (very dark spots)
    hole_positions = [
        (center[0] - 10, center[1] - 5, 4),
        (center[0] + 15, center[1] + 10, 4),
        (center[0] - 20, center[1] + 25, 4),
        (center[0] + 30, center[1] - 15, 4),
    ]
    
    for x, y, r in hole_positions:
        cv2.circle(img, (int(x), int(y)), int(r), (0, 0, 0), -1)
    
    return img


def test_target_detection():
    """Test target detection"""
    print("\n" + "="*60)
    print("TARGET DETECTION TEST")
    print("="*60)
    
    # Create test image
    test_img = create_test_target_image()
    print("\n1. Created test target image (640x480)")
    
    # Create detector
    detector = TargetDetector()
    print("2. Initialized TargetDetector")
    
    # Detect target
    target = detector.detect_target(test_img)
    
    if target:
        print(f"\n✓ Target detected!")
        print(f"   Center: ({target.x:.1f}, {target.y:.1f})")
        print(f"   Radius: {target.radius:.1f}")
        print(f"   Confidence: {target.confidence:.2f}")
    else:
        print("\n✗ Target not detected")
        return False
    
    # Detect bullet holes
    holes = detector.detect_bullet_holes(test_img, target)
    
    print(f"\n3. Detected {len(holes)} bullet hole(s)")
    for i, hole in enumerate(holes):
        print(f"   Hole {i+1}: ({hole.x:.1f}, {hole.y:.1f}), " 
              f"radius={hole.radius:.1f}, ring={hole.score_ring}")
    if len(holes) != 4:
        print("✗ Expected four distinct holes")
        return False

    return target, holes


def test_hit_tracking():
    """Test hit tracking"""
    print("\n" + "="*60)
    print("HIT TRACKING TEST")
    print("="*60)
    
    # Create tracker
    tracker = HitTracker(hit_highlight_duration=7.0)
    print("1. Initialized HitTracker (7s highlight duration)")
    
    # Simulate bullet holes from detector
    from targeting import BulletHole
    holes_frame1 = [
        BulletHole(x=320, y=240, radius=2.5, detected_time=0, score_ring=10),
        BulletHole(x=330, y=250, radius=2, detected_time=0, score_ring=8),
    ]
    
    # First frame: should detect all as new
    new_hits = tracker.update(holes_frame1)
    print(f"\n2. Frame 1: Detected {len(new_hits)} new hits")
    for hole in new_hits:
        print(f"   New hit: ({hole.x:.1f}, {hole.y:.1f}), ring={hole.score_ring}")
    
    # Second frame: same holes (no new hits)
    new_hits = tracker.update(holes_frame1)
    print(f"\n3. Frame 2 (same holes): Detected {len(new_hits)} new hits")
    
    # Third frame: add new hole
    holes_frame3 = holes_frame1 + [
        BulletHole(x=310, y=270, radius=2, detected_time=0, score_ring=6),
    ]
    new_hits = tracker.update(holes_frame3)
    print(f"\n4. Frame 3 (new hole added): Detected {len(new_hits)} new hits")
    for hole in new_hits:
        print(f"   New hit: ({hole.x:.1f}, {hole.y:.1f}), ring={hole.score_ring}")
    
    # Check highlighted holes
    highlighted = tracker.get_highlighted_holes()
    print(f"\n5. Currently highlighted: {len(highlighted)} holes")
    
    return True


def test_drawing():
    """Test annotation drawing"""
    print("\n" + "="*60)
    print("ANNOTATION DRAWING TEST")
    print("="*60)
    
    # Create test image
    test_img = create_test_target_image()
    print("1. Created test image")
    
    # Create detector and detect
    detector = TargetDetector()
    target = detector.detect_target(test_img)
    holes = detector.detect_bullet_holes(test_img, target)
    
    if not target:
        print("Cannot test drawing without detected target")
        return False
    
    print(f"2. Detected target: center=({target.x:.1f}, {target.y:.1f})")
    print(f"3. Detected {len(holes)} holes")
    
    # Simulate some highlighted holes
    highlighted = [(hole, 1.0) for hole in holes[:1]]
    
    # Draw
    annotated = draw_target_and_hits(test_img, target, holes, highlighted)
    
    print(f"4. Drew annotations on image")
    print(f"   - Target circle (green)")
    print(f"   - All holes (orange with score)")
    print(f"   - Highlighted holes (red): {len(highlighted)}")
    
    return True


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("TARGETING SYSTEM - COMPONENT TEST")
    print("="*60)
    
    all_pass = True
    
    try:
        result = test_target_detection()
        if not result:
            all_pass = False
        
        if test_hit_tracking():
            pass
        else:
            all_pass = False
        
        if test_drawing():
            pass
        else:
            all_pass = False
        
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        all_pass = False
    
    print("\n" + "="*60)
    if all_pass:
        print("✅ ALL TESTS PASSED!")
    else:
        print("❌ SOME TESTS FAILED")
    print("="*60 + "\n")
    
    return 0 if all_pass else 1


if __name__ == '__main__':
    sys.exit(main())
