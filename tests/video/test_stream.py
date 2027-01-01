"""Generate a tiny clip locally. No recordings or model service required."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import cv2
import numpy as np

from src.services.assessment_pipeline import AssessmentPipeline
from src.video_reader import VideoReader


class Stream(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "clip.avi"
        out = cv2.VideoWriter(str(self.path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (96, 64))
        self.assertTrue(out.isOpened())
        try:
            for _ in range(5):
                out.write(np.full((64, 96, 3), (0, 0, 255), dtype=np.uint8))
        finally:
            out.release()

    def assess(self):
        with patch.dict("os.environ", YOGA_FEEDBACK="rules"):
            return AssessmentPipeline().run(user_id=1, video_path=self.path,
                                            original_filename="clip.avi", pose_name="Downward Dog")

    def test_rgb_and_close(self):
        reader = VideoReader()
        stream = reader.iter_frames(str(self.path))
        self.assertGreater(next(stream)[0, 0, 0], 240)
        stream.close()
        self.assertFalse(reader.cap.isOpened())

    def test_mediapipe_rejects_empty_scene(self):
        with self.assertRaisesRegex(ValueError, "No valid body"):
            self.assess()

    @patch("src.pose_detector.PoseDetector")
    def test_record_with_synthetic_landmarks(self, detector):
        detector.return_value.detect.return_value = [
            dict(id=i, x=x, y=y) for i, x, y in
            [(11, .3, .5), (23, .5, .3), (25, .7, .5), (27, .9, .7)]]
        result = self.assess()
        detector.return_value.close.assert_called_once()
        self.assertEqual(result.api_result["detected_frames"], 5)
        self.assertEqual(result.record_data["model_used"], "simple_evaluator")
        self.assertEqual(result.record_data["video_resolution"], "96x64")
