"""
Utility functions for Train Wagon Analysis System
"""

import os
import cv2
import numpy as np
import logging
from typing import List, Tuple, Optional

def ensure_dir(directory: str) -> str:
    """Ensure directory exists, create if not"""
    os.makedirs(directory, exist_ok=True)
    return directory

def validate_video_file(video_path: str) -> bool:
    """Validate if file is a valid video"""
    if not os.path.exists(video_path):
        return False
    
    try:
        cap = cv2.VideoCapture(video_path)
        ret = cap.isOpened()
        cap.release()
        return ret
    except:
        return False

def get_video_info(video_path: str) -> dict:
    """Get basic video information"""
    cap = cv2.VideoCapture(video_path)
    
    info = {
        'fps': int(cap.get(cv2.CAP_PROP_FPS)),
        'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        'duration': 0
    }
    
    if info['fps'] > 0:
        info['duration'] = info['frame_count'] / info['fps']
    
    cap.release()
    return info

def resize_frame(frame: np.ndarray, target_size: Tuple[int, int]) -> np.ndarray:
    """Resize frame maintaining aspect ratio"""
    if target_size is None:
        return frame
    
    h, w = frame.shape[:2]
    target_w, target_h = target_size
    
    # Calculate scaling factor
    scale = min(target_w / w, target_h / h)
    
    new_w = int(w * scale)
    new_h = int(h * scale)
    
    resized = cv2.resize(frame, (new_w, new_h))
    
    # Pad to target size if needed
    if new_w != target_w or new_h != target_h:
        padded = np.zeros((target_h, target_w, 3), dtype=np.uint8)
        y_offset = (target_h - new_h) // 2
        x_offset = (target_w - new_w) // 2
        padded[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized
        return padded
    
    return resized

def setup_logger(name: str, log_file: str = None, level: int = logging.INFO) -> logging.Logger:
    """Setup logger with file and console handlers"""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    
    # File handler
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        logger.addHandler(file_handler)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(formatter)
    if log_file:
        file_handler.setFormatter(formatter)
    
    logger.addHandler(console_handler)
    return logger