#!/usr/bin/env python3
"""Tests for automatic target zoom and stream processing."""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from targeting import (BulletHole, TargetCenter, TargetDetector, TargetingStreamProcessor,
                       draw_target_and_hits)


class AutoZoomTests(unittest.TestCase):
    def setUp(self):
        self.processor = TargetingStreamProcessor('test')
        self.frame = np.full((480, 640, 3), 255, dtype=np.uint8)

    def test_no_target_leaves_frame_unchanged(self):
        self.assertIs(self.processor.apply_zoom(self.frame, None), self.frame)

    def test_small_off_center_target_is_centered_and_zoom_is_capped(self):
        cv2.circle(self.frame, (450, 180), 20, (0, 0, 0), -1)
        target = TargetDetector().detect_target(self.frame)
        self.assertIsNotNone(target)

        with patch('targeting.stream_processor.cv2.resize', wraps=cv2.resize) as resize:
            result = self.processor.apply_zoom(self.frame, target)

        crop = resize.call_args.args[0]
        self.assertGreaterEqual(crop.shape[1], 640 / 3)
        self.assertGreaterEqual(crop.shape[0], 480 / 3)
        self.assertEqual(result.shape, self.frame.shape)
        detected = TargetDetector().detect_target(result)
        self.assertIsNotNone(detected)
        self.assertAlmostEqual(detected.x, 320, delta=3)
        self.assertAlmostEqual(detected.y, 240, delta=3)

    def test_zoom_finds_target_connected_to_larger_dark_background(self):
        cv2.rectangle(self.frame, (0, 0), (250, 479), (20, 20, 20), -1)
        cv2.rectangle(self.frame, (250, 239), (385, 241), (20, 20, 20), -1)
        cv2.circle(self.frame, (430, 240), 45, (0, 0, 0), -1)

        target = TargetDetector().detect_target(self.frame)
        self.assertIsNotNone(target)
        self.assertAlmostEqual(target.x, 430, delta=3)
        self.assertAlmostEqual(target.y, 240, delta=3)

        zoomed = self.processor.apply_zoom(self.frame, target)
        self.assertIsNot(zoomed, self.frame)
        self.assertEqual(zoomed.shape, self.frame.shape)

    def test_zoom_fits_outer_rings_and_clamps_at_frame_edge(self):
        target = TargetCenter(x=80, y=240, radius=40, confidence=1)
        with patch('targeting.stream_processor.cv2.resize', wraps=cv2.resize) as resize:
            self.processor.apply_zoom(self.frame, target)

        crop = resize.call_args.args[0]
        self.assertEqual(crop.shape[:2], (245, 327))
        self.assertTrue(np.shares_memory(crop, self.frame))
        self.assertEqual(crop.ctypes.data, self.frame[118:, :].ctypes.data)
        self.assertGreaterEqual(crop.shape[0], 2 * target.radius * 2.6)

    def test_large_target_is_not_zoomed(self):
        target = TargetCenter(x=320, y=240, radius=100, confidence=1)
        self.assertIs(self.processor.apply_zoom(self.frame, target), self.frame)

    def test_reference_target_is_detected_and_centered(self):
        image_path = os.path.join(os.path.dirname(__file__), 'refs', 'ilmapistoolitaulu.png')
        image = cv2.imread(image_path)
        self.assertIsNotNone(image)
        self.frame[60:240, 350:530] = cv2.resize(image, (180, 180))
        target = TargetDetector().detect_target(self.frame)
        self.assertIsNotNone(target)

        zoomed = self.processor.apply_zoom(self.frame, target)
        detected = TargetDetector().detect_target(zoomed)
        self.assertIsNotNone(detected)
        self.assertAlmostEqual(detected.x, 320, delta=5)
        self.assertAlmostEqual(detected.y, 240, delta=5)
        self.assertGreater(detected.radius, target.radius * 2)

    def test_stream_tracks_hits_in_original_coordinates(self):
        processor = self.processor
        processor.running = True
        frames = [self.frame.copy(), self.frame.copy()]

        def read_frame():
            frame = frames.pop(0)
            if not frames:
                processor.running = False
            return True, frame

        hole = BulletHole(x=300, y=240, radius=5, detected_time=0, score_ring=10)
        with patch('targeting.stream_processor.cv2.VideoCapture') as capture:
            capture.return_value.isOpened.return_value = True
            capture.return_value.read.side_effect = read_frame
            with patch('targeting.stream_processor.draw_target_and_hits',
                       wraps=draw_target_and_hits) as draw, \
                    patch.object(processor.detector, 'detect_target', side_effect=[
                        TargetCenter(300, 240, 20, 1),
                        TargetCenter(380, 240, 20, 1),
                    ]), patch.object(processor.change_detector, 'update',
                                     side_effect=[[], [hole]]) as update:
                processor._process_stream()

        self.assertEqual(processor.get_stats()['frames_processed'], 2)
        self.assertEqual(processor.get_stats()['new_hits'], 1)
        self.assertEqual(processor.get_frame().shape, self.frame.shape)
        self.assertEqual(update.call_count, 2)
        self.assertEqual(update.call_args.args[0].shape, self.frame.shape)
        self.assertTrue(all(call.kwargs['draw_target'] is False
                            for call in draw.call_args_list))
        capture.return_value.release.assert_called_once()

    def test_stream_reconnects_after_failed_frame_read(self):
        processor = self.processor
        processor.running = True
        first_capture = MagicMock()
        second_capture = MagicMock()
        first_capture.isOpened.return_value = True
        first_capture.read.return_value = (False, None)
        second_capture.isOpened.return_value = True

        def read_frame():
            processor.running = False
            return True, self.frame.copy()

        second_capture.read.side_effect = read_frame

        with patch('targeting.stream_processor.cv2.VideoCapture',
                   side_effect=[first_capture, second_capture]) as capture, \
                patch('targeting.stream_processor.time.sleep') as sleep, \
                patch.object(processor.detector, 'detect_target', return_value=None):
            processor._process_stream()

        self.assertEqual(capture.call_count, 2)
        first_capture.release.assert_called_once()
        second_capture.release.assert_called_once()
        sleep.assert_called_once_with(1)
        self.assertEqual(processor.get_stats()['frames_processed'], 1)


if __name__ == '__main__':
    unittest.main()
