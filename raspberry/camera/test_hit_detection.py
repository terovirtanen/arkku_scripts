#!/usr/bin/env python3
"""Tests for 4.5 mm hole detection on the reference target."""

import os
import sys
import unittest
from unittest.mock import patch

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from targeting import (HitChangeDetector, HitTracker, TargetCenter, TargetDetector,
                       TargetingStreamProcessor)


class HitDetectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.path.join(os.path.dirname(__file__), 'refs', 'ilmapistoolitaulu.png')
        cls.reference = cv2.imread(path)
        if cls.reference is None:
            raise RuntimeError(f"Cannot read reference target: {path}")

    def test_reference_rings_and_numbers_are_not_holes(self):
        detector = TargetDetector()
        for scale in (1, 0.5, 0.25, 0.16):
            with self.subTest(scale=scale):
                image = cv2.resize(self.reference, None, fx=scale, fy=scale)
                target = detector.detect_target(image)
                self.assertIsNotNone(target)
                self.assertEqual(detector.detect_bullet_holes(image, target), [])
                blurred = cv2.GaussianBlur(image, (0, 0), 1)
                self.assertEqual(detector.detect_bullet_holes(blurred, target), [])

    def test_hole_on_scoring_ring_at_multiple_sizes(self):
        detector = TargetDetector()
        for scale in (1, 0.5, 0.25, 0.16):
            with self.subTest(scale=scale):
                image = cv2.resize(self.reference, None, fx=scale, fy=scale)
                target = detector.detect_target(image)
                self.assertIsNotNone(target)
                x, y = round(target.x + 1.6 * target.radius), round(target.y)
                radius = round(target.radius * 0.0753)
                cv2.circle(image, (x, y), radius, (0, 0, 0), -1)
                holes = detector.detect_bullet_holes(image, target)
                self.assertEqual(len(holes), 1)
                self.assertAlmostEqual(holes[0].x, x, delta=2)
                self.assertAlmostEqual(holes[0].y, y, delta=2)
                self.assertEqual(holes[0].score_ring, 4)
                blurred = cv2.GaussianBlur(image, (0, 0), 1)
                self.assertEqual(len(detector.detect_bullet_holes(blurred, target)), 1)

    def test_dark_hole_in_dark_center_with_sufficient_contrast(self):
        image = np.full((600, 800, 3), 220, dtype=np.uint8)
        cv2.circle(image, (400, 300), 100, (75, 75, 75), -1)
        cv2.circle(image, (425, 300), 8, (0, 0, 0), -1)
        detector = TargetDetector()
        target = detector.detect_target(image)
        self.assertIsNotNone(target)
        holes = detector.detect_bullet_holes(image, target)
        self.assertEqual(len(holes), 1)
        self.assertAlmostEqual(holes[0].x, 425, delta=2)
        self.assertEqual(holes[0].score_ring, 9)

    def test_rejects_large_dark_spot_and_tracks_real_hole(self):
        image = np.full((600, 800, 3), 220, dtype=np.uint8)
        target = TargetCenter(400, 300, 100, 1)
        cv2.circle(image, (520, 300), 24, (0, 0, 0), -1)
        detector = TargetDetector()
        self.assertEqual(detector.detect_bullet_holes(image, target), [])

        cv2.circle(image, (300, 300), 8, (0, 0, 0), -1)
        holes = detector.detect_bullet_holes(image, target)
        self.assertEqual(len(holes), 1)
        tracker = HitTracker()
        self.assertEqual(len(tracker.update(holes)), 1)
        self.assertEqual(tracker.update(detector.detect_bullet_holes(image, target)), [])

    def test_stream_counts_new_hole_once(self):
        image = cv2.resize(self.reference, None, fx=0.5, fy=0.5)
        processor = TargetingStreamProcessor('test')
        target = processor.detector.detect_target(image)
        self.assertIsNotNone(target)
        x, y = round(target.x + 1.6 * target.radius), round(target.y)
        radius = round(target.radius * 0.0753)
        cv2.circle(image, (x, y), radius, (0, 0, 0), -1)
        with_hole = image.copy()
        cv2.circle(with_hole, (x + radius, y), radius, (0, 0, 0), -1)
        frames = [image, image.copy(), with_hole, with_hole.copy(),
                  with_hole.copy(), with_hole.copy()]
        processor.running = True

        def read_frame():
            frame = frames.pop(0)
            if not frames:
                processor.running = False
            return True, frame

        with patch('targeting.stream_processor.cv2.VideoCapture') as capture:
            capture.return_value.isOpened.return_value = True
            capture.return_value.read.side_effect = read_frame
            processor._process_stream()

        self.assertEqual(processor.get_stats()['frames_processed'], 6)
        self.assertEqual(processor.get_stats()['new_hits'], 1)
        self.assertEqual(processor.get_stats()['holes_detected'], 1)


class HitChangeTests(unittest.TestCase):
    def setUp(self):
        self.detector = HitChangeDetector()
        self.target = TargetCenter(400, 300, 100, 1)
        self.frame = np.full((600, 800, 3), 220, dtype=np.uint8)
        cv2.circle(self.frame, (400, 300), 100, (75, 75, 75), -1)
        cv2.circle(self.frame, (520, 300), 8, (0, 0, 0), -1)

    def test_existing_holes_are_baseline_and_expansion_is_new(self):
        self.assertEqual(self.detector.update(self.frame, self.target), [])
        self.assertEqual(self.detector.update(self.frame, self.target), [])
        changed = self.frame.copy()
        cv2.circle(changed, (527, 300), 8, (0, 0, 0), -1)
        self.assertEqual(self.detector.update(changed, self.target), [])
        self.assertEqual(self.detector.update(changed, self.target), [])
        hits = self.detector.update(changed, self.target)
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0].x, 530, delta=5)
        for _ in range(5):
            self.assertEqual(self.detector.update(changed, self.target), [])

        cv2.circle(changed, (534, 300), 8, (0, 0, 0), -1)
        for _ in range(2):
            self.assertEqual(self.detector.update(changed, self.target), [])
        self.assertEqual(len(self.detector.update(changed, self.target)), 1)

    def test_temporary_change_large_change_and_lighting_are_not_hits(self):
        self.detector.update(self.frame, self.target)
        changed = self.frame.copy()
        cv2.circle(changed, (300, 300), 8, (0, 0, 0), -1)
        self.assertEqual(self.detector.update(changed, self.target), [])
        self.assertEqual(self.detector.update(self.frame, self.target), [])
        large = self.frame.copy()
        cv2.rectangle(large, (200, 200), (350, 400), (0, 0, 0), -1)
        for _ in range(4):
            self.assertEqual(self.detector.update(large, self.target), [])
        bright = cv2.add(self.frame, np.full_like(self.frame, 15))
        for _ in range(4):
            self.assertEqual(self.detector.update(bright, self.target), [])

    def test_persistent_change_smaller_than_a_pellet_is_rejected(self):
        self.detector.update(self.frame, self.target)
        small_change = self.frame.copy()
        cv2.circle(small_change, (300, 300), 2, (0, 0, 0), -1)
        for _ in range(6):
            self.assertEqual(self.detector.update(small_change, self.target), [])

    def test_persistent_small_hit_sized_change_is_detected(self):
        self.detector.update(self.frame, self.target)
        small_hit = self.frame.copy()
        cv2.circle(small_hit, (300, 300), 4, (0, 0, 0), -1)
        self.assertEqual(self.detector.update(small_hit, self.target), [])
        self.assertEqual(self.detector.update(small_hit, self.target), [])
        hits = self.detector.update(small_hit, self.target)
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0].x, 300, delta=2)
        self.assertAlmostEqual(hits[0].y, 300, delta=2)

    def test_expansion_at_same_center_and_lost_target(self):
        self.detector.update(self.frame, self.target)
        changed = self.frame.copy()
        cv2.circle(changed, (520, 300), 11, (0, 0, 0), -1)
        self.assertEqual(self.detector.update(changed, self.target), [])
        self.assertEqual(self.detector.update(changed, self.target), [])
        self.detector.reset_pending()
        self.assertEqual(self.detector.update(changed, self.target), [])
        self.assertEqual(self.detector.update(changed, self.target), [])
        self.assertEqual(len(self.detector.update(changed, self.target)), 1)
        self.assertEqual(self.detector.update(changed, self.target), [])

    def test_target_translation_is_aligned(self):
        self.detector.update(self.frame, self.target)
        shifted = cv2.warpAffine(self.frame, np.float32([[1, 0, 4], [0, 1, -3]]),
                                 (800, 600), borderValue=(220, 220, 220))
        moved_target = TargetCenter(404, 297, 100, 1)
        for _ in range(4):
            self.assertEqual(self.detector.update(shifted, moved_target), [])
        cv2.circle(shifted, (304, 297), 8, (0, 0, 0), -1)
        for _ in range(2):
            self.assertEqual(self.detector.update(shifted, moved_target), [])
        hits = self.detector.update(shifted, moved_target)
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0].x, 304, delta=2)

    def test_change_outside_circular_paper_is_rejected(self):
        self.detector.update(self.frame, self.target)
        outside = self.frame.copy()
        cv2.circle(outside, (160, 80), 8, (0, 0, 0), -1)
        for _ in range(5):
            self.assertEqual(self.detector.update(outside, self.target), [])


if __name__ == '__main__':
    unittest.main()
