#!/usr/bin/env python3
"""Tests for automatic target zoom and stream processing."""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from targeting import TargetCenter, TargetDetector, TargetingStreamProcessor, mjpeg_generator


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

    def test_stream_frame_processing_only_detects_and_zooms_target(self):
        target = TargetCenter(x=400, y=240, radius=20, confidence=1)
        zoomed = self.frame.copy()
        with patch.object(self.processor.detector, 'detect_target', return_value=target) as detect, \
                patch.object(self.processor, 'apply_zoom', return_value=zoomed) as zoom:
            self.processor._process_frame(self.frame)

        detect.assert_called_once_with(self.frame)
        zoom.assert_called_once_with(self.frame, target)
        np.testing.assert_array_equal(self.processor.get_frame(), zoomed)
        self.assertTrue(self.processor.get_stats()['target_detected'])
        self.assertEqual(self.processor.get_stats()['frames_processed'], 1)
        self.assertNotIn('new_hits', self.processor.get_stats())
        self.assertNotIn('holes_detected', self.processor.get_stats())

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

    def test_stream_reconnects_after_failed_frame_read(self):
        processor = self.processor
        processor.running = True
        first_capture = MagicMock()
        second_capture = MagicMock()
        first_capture.isOpened.return_value = True
        first_capture.read.side_effect = [(True, self.frame.copy()), (False, None)]
        second_capture.isOpened.return_value = True
        second_capture.read.return_value = (True, self.frame.copy())
        processed_frames = []

        def process_frame(frame):
            processed_frames.append(frame)
            if len(processed_frames) == 2:
                processor.running = False

        with patch('targeting.stream_processor.cv2.VideoCapture',
                   side_effect=[first_capture, second_capture]) as capture, \
                patch.object(processor, '_wait', return_value=True) as wait, \
                patch.object(processor, '_process_frame', side_effect=process_frame):
            processor._process_stream()

        self.assertEqual(capture.call_count, 2)
        first_capture.release.assert_called_once()
        second_capture.release.assert_called_once()
        wait.assert_called_once_with(1)
        self.assertEqual(len(processed_frames), 2)
        self.assertEqual(processor.state, 'stopped')

    def test_idle_camera_check_waits_30_seconds_then_starts_stream(self):
        processor = self.processor
        processor.running = True
        offline_capture = MagicMock()
        offline_capture.isOpened.return_value = False
        online_capture = MagicMock()
        online_capture.isOpened.return_value = True
        online_capture.read.return_value = (True, self.frame.copy())
        processed_states = []

        def process_frame(frame):
            processed_states.append(processor.state)
            processor.running = False

        with patch('targeting.stream_processor.cv2.VideoCapture',
                   side_effect=[offline_capture, online_capture]) as capture, \
                patch.object(processor, '_wait', return_value=True) as wait, \
                patch.object(processor, '_process_frame', side_effect=process_frame):
            processor._process_stream()

        self.assertEqual(capture.call_count, 2)
        offline_capture.release.assert_called_once()
        online_capture.release.assert_called_once()
        wait.assert_called_once_with(30)
        self.assertEqual(processed_states, ['streaming'])

    def test_disconnect_retry_timeout_returns_to_idle_for_30_seconds(self):
        processor = self.processor
        processor.running = True
        active_capture = MagicMock()
        active_capture.isOpened.return_value = True
        active_capture.read.side_effect = [(True, self.frame.copy()), (False, None)]
        idle_waits = []

        def wait_for_idle(seconds):
            idle_waits.append((seconds, processor.state))
            processor.running = False
            return False

        with patch('targeting.stream_processor.cv2.VideoCapture',
                   return_value=active_capture), \
                patch.object(processor, '_connect_for', return_value=None) as reconnect, \
                patch.object(processor, '_wait', side_effect=wait_for_idle), \
                patch.object(processor, '_process_frame'):
            processor._process_stream()

        reconnect.assert_called_once_with(60)
        self.assertEqual(idle_waits, [(30, 'idle')])
        active_capture.release.assert_called_once()

    def test_reconnect_attempts_stop_after_one_minute(self):
        processor = self.processor
        processor.running = True
        clock = [0.0]

        def advance_clock(seconds):
            clock[0] += seconds
            return True

        with patch('targeting.stream_processor.time.monotonic',
                   side_effect=lambda: clock[0]), \
                patch.object(processor, '_wait', side_effect=advance_clock) as wait, \
                patch.object(processor, '_open_capture', return_value=None) as open_capture:
            connection = processor._connect_for(60)

        self.assertIsNone(connection)
        self.assertEqual(clock[0], 60)
        self.assertEqual(wait.call_count, 60)
        self.assertEqual(open_capture.call_count, 59)

    def test_idle_mjpeg_stream_waits_for_a_frame(self):
        with patch.object(self.processor, 'is_running', side_effect=[True, False]), \
                patch.object(self.processor, 'get_frame', return_value=None), \
                patch('targeting.stream_processor.time.sleep') as sleep:
            self.assertEqual(list(mjpeg_generator(self.processor)), [])

        sleep.assert_called_once_with(0.05)


if __name__ == '__main__':
    unittest.main()
