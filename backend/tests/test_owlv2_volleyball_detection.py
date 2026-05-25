import json
import os
import sys
import unittest
from pathlib import Path

import cv2

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.pose import _detect_ball_sparse_with_owlv2, _get_ball_model
from app.detector_settings import load_ball_detector_settings, save_ball_detector_settings
from app.volleyball_tracking import reset_ball_model_cache


class TestSparseVolleyballDetection(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        os.environ["SPORTSFORMAI_BALL_DETECTOR_BACKEND"] = "owlv2"
        cls._original_detector_settings = load_ball_detector_settings()
        save_ball_detector_settings(
            {
                "backend": "owlv2",
                "owlv2_confidence": 0.3,
                "grounding_dino_confidence": 0.32,
            }
        )
        reset_ball_model_cache()
        cls.project_root = Path(__file__).resolve().parents[2]
        cls.test_images_dir = cls.project_root / "test"
        cls.report_path = cls.test_images_dir / "owlv2_detection_results.json"
        cls.image_paths = sorted(cls.test_images_dir.glob("pic*.jpg"))
        if not cls.image_paths:
            raise AssertionError(f"No test images found in {cls.test_images_dir}")

        cls.detector_bundle = _get_ball_model()
        cls.results = []

    def test_detect_volleyball_on_test_images(self) -> None:
        self.assertEqual(
            len(self.image_paths),
            6,
            f"Expected 6 images, found {len(self.image_paths)}",
        )
        detected_count = 0

        for image_path in self.image_paths:
            with self.subTest(image=image_path.name):
                frame = cv2.imread(str(image_path))
                self.assertIsNotNone(frame, f"Failed to load image: {image_path}")
                frame_height, frame_width = frame.shape[:2]

                detection = _detect_ball_sparse_with_owlv2(
                    self.detector_bundle,
                    frame,
                    frame_width,
                    frame_height,
                )

                record = {
                    "image": image_path.name,
                    "detected": detection is not None,
                    "detection": detection,
                }
                self.results.append(record)

                if detection is None:
                    continue
                detected_count += 1
                self.assertIn("x", detection)
                self.assertIn("y", detection)
                self.assertIn("radius", detection)
                self.assertIn("confidence", detection)

                self.assertGreaterEqual(detection["x"], 0.0)
                self.assertGreaterEqual(detection["y"], 0.0)
                self.assertGreater(detection["radius"], 0.0)
                self.assertGreaterEqual(detection["confidence"], 0.0)
                self.assertLessEqual(detection["confidence"], 1.0)

        self.assertGreaterEqual(
            detected_count,
            3,
            f"Expected at least 3/6 detections, got {detected_count}/6",
        )

    @classmethod
    def tearDownClass(cls) -> None:
        payload = {
            "model": cls.detector_bundle.get("model_name", "unknown"),
            "images_tested": len(cls.image_paths),
            "detected_count": sum(
                1 for item in cls.results if bool(item.get("detected"))
            ),
            "detections": cls.results,
        }
        cls.report_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if cls._original_detector_settings is not None:
            save_ball_detector_settings(cls._original_detector_settings)
            reset_ball_model_cache()
        print(f"\nWrote detection report: {cls.report_path}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
