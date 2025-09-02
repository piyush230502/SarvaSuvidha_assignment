"""
Component Detector Module
Handles detection of doors and door states (open/closed) in train images
"""

import cv2
import numpy as np
import logging
from typing import List, Tuple, Dict
from dataclasses import dataclass

@dataclass
class DetectedComponent:
    """Data class for detected components"""
    component_type: str
    bbox: Tuple[int, int, int, int]  # x, y, width, height
    confidence: float
    state: str = None  # For doors: 'open' or 'closed'

class ComponentDetector:
    """Detector for train components like doors"""
    
    def __init__(self, config: Dict = None):
        """
        Initialize ComponentDetector
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or self._default_config()
        self.logger = logging.getLogger(__name__)
        
    def _default_config(self) -> Dict:
        """Default configuration for component detection"""
        return {
            'door_detection': {
                'min_door_area': 1000,  # Minimum area for door detection
                'max_door_area': 50000, # Maximum area for door detection
                'aspect_ratio_range': (0.3, 3.0),  # Width/height ratio range
                'edge_threshold': (50, 150),  # Canny edge detection thresholds
                'contour_approximation': 0.02,  # Contour approximation accuracy
            },
            'door_state_detection': {
                'open_door_threshold': 0.6,  # Threshold for open door detection
                'darkness_threshold': 80,    # Threshold for dark regions (open doors)
            }
        }
    
    def detect_doors(self, image: np.ndarray) -> List[DetectedComponent]:
        """
        Detect doors in the image using contour analysis
        
        Args:
            image: Input image (BGR format)
            
        Returns:
            List of detected doors
        """
        if image is None or image.size == 0:
            return []
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Edge detection
        edges = cv2.Canny(
            blurred, 
            self.config['door_detection']['edge_threshold'][0],
            self.config['door_detection']['edge_threshold'][1]
        )
        
        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        detected_doors = []
        
        for contour in contours:
            # Calculate contour properties
            area = cv2.contourArea(contour)
            
            # Filter by area
            if (area < self.config['door_detection']['min_door_area'] or 
                area > self.config['door_detection']['max_door_area']):
                continue
            
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(contour)
            
            # Calculate aspect ratio
            aspect_ratio = w / h if h > 0 else 0
            
            # Filter by aspect ratio
            if not (self.config['door_detection']['aspect_ratio_range'][0] <= 
                   aspect_ratio <= 
                   self.config['door_detection']['aspect_ratio_range'][1]):
                continue
            
            # Additional geometric checks
            if self._is_door_like_shape(contour, x, y, w, h):
                # Determine door state
                door_state = self._classify_door_state(gray[y:y+h, x:x+w])
                
                door = DetectedComponent(
                    component_type='door',
                    bbox=(x, y, w, h),
                    confidence=self._calculate_door_confidence(contour, aspect_ratio, area),
                    state=door_state
                )
                
                detected_doors.append(door)
        
        self.logger.info(f"Detected {len(detected_doors)} doors")
        return detected_doors
    
    def _is_door_like_shape(self, contour: np.ndarray, x: int, y: int, w: int, h: int) -> bool:
        """
        Check if contour has door-like geometric properties
        
        Args:
            contour: OpenCV contour
            x, y, w, h: Bounding rectangle coordinates
            
        Returns:
            True if shape is door-like
        """
        # Check contour approximation
        epsilon = self.config['door_detection']['contour_approximation'] * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
        
        # Doors typically have 4-8 vertices when approximated
        if len(approx) < 4 or len(approx) > 8:
            return False
        
        # Check if contour fills a reasonable portion of its bounding rectangle
        contour_area = cv2.contourArea(contour)
        bbox_area = w * h
        fill_ratio = contour_area / bbox_area if bbox_area > 0 else 0
        
        # Doors should fill 30-90% of their bounding rectangle
        return 0.3 <= fill_ratio <= 0.9
    
    def _classify_door_state(self, door_roi: np.ndarray) -> str:
        """
        Classify door state as open or closed
        
        Args:
            door_roi: Region of interest containing the door
            
        Returns:
            'open' or 'closed'
        """
        if door_roi is None or door_roi.size == 0:
            return 'unknown'
        
        # Calculate average brightness
        avg_brightness = np.mean(door_roi)
        
        # Calculate darkness ratio (for detecting open doors/windows)
        dark_pixels = np.sum(door_roi < self.config['door_state_detection']['darkness_threshold'])
        total_pixels = door_roi.size
        darkness_ratio = dark_pixels / total_pixels if total_pixels > 0 else 0
        
        # Open doors/windows typically have more dark regions
        if darkness_ratio > self.config['door_state_detection']['open_door_threshold']:
            return 'open'
        else:
            return 'closed'
    
    def _calculate_door_confidence(self, contour: np.ndarray, aspect_ratio: float, area: float) -> float:
        """
        Calculate confidence score for door detection
        
        Args:
            contour: OpenCV contour
            aspect_ratio: Width/height ratio
            area: Contour area
            
        Returns:
            Confidence score between 0 and 1
        """
        confidence = 0.5  # Base confidence
        
        # Bonus for good aspect ratio (doors are typically taller than wide)
        ideal_aspect_ratio = 0.5  # Height twice the width
        aspect_penalty = abs(aspect_ratio - ideal_aspect_ratio) / ideal_aspect_ratio
        confidence += max(0, 0.3 * (1 - aspect_penalty))
        
        # Bonus for reasonable area
        ideal_area_range = (3000, 15000)
        if ideal_area_range[0] <= area <= ideal_area_range[1]:
            confidence += 0.2
        
        return min(1.0, confidence)
    
    def annotate_detections(self, image: np.ndarray, detections: List[DetectedComponent]) -> np.ndarray:
        """
        Annotate image with detection results
        
        Args:
            image: Input image
            detections: List of detected components
            
        Returns:
            Annotated image
        """
        annotated = image.copy()
        
        for detection in detections:
            x, y, w, h = detection.bbox
            
            # Choose color based on component type and state
            if detection.component_type == 'door':
                if detection.state == 'open':
                    color = (0, 255, 0)  # Green for open doors
                    label = f"Door: Open ({detection.confidence:.2f})"
                elif detection.state == 'closed':
                    color = (0, 0, 255)  # Red for closed doors
                    label = f"Door: Closed ({detection.confidence:.2f})"
                else:
                    color = (255, 0, 0)  # Blue for unknown state
                    label = f"Door: Unknown ({detection.confidence:.2f})"
            else:
                color = (255, 255, 0)  # Cyan for other components
                label = f"{detection.component_type} ({detection.confidence:.2f})"
            
            # Draw bounding box
            cv2.rectangle(annotated, (x, y), (x + w, y + h), color, 2)
            
            # Draw label
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(
                annotated, 
                (x, y - label_size[1] - 10), 
                (x + label_size[0], y), 
                color, 
                -1
            )
            cv2.putText(
                annotated, 
                label, 
                (x, y - 5), 
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.6, 
                (255, 255, 255), 
                2
            )
        
        return annotated
    
    def process_frame_batch(self, frame_paths: List[str], output_dir: str) -> Dict:
        """
        Process a batch of frames for component detection
        
        Args:
            frame_paths: List of frame image paths
            output_dir: Output directory for annotated images
            
        Returns:
            Processing results dictionary
        """
        results = {
            'total_frames': len(frame_paths),
            'processed_frames': 0,
            'total_detections': 0,
            'detection_summary': {
                'doors_open': 0,
                'doors_closed': 0,
                'doors_unknown': 0
            },
            'annotated_paths': []
        }
        
        for frame_path in frame_paths:
            try:
                # Load image
                image = cv2.imread(frame_path)
                if image is None:
                    self.logger.warning(f"Cannot load image: {frame_path}")
                    continue
                
                # Detect components
                detections = self.detect_doors(image)
                
                # Update results
                results['processed_frames'] += 1
                results['total_detections'] += len(detections)
                
                for detection in detections:
                    if detection.component_type == 'door':
                        if detection.state == 'open':
                            results['detection_summary']['doors_open'] += 1
                        elif detection.state == 'closed':
                            results['detection_summary']['doors_closed'] += 1
                        else:
                            results['detection_summary']['doors_unknown'] += 1
                
                # Annotate and save if there are detections
                if detections:
                    annotated = self.annotate_detections(image, detections)
                    
                    # Create output path
                    filename = os.path.basename(frame_path)
                    name, ext = os.path.splitext(filename)
                    output_path = os.path.join(output_dir, f"{name}_annotated{ext}")
                    
                    cv2.imwrite(output_path, annotated)
                    results['annotated_paths'].append(output_path)
                
            except Exception as e:
                self.logger.error(f"Error processing frame {frame_path}: {str(e)}")
        
        return results