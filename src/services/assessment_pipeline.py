"""Assessment pipeline that mirrors the thesis system architecture.

The pipeline owns the compute path only: video decoding, pose extraction,
feature calculation, model-enhanced feedback, rule fallback, and persistence
payload construction. HTTP routing and task scheduling live elsewhere.
"""

from __future__ import annotations

import json
import logging
import os
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from config.settings import get_pose_standard
from src.angle_calculator import AngleCalculator
from src.prompt_builder import PromptBuilder
from src.simple_evaluator import SimpleEvaluator
from src.stats_calculator import StatsCalculator


@dataclass
class AssessmentPipelineResult:
    # api_result 返回给前端展示，record_data 写入数据库归档。
    api_result: Dict[str, Any]
    record_data: Dict[str, Any]


class AssessmentPipeline:
    """Synchronous assessment workflow used inside a background thread."""

    def __init__(self, *, test_mode: bool = False) -> None:
        self.test_mode = test_mode
        self.feedback = os.getenv("YOGA_FEEDBACK", "rules").strip().lower()
        if self.feedback not in {"rules", "ollama", "qwen"}:
            raise ValueError("YOGA_FEEDBACK must be rules, ollama or qwen")

    def run(self, *, user_id: int, video_path: Path, original_filename: str,
            pose_name: str) -> AssessmentPipelineResult:
        if self.test_mode:
            return self._test_result(user_id, video_path, original_filename, pose_name)

        from src.pose_detector import PoseDetector
        from src.video_reader import VideoReader

        start = time.monotonic()
        reader = VideoReader()
        landmarks = []
        key_frame = None
        # Each clip owns a fresh tracker. Keep just the detected frame closest
        # to the declared midpoint for optional visual feedback.
        best_distance = float("inf")
        with closing(PoseDetector()) as detector, closing(reader.iter_frames(str(video_path))) as frames:
            for index, frame in enumerate(frames):
                points = detector.detect(frame)
                landmarks.append(points)
                distance = abs(index - reader.video_info["frame_count"] // 2)
                if points and distance < best_distance:
                    key_frame = frame
                    best_distance = distance
        if key_frame is None:
            raise ValueError("No valid body landmarks were detected in the video")

        height, width = key_frame.shape[:2]
        stats, stability = measure(landmarks, width / height)
        standard = get_pose_standard(pose_name)
        if not standard:
            raise ValueError("Unknown pose")
        result = self._evaluate(stats, stability, pose_name, standard, key_frame)
        result["detected_frames"] = sum(bool(frame) for frame in landmarks)
        result["frame_count"] = len(landmarks)
        record = self._build_record(
            user_id=user_id, video_path=video_path, original_filename=original_filename,
            pose_name=pose_name, video_info=reader.video_info, frame_count=len(landmarks),
            raw_stability=stability, api_result=result,
            processing_time=round(time.monotonic() - start, 2),
        )
        return AssessmentPipelineResult(api_result=result, record_data=record)

    def _evaluate(self, stats, stability, pose_name, standard, frame):
        if self.feedback != "rules":
            try:
                prompt = PromptBuilder().build(stats, stability, pose_name, standard)
                if self.feedback == "qwen":
                    from src.multimodal_client import MultimodalClient
                    client = MultimodalClient()
                    if not client.api_key:
                        raise ValueError("Missing QWEN_API_KEY")
                    reply = client.analyze_image_with_prompt(frame, prompt)
                else:
                    from src.ollama_client import OllamaClient
                    reply = OllamaClient().generate(prompt, frame)
                # Require the JSON contract requested by PromptBuilder. Never
                # turn unparseable model prose into a made-up default score.
                return normalize(json.loads(reply), stats, self.feedback)
            except Exception as error:
                logging.getLogger(__name__).warning(
                    "%s feedback unavailable (%s), using rules", self.feedback, type(error).__name__
                )
        return rule_result(stats, stability, pose_name, standard)

    @staticmethod
    def _build_record(
        *,
        user_id: int,
        video_path: Path,
        original_filename: str,
        pose_name: str,
        video_info: Dict[str, Any],
        frame_count: int,
        raw_stability: float,
        api_result: Dict[str, Any],
        processing_time: float,
    ) -> Dict[str, Any]:
        width = video_info.get("width", 0) if isinstance(video_info, dict) else 0
        height = video_info.get("height", 0) if isinstance(video_info, dict) else 0
        # 数据库记录保留视频元信息、评分、问题和建议，便于历史回看与排障。
        return {
            "user_id": user_id,
            "video_name": original_filename,
            "video_path": str(video_path),
            "pose_name": pose_name,
            "total_score": api_result["total_score"],
            "structure_score": api_result["structure_score"],
            "alignment_score": api_result["alignment_score"],
            "stability_score": api_result["stability_score"],
            "angle_data": api_result["angle_data"],
            "graph_data": {},
            "stability_rating": raw_stability,
            "problems": api_result["problems"],
            "suggestions": api_result["suggestions"],
            "annotated_video_path": None,
            "video_duration": video_info.get("duration") if isinstance(video_info, dict) else None,
            "video_fps": video_info.get("fps") if isinstance(video_info, dict) else None,
            "video_resolution": f"{width}x{height}",
            "frame_count": frame_count,
            "processing_time": processing_time,
            "model_used": api_result["model_used"],
        }

    @staticmethod
    def _test_result(
        user_id: int,
        video_path: Path,
        original_filename: str,
        pose_name: str,
    ) -> AssessmentPipelineResult:
        api_result = {
            "model_used": "test_mode",
            "total_score": 88.0,
            "structure_score": 34.0,
            "alignment_score": 28.0,
            "stability_score": 26.0,
            "angle_data": {
                "left_elbow": 170,
                "right_elbow": 168,
                "left_knee": 175,
                "right_knee": 174,
                "left_hip": 160,
                "right_hip": 161,
            },
            "problems": ["Test mode placeholder issue"],
            "suggestions": ["Test mode placeholder suggestion"],
        }
        record_data = {
            "user_id": user_id,
            "video_name": original_filename,
            "video_path": str(video_path),
            "pose_name": pose_name,
            "total_score": api_result["total_score"],
            "structure_score": api_result["structure_score"],
            "alignment_score": api_result["alignment_score"],
            "stability_score": api_result["stability_score"],
            "angle_data": api_result["angle_data"],
            "graph_data": {},
            "stability_rating": 9.33,
            "problems": api_result["problems"],
            "suggestions": api_result["suggestions"],
            "annotated_video_path": None,
            "video_duration": 0,
            "video_fps": 0,
            "video_resolution": "0x0",
            "frame_count": 0,
            "processing_time": 0,
            "model_used": "test_mode",
        }
        return AssessmentPipelineResult(api_result=api_result, record_data=record_data)


def measure(frames, aspect_ratio=1.0):
    """Compute angles in square units, motion in original normalized coordinates."""
    calculator = AngleCalculator()
    stats = StatsCalculator()
    # MediaPipe divides x by width and y by height. Undo the distortion.
    corrected = (
        [dict(point, x=point["x"] * aspect_ratio) for point in points] if points else None
        for points in frames
    )
    angles = stats.compute(calculator.compute_all(corrected))
    if not angles["mean"]:
        raise ValueError("No measurable angles")
    return angles, float(stats.compute_stability(frames))


def rule_result(stats, stability, pose_name, standard):
    output = SimpleEvaluator().evaluate(stats, stability, pose_name, standard)
    return normalize(output["data"], stats, "simple_evaluator")


def normalize(data, stats, source):
    """Preserve the three historical field names for existing clients."""
    score = data["score"]
    for name, maximum in (("accuracy", 40), ("stability", 30), ("coordination", 30)):
        value = score[name]
        if type(value) not in (int, float) or not 0 <= value <= maximum:
            raise ValueError(f"Invalid {name} score")
    total = score["accuracy"] + score["stability"] + score["coordination"]
    for key in ("problems", "suggestions"):
        if not isinstance(data[key], list) or not all(isinstance(v, str) for v in data[key]):
            raise ValueError(f"Invalid {key}")
    return {
        "model_used": source,
        "total_score": total,
        "structure_score": score["accuracy"],
        "alignment_score": score["stability"],
        "stability_score": score["coordination"],
        "angle_data": stats,
        "problems": data["problems"],
        "suggestions": data["suggestions"],
    }
