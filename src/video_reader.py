"""
视频读取模块
负责视频文件的读取、信息提取和质量检查
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Iterator, Tuple, List, Optional
import os

from config.settings import VIDEO_CONFIG


class VideoReader:
    """视频读取器类"""
    
    def __init__(self):
        self.cap = None
        self.video_info = {}
    
    def read(self, video_path: str) -> Tuple[dict, List[np.ndarray]]:
        """Keep the list API for scripts that need every frame."""
        frames = list(self.iter_frames(video_path))
        self._quality_check(frames)
        return self.video_info, frames

    def iter_frames(self, video_path: str) -> Iterator[np.ndarray]:
        """Stream RGB frames and close the decoder on failure or generator close."""
        path = Path(video_path)
        if not path.is_file():
            raise FileNotFoundError("Video file not found")
        if path.suffix.lower() not in VIDEO_CONFIG["supported_formats"]:
            raise ValueError("Unsupported video format")
        if path.stat().st_size > VIDEO_CONFIG["max_size_mb"] * 1024**2:
            raise ValueError("Video is too large")
        self.cap = cv2.VideoCapture(str(path))
        try:
            if not self.cap.isOpened():
                raise ValueError("Cannot decode this video")
            self.video_info = self._extract_info()
            fps = self.video_info["fps"]
            if not np.isfinite(fps) or fps <= 0:
                raise ValueError("Invalid frame rate")
            if self.video_info["duration"] > VIDEO_CONFIG["max_duration_sec"]:
                raise ValueError("Video exceeds 120 seconds")
            count = 0
            while True:
                ok, frame = self.cap.read()
                if not ok:
                    break
                count += 1
                if count > 14400 or count > fps * VIDEO_CONFIG["max_duration_sec"] + 1:
                    raise ValueError("Video exceeds frame or duration limit")
                yield cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            if not count:
                raise ValueError("Video contains no frames")
            self.video_info.update(frame_count=count, duration=count / fps)
        finally:
            self.cap.release()

    def _extract_info(self) -> dict:
        """提取视频基本信息"""
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = frame_count / fps if fps > 0 else 0
        
        return {
            "fps": fps,
            "frame_count": frame_count,
            "width": width,
            "height": height,
            "duration": duration,
            "resolution": f"{width}x{height}"
        }
    
    def _quality_check(self, frames: List[np.ndarray]):
        """
        视频质量检查
        
        检查内容:
        1. 亮度是否合适
        2. 是否过于模糊
        3. 是否有人体
        """
        if len(frames) == 0:
            raise ValueError("视频中没有帧")
        
        # 采样几帧进行检测
        sample_indices = [0, len(frames)//2, -1]
        sample_frames = [frames[i] for i in sample_indices if i < len(frames)]
        
        for frame in sample_frames:
            # 亮度检查
            brightness = np.mean(frame)
            if brightness < 30:
                print(f"警告: 视频过暗 (亮度: {brightness:.1f})")
            elif brightness > 230:
                print(f"警告: 视频过亮 (亮度: {brightness:.1f})")
            
            # 模糊度检查 (使用Laplacian方差)
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
            if blur_score < 50:
                print(f"警告: 视频可能模糊 (清晰度: {blur_score:.1f})")
        
        # 人体检测需要关键点检测模块,这里先做基本检查
        if len(frames) < 10:
            print(f"警告: 视频帧数较少 ({len(frames)}帧), 可能影响评估效果")
    
    def get_frame_at(self, frame_index: int) -> Optional[np.ndarray]:
        """获取指定索引的帧"""
        if self.cap is None or not self.cap.isOpened():
            return None
        
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        ret, frame = self.cap.read()
        if ret:
            return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return None
