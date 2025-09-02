"""
Report Generator Module
Creates comprehensive coverage reports with minimal image sets
"""

import os
import cv2
import numpy as np
from typing import List, Dict, Tuple
from pathlib import Path
import logging
from datetime import datetime
from fpdf import FPDF
import matplotlib.pyplot as plt
from dataclasses import dataclass

@dataclass
class CoverageImage:
    """Data class for coverage analysis images"""
    path: str
    frame_number: int
    coverage_score: float
    position_x: float  # Normalized position in video (0-1)
    similarity_to_previous: float

class ReportGenerator:
    """Generates coverage reports and selects minimal image sets"""
    
    def __init__(self, config: Dict = None):
        """Initialize ReportGenerator"""
        self.config = config or self._default_config()
        self.logger = logging.getLogger(__name__)
        
    def _default_config(self) -> Dict:
        """Default configuration for report generation"""
        return {
            'coverage_analysis': {
                'similarity_threshold': 0.8,  # Threshold for image similarity
                'min_coverage_images': 5,     # Minimum images for full coverage
                'max_coverage_images': 15,    # Maximum images for full coverage
                'overlap_tolerance': 0.1,     # Allowed overlap between images
            },
            'report_settings': {
                'page_size': 'A4',
                'images_per_page': 4,
                'include_thumbnails': True,
                'include_statistics': True,
            }
        }
    
    def analyze_frame_coverage(self, frame_paths: List[str]) -> List[CoverageImage]:
        """
        Analyze frames to select minimal set for full wagon coverage
        
        Args:
            frame_paths: List of frame image paths
            
        Returns:
            List of selected coverage images
        """
        self.logger.info(f"Analyzing coverage for {len(frame_paths)} frames")
        
        if not frame_paths:
            return []
        
        coverage_images = []
        
        # Process frames in order
        previous_features = None
        
        for i, frame_path in enumerate(frame_paths):
            try:
                # Load image
                image = cv2.imread(frame_path)
                if image is None:
                    continue
                
                # Extract features for similarity comparison
                features = self._extract_image_features(image)
                
                # Calculate similarity to previous frame
                similarity = 0.0
                if previous_features is not None:
                    similarity = self._calculate_similarity(features, previous_features)
                
                # Calculate coverage score (how much new information this frame provides)
                coverage_score = self._calculate_coverage_score(features, coverage_images)
                
                # Calculate normalized position in video
                position_x = i / len(frame_paths) if len(frame_paths) > 1 else 0.5
                
                coverage_image = CoverageImage(
                    path=frame_path,
                    frame_number=i,
                    coverage_score=coverage_score,
                    position_x=position_x,
                    similarity_to_previous=similarity
                )
                
                coverage_images.append(coverage_image)
                previous_features = features
                
            except Exception as e:
                self.logger.warning(f"Error processing frame {frame_path}: {str(e)}")
        
        # Select optimal subset for coverage
        selected_images = self._select_optimal_coverage(coverage_images)
        
        self.logger.info(f"Selected {len(selected_images)} images for optimal coverage")
        return selected_images
    
    def _extract_image_features(self, image: np.ndarray) -> np.ndarray:
        """
        Extract features from image for similarity comparison
        
        Args:
            image: Input image
            
        Returns:
            Feature vector
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Resize to standard size for comparison
        resized = cv2.resize(gray, (64, 64))
        
        # Calculate histogram features
        hist = cv2.calcHist([resized], [0], None, [256], [0, 256])
        hist_features = hist.flatten() / np.sum(hist)  # Normalize
        
        # Calculate edge features
        edges = cv2.Canny(resized, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # Calculate texture features (using LBP-like approach)
        texture_features = self._calculate_texture_features(resized)
        
        # Combine features
        features = np.concatenate([
            hist_features,
            [edge_density],
            texture_features
        ])
        
        return features
    
    def _calculate_texture_features(self, gray_image: np.ndarray) -> np.ndarray:
        """Calculate simple texture features"""
        # Calculate local standard deviation
        kernel = np.ones((3, 3), np.float32) / 9
        mean_img = cv2.filter2D(gray_image.astype(np.float32), -1, kernel)
        sqr_img = cv2.filter2D((gray_image.astype(np.float32))**2, -1, kernel)
        
        # ensure float arrays to reduce numeric issues
        sqr_img = sqr_img.astype(np.float64)
        mean_img = mean_img.astype(np.float64)

        # compute variance and clip small negative values caused by floating point error
        variance = sqr_img - mean_img**2
        # clip negatives to zero (avoids invalid value encountered in sqrt)
        variance = np.clip(variance, 0.0, None)

        texture_std = np.sqrt(variance)
        
        # Calculate texture statistics
        texture_features = np.array([
            np.mean(texture_std),
            np.std(texture_std),
            np.max(texture_std)
        ])
        
        return texture_features
    
    def _calculate_similarity(self, features1: np.ndarray, features2: np.ndarray) -> float:
        """Calculate similarity between two feature vectors"""
        # Use cosine similarity
        dot_product = np.dot(features1, features2)
        norm1 = np.linalg.norm(features1)
        norm2 = np.linalg.norm(features2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        return max(0.0, similarity)  # Ensure non-negative
    
    def _calculate_coverage_score(self, features: np.ndarray, existing_coverage: List[CoverageImage]) -> float:
        """
        Calculate how much new coverage this image provides
        
        Args:
            features: Image features
            existing_coverage: Previously selected coverage images
            
        Returns:
            Coverage score (higher means more new information)
        """
        if not existing_coverage:
            return 1.0  # First image always has full coverage score
        
        # Calculate maximum similarity to existing images
        max_similarity = 0.0
        
        for existing_image in existing_coverage:
            try:
                existing_img = cv2.imread(existing_image.path)
                if existing_img is not None:
                    existing_features = self._extract_image_features(existing_img)
                    similarity = self._calculate_similarity(features, existing_features)
                    max_similarity = max(max_similarity, similarity)
            except:
                continue
        
        # Coverage score is inverse of maximum similarity
        coverage_score = 1.0 - max_similarity
        return max(0.0, coverage_score)
    
    def _select_optimal_coverage(self, coverage_images: List[CoverageImage]) -> List[CoverageImage]:
        """
        Select optimal subset of images for full coverage
        
        Args:
            coverage_images: All candidate coverage images
            
        Returns:
            Selected subset for optimal coverage
        """
        if not coverage_images:
            return []
        
        # Sort by coverage score (descending)
        sorted_images = sorted(coverage_images, key=lambda x: x.coverage_score, reverse=True)
        
        selected = []
        min_images = self.config['coverage_analysis']['min_coverage_images']
        max_images = self.config['coverage_analysis']['max_coverage_images']
        
        # Always include first and last images for temporal coverage
        if len(sorted_images) >= 2:
            first_image = min(coverage_images, key=lambda x: x.frame_number)
            last_image = max(coverage_images, key=lambda x: x.frame_number)
            
            selected.extend([first_image, last_image])
        
        # Add images with high coverage scores
        for image in sorted_images:
            if len(selected) >= max_images:
                break
            
            if image not in selected:
                # Check if this image provides sufficient new coverage
                if self._provides_new_coverage(image, selected):
                    selected.append(image)
        
        # Ensure minimum number of images
        if len(selected) < min_images:
            remaining_images = [img for img in sorted_images if img not in selected]
            needed = min_images - len(selected)
            selected.extend(remaining_images[:needed])
        
        # Sort selected images by frame number for logical order
        selected.sort(key=lambda x: x.frame_number)
        
        return selected
    
    def _provides_new_coverage(self, candidate: CoverageImage, selected: List[CoverageImage]) -> bool:
        """Check if candidate image provides new coverage"""
        threshold = self.config['coverage_analysis']['similarity_threshold']
        
        for selected_image in selected:
            # Check temporal proximity
            position_diff = abs(candidate.position_x - selected_image.position_x)
            if position_diff < self.config['coverage_analysis']['overlap_tolerance']:
                return False
        
        return True
    
    def generate_pdf_report(self, coverage_images: List[CoverageImage], 
                          processing_results: Dict, output_path: str) -> str:
        """
        Generate PDF report with coverage analysis
        
        Args:
            coverage_images: Selected coverage images
            processing_results: Video processing results
            output_path: Output PDF path
            
        Returns:
            Path to generated PDF
        """
        self.logger.info(f"Generating PDF report: {output_path}")
        
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        
        # Title page
        pdf.add_page()
        pdf.set_font('Helvetica', 'B', 24)
        pdf.cell(0, 20, 'Train Wagon Analysis Report', 0, 1, 'C')
        
        pdf.set_font('Helvetica', '', 12)
        pdf.cell(0, 10, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 0, 1, 'C')
        pdf.cell(0, 10, f"Video ID: {processing_results.get('video_id', 'Unknown')}", 0, 1, 'C')
        
        # Summary statistics
        pdf.ln(20)
        pdf.set_font('Helvetica', 'B', 16)
        pdf.cell(0, 10, 'Processing Summary', 0, 1)
        
        pdf.set_font('Helvetica', '', 12)
        pdf.cell(0, 8, f"Total Coaches Detected: {processing_results.get('coach_count', 0)}", 0, 1)
        pdf.cell(0, 8, f"Processing Time: {processing_results.get('processing_time', 0):.2f} seconds", 0, 1)
        pdf.cell(0, 8, f"Coverage Images Selected: {len(coverage_images)}", 0, 1)
        
        # Coverage analysis page
        pdf.add_page()
        pdf.set_font('Helvetica', 'B', 16)
        pdf.cell(0, 10, 'Wagon Coverage Analysis', 0, 1)
        
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(0, 6, 'The following images represent the minimal set required for full wagon coverage:', 0, 1)
        
        # Add coverage images
        images_per_page = self.config['report_settings']['images_per_page']
        
        for i, coverage_img in enumerate(coverage_images):
            if i % images_per_page == 0 and i > 0:
                pdf.add_page()
                pdf.set_font('Helvetica', 'B', 16)
                pdf.cell(0, 10, 'Wagon Coverage Analysis (continued)', 0, 1)
            
            try:
                # Create thumbnail
                image = cv2.imread(coverage_img.path)
                if image is not None:
                    # Resize image for PDF
                    thumbnail_path = self._create_thumbnail(coverage_img.path, i)
                    
                    # Add image to PDF
                    y_pos = pdf.get_y()
                    pdf.image(thumbnail_path, x=10, y=y_pos, w=80)
                    
                    # Add image info
                    pdf.set_xy(100, y_pos)
                    pdf.set_font('Helvetica', 'B', 10)
                    pdf.cell(0, 6, f"Frame {coverage_img.frame_number}", 0, 1)
                    pdf.set_xy(100, y_pos + 8)
                    pdf.set_font('Helvetica', '', 9)
                    pdf.cell(0, 4, f"Position: {coverage_img.position_x:.2f}", 0, 1)
                    pdf.set_xy(100, y_pos + 12)
                    pdf.cell(0, 4, f"Coverage Score: {coverage_img.coverage_score:.3f}", 0, 1)
                    
                    pdf.set_y(y_pos + 65)
                    
                    # Clean up thumbnail
                    os.remove(thumbnail_path)
                
            except Exception as e:
                self.logger.warning(f"Could not add image to PDF: {str(e)}")
        
        # Save PDF
        pdf.output(output_path)
        
        self.logger.info(f"PDF report generated: {output_path}")
        return output_path
    
    def _create_thumbnail(self, image_path: str, index: int) -> str:
        """Create thumbnail for PDF inclusion"""
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Cannot load image: {image_path}")
        
        # Resize to thumbnail size
        height, width = image.shape[:2]
        max_size = 300
        
        if width > height:
            new_width = max_size
            new_height = int((height * max_size) / width)
        else:
            new_height = max_size
            new_width = int((width * max_size) / height)
        
        thumbnail = cv2.resize(image, (new_width, new_height))
        
        # Save temporary thumbnail
        thumbnail_path = f"temp_thumbnail_{index}.jpg"
        cv2.imwrite(thumbnail_path, thumbnail)
        
        return thumbnail_path
    
    def generate_html_report(self, coverage_images: List[CoverageImage], 
                           processing_results: Dict, output_path: str) -> str:
        """
        Generate HTML report with interactive coverage analysis
        
        Args:
            coverage_images: Selected coverage images
            processing_results: Video processing results
            output_path: Output HTML path
            
        Returns:
            Path to generated HTML report
        """
        self.logger.info(f"Generating HTML report: {output_path}")
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Train Wagon Analysis Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ text-align: center; margin-bottom: 30px; }}
                .summary {{ background-color: #f5f5f5; padding: 20px; margin-bottom: 30px; }}
                .coverage-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; }}
                .coverage-item {{ border: 1px solid #ddd; padding: 15px; }}
                .coverage-item img {{ max-width: 100%; height: auto; }}
                .stats {{ margin-top: 10px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Train Wagon Analysis Report</h1>
                <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p>Video ID: {processing_results.get('video_id', 'Unknown')}</p>
            </div>
            
            <div class="summary">
                <h2>Processing Summary</h2>
                <p><strong>Total Coaches Detected:</strong> {processing_results.get('coach_count', 0)}</p>
                <p><strong>Processing Time:</strong> {processing_results.get('processing_time', 0):.2f} seconds</p>
                <p><strong>Coverage Images Selected:</strong> {len(coverage_images)}</p>
            </div>
            
            <div class="coverage-section">
                <h2>Wagon Coverage Analysis</h2>
                <p>The following images represent the minimal set required for full wagon coverage:</p>
                
                <div class="coverage-grid">
        """
        
        for i, coverage_img in enumerate(coverage_images):
            try:
                # Convert image path to relative path for HTML
                rel_path = os.path.relpath(coverage_img.path, os.path.dirname(output_path))
                
                html_content += f"""
                    <div class="coverage-item">
                        <img src="{rel_path}" alt="Frame {coverage_img.frame_number}">
                        <div class="stats">
                            <p><strong>Frame:</strong> {coverage_img.frame_number}</p>
                            <p><strong>Position:</strong> {coverage_img.position_x:.2f}</p>
                            <p><strong>Coverage Score:</strong> {coverage_img.coverage_score:.3f}</p>
                        </div>
                    </div>
                """
            except Exception as e:
                self.logger.warning(f"Could not add image to HTML: {str(e)}")
        
        html_content += """
                </div>
            </div>
        </body>
        </html>
        """
        
        # Save HTML file
        with open(output_path, 'w') as f:
            f.write(html_content)
        
        self.logger.info(f"HTML report generated: {output_path}")
        return output_path