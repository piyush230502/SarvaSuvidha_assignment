"""
Video Processor Module for Train Wagon Analysis
Handles video splitting, coach detection, and frame extraction
"""

import cv2
import numpy as np
import os
import logging
from typing import List, Tuple, Dict
from pathlib import Path
import time

class VideoProcessor:
    """Main class for processing train videos and extracting coach segments"""
    
    def __init__(self, config: Dict = None):
        """
        Initialize VideoProcessor with configuration
        
        Args:
            config: Configuration dictionary with processing parameters
        """
        self.config = config or self._default_config()
        self.setup_logging()
        
    def _default_config(self) -> Dict:
        """Default configuration for video processing"""
        return {
            'min_coach_length': 100,  # Minimum pixels for a coach
            'max_coach_length': 1000, # Maximum pixels for a coach
            'movement_threshold': 30,  # Threshold for motion detection
            'coach_gap_threshold': 50, # Gap between coaches
            'cpu_friendly_resize': (640, 480),  # Resize for CPU processing
            'frame_skip': 2,  # Skip frames for performance
            'output_format': 'mp4'
        }
    
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('train_processor.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def load_video(self, video_path: str) -> cv2.VideoCapture:
        """
        Load video file and validate
        
        Args:
            video_path: Path to input video file
            
        Returns:
            cv2.VideoCapture object
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        # Get video properties
        self.fps = int(cap.get(cv2.CAP_PROP_FPS))
        self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        self.logger.info(f"Video loaded: {self.width}x{self.height}, {self.fps} FPS, {self.total_frames} frames")
        return cap
    
    def detect_motion_regions(self, cap: cv2.VideoCapture) -> List[Tuple[int, int]]:
        """
        Detect regions with significant motion to identify coach boundaries
        
        Args:
            cap: OpenCV VideoCapture object
            
        Returns:
            List of (start_frame, end_frame) tuples for each coach
        """
        self.logger.info("Detecting motion regions for coach segmentation...")
        
        # Initialize background subtractor for motion detection
        back_sub = cv2.createBackgroundSubtractorMOG2(detectShadows=True)
        
        motion_timeline = []
        frame_count = 0
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Reset to beginning
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Skip frames for performance
            if frame_count % self.config['frame_skip'] != 0:
                frame_count += 1
                continue
            
            # Resize for CPU-friendly processing
            if self.config['cpu_friendly_resize']:
                frame = cv2.resize(frame, self.config['cpu_friendly_resize'])
            
            # Apply background subtraction
            fg_mask = back_sub.apply(frame)
            
            # Calculate motion intensity
            motion_pixels = cv2.countNonZero(fg_mask)
            motion_intensity = motion_pixels / (frame.shape[0] * frame.shape[1])
            
            motion_timeline.append({
                'frame': frame_count,
                'motion': motion_intensity,
                'timestamp': frame_count / self.fps
            })
            
            frame_count += 1
            
            # Progress indication
            if frame_count % 100 == 0:
                progress = (frame_count / self.total_frames) * 100
                self.logger.info(f"Motion analysis progress: {progress:.1f}%")
        
        # Analyze motion timeline to find coach boundaries
        coach_segments = self._analyze_motion_timeline(motion_timeline)
        
        self.logger.info(f"Detected {len(coach_segments)} coach segments")
        return coach_segments
    
    def _analyze_motion_timeline(self, motion_timeline: List[Dict]) -> List[Tuple[int, int]]:
        """
        Analyze motion timeline to identify coach segments
        
        Args:
            motion_timeline: List of motion data per frame
            
        Returns:
            List of (start_frame, end_frame) tuples
        """
        if not motion_timeline:
            return []
        
        # Smooth motion data
        motion_values = [m['motion'] for m in motion_timeline]
        smoothed_motion = self._smooth_signal(motion_values, window_size=5)
        
        # Find motion peaks and valleys
        threshold = np.mean(smoothed_motion) + np.std(smoothed_motion) * 0.5
        
        segments = []
        in_segment = False
        segment_start = 0
        
        for i, motion in enumerate(smoothed_motion):
            frame_num = motion_timeline[i]['frame']
            
            if motion > threshold and not in_segment:
                # Start of a new segment
                segment_start = frame_num
                in_segment = True
            elif motion <= threshold and in_segment:
                # End of current segment
                segment_end = frame_num
                
                # Validate segment length
                segment_duration = segment_end - segment_start
                if segment_duration > self.config['min_coach_length']:
                    segments.append((segment_start, segment_end))
                
                in_segment = False
        
        # Handle case where video ends while in a segment
        if in_segment:
            segments.append((segment_start, motion_timeline[-1]['frame']))
        
        return segments
    
    def _smooth_signal(self, signal: List[float], window_size: int = 5) -> List[float]:
        """Apply simple moving average smoothing"""
        if len(signal) < window_size:
            return signal
        
        smoothed = []
        for i in range(len(signal)):
            start_idx = max(0, i - window_size // 2)
            end_idx = min(len(signal), i + window_size // 2 + 1)
            smoothed.append(np.mean(signal[start_idx:end_idx]))
        
        return smoothed
    
    def split_video_by_segments(self, video_path: str, segments: List[Tuple[int, int]], 
                              output_dir: str, video_id: str = "12309") -> List[str]:
        """
        Split video into coach segments
        
        Args:
            video_path: Path to input video
            segments: List of (start_frame, end_frame) tuples
            output_dir: Output directory
            video_id: Video identifier for naming
            
        Returns:
            List of output video paths
        """
        self.logger.info(f"Splitting video into {len(segments)} segments...")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")
        
        output_paths = []
        
        for i, (start_frame, end_frame) in enumerate(segments):
            coach_num = i + 1
            
            # Create coach directory
            coach_dir = os.path.join(output_dir, f"{video_id}_{coach_num}")
            os.makedirs(coach_dir, exist_ok=True)
            
            # Output video path
            output_video = os.path.join(coach_dir, f"{video_id}_{coach_num}.mp4")
            
            # Setup video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_video, fourcc, self.fps, (self.width, self.height))
            
            # Extract and write frames
            cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
            
            for frame_idx in range(start_frame, end_frame):
                ret, frame = cap.read()
                if not ret:
                    break
                out.write(frame)
            
            out.release()
            output_paths.append(output_video)
            
            self.logger.info(f"Created coach segment: {output_video}")
        
        cap.release()
        return output_paths
    
    def extract_frames_from_segments(self, segment_videos: List[str]) -> Dict[str, List[str]]:
        """
        Extract frames from each coach segment
        
        Args:
            segment_videos: List of coach video paths
            
        Returns:
            Dictionary mapping coach_id to list of frame paths
        """
        self.logger.info("Extracting frames from coach segments...")
        
        frame_paths = {}
        
        for video_path in segment_videos:
            coach_dir = os.path.dirname(video_path)
            coach_id = os.path.basename(coach_dir)
            
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                self.logger.warning(f"Cannot open segment video: {video_path}")
                continue
            
            frames = []
            frame_count = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Save every nth frame to manage storage
                if frame_count % 10 == 0:  # Save every 10th frame
                    frame_filename = f"{coach_id}_{frame_count}.jpg"
                    frame_path = os.path.join(coach_dir, frame_filename)
                    
                    cv2.imwrite(frame_path, frame)
                    frames.append(frame_path)
                
                frame_count += 1
            
            cap.release()
            frame_paths[coach_id] = frames
            
            self.logger.info(f"Extracted {len(frames)} frames for {coach_id}")
        
        return frame_paths
    
    def process_video(self, video_path: str, output_dir: str, video_id: str = None) -> Dict:
        """
        Main processing pipeline
        
        Args:
            video_path: Input video path
            output_dir: Output directory
            video_id: Video identifier
            
        Returns:
            Processing results dictionary
        """
        start_time = time.time()
        
        if video_id is None:
            video_id = Path(video_path).stem
        
        self.logger.info(f"Starting video processing: {video_path}")
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        try:
            # Load video
            cap = self.load_video(video_path)
            
            # Detect coach segments
            segments = self.detect_motion_regions(cap)
            cap.release()
            
            if not segments:
                raise ValueError("No coach segments detected")
            
            # Split video into segments
            segment_videos = self.split_video_by_segments(
                video_path, segments, output_dir, video_id
            )
            
            # Extract frames
            frame_paths = self.extract_frames_from_segments(segment_videos)
            
            processing_time = time.time() - start_time
            
            results = {
                'video_id': video_id,
                'coach_count': len(segments),
                'segments': segments,
                'segment_videos': segment_videos,
                'frame_paths': frame_paths,
                'processing_time': processing_time,
                'success': True
            }
            
            self.logger.info(f"Processing completed successfully in {processing_time:.2f} seconds")
            return results
            
        except Exception as e:
            self.logger.error(f"Processing failed: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'video_id': video_id
            }