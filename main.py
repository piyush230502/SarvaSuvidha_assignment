"""
Main Entry Point for Train Wagon Analysis System
"""

import os
import sys
import argparse
import logging
from pathlib import Path

# Add src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.video_processor import VideoProcessor
from src.component_detector import ComponentDetector
from src.report_generator import ReportGenerator

def setup_logging(log_level=logging.INFO):
    """Setup logging configuration"""
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('train_wagon_analyzer.log'),
            logging.StreamHandler()
        ]
    )

def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(description='Train Wagon Analysis System')
    parser.add_argument('input_video', help='Path to input video file')
    parser.add_argument('--output-dir', '-o', default='output', help='Output directory')
    parser.add_argument('--video-id', '-i', default=None, help='Video identifier')
    parser.add_argument('--cpu-resize', default='640x480', help='CPU-friendly resize (WxH)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    setup_logging(log_level)
    
    logger = logging.getLogger(__name__)
    logger.info("Starting Train Wagon Analysis System")
    
    try:
        # Parse resize parameter
        if args.cpu_resize:
            width, height = map(int, args.cpu_resize.split('x'))
            cpu_resize = (width, height)
        else:
            cpu_resize = None
        
        # Configuration
        config = {
            'cpu_friendly_resize': cpu_resize,
            'frame_skip': 2,
            'min_coach_length': 100,
            'movement_threshold': 30
        }
        
        # Process video
        processor = VideoProcessor(config)
        results = processor.process_video(
            args.input_video, 
            args.output_dir, 
            args.video_id
        )
        
        if results['success']:
            logger.info(f"Video processing completed successfully!")
            logger.info(f"Detected {results['coach_count']} coaches")
            logger.info(f"Processing time: {results['processing_time']:.2f} seconds")
            
            # Component detection
            component_detector = ComponentDetector()
            for coach_id, frame_paths in results['frame_paths'].items():
                coach_output_dir = os.path.join(args.output_dir, coach_id)
                component_results = component_detector.process_frame_batch(
                    frame_paths, coach_output_dir
                )
                logger.info(f"Coach {coach_id}: {component_results['total_detections']} components detected")
            
            # Generate reports
            report_generator = ReportGenerator()
            all_frames = []
            for frame_list in results['frame_paths'].values():
                all_frames.extend(frame_list)
            
            coverage_analysis = report_generator.analyze_frame_coverage(all_frames)
            
            # Generate PDF and HTML reports
            video_id = results['video_id']
            pdf_report = os.path.join(args.output_dir, f"{video_id}_coverage_report.pdf")
            html_report = os.path.join(args.output_dir, f"{video_id}_coverage_report.html")
            
            report_generator.generate_pdf_report(coverage_analysis, results, pdf_report)
            report_generator.generate_html_report(coverage_analysis, results, html_report)
            
            logger.info(f"Reports generated: {pdf_report}, {html_report}")
            
        else:
            logger.error(f"Processing failed: {results['error']}")
            return 1
            
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())