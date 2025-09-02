"""
Streamlit UI for Train Wagon Analysis System
Interactive web interface for video processing and analysis
"""

import streamlit as st
import os
import sys
import tempfile
import logging
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

try:
    from src.video_processor import VideoProcessor
    from src.component_detector import ComponentDetector
    from src.report_generator import ReportGenerator
except ImportError as e:
    st.error(f"Import error: {e}")
    st.stop()

class TrainWagonAnalyzerUI:
    """Streamlit UI for Train Wagon Analysis"""
    
    def __init__(self):
        """Initialize the UI"""
        self.setup_page_config()
        self.setup_session_state()
        
    def setup_page_config(self):
        """Configure Streamlit page settings"""
        st.set_page_config(
            page_title="Train Wagon Analyzer",
            page_icon="🚂",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
    def setup_session_state(self):
        """Initialize session state variables"""
        if 'processing_results' not in st.session_state:
            st.session_state.processing_results = None
        if 'coverage_analysis' not in st.session_state:
            st.session_state.coverage_analysis = None
        if 'component_results' not in st.session_state:
            st.session_state.component_results = {}
    
    def render_header(self):
        """Render application header"""
        st.title("🚂 Train Wagon Analysis System")
        st.markdown("""
        **Advanced Computer Vision Pipeline for Train Coach Detection and Analysis**
        
        This system processes train videos to:
        - 📹 Split videos into individual coach segments
        - 🔍 Count total number of coaches
        - 🖼️ Extract representative frames
        - 🚪 Detect doors and their states (open/closed)
        - 📊 Generate comprehensive coverage reports
        """)
        
        st.divider()
    
    def render_sidebar(self):
        """Render sidebar with configuration options"""
        st.sidebar.header("⚙️ Configuration")
        
        # Processing parameters
        st.sidebar.subheader("Video Processing")
        
        config = {
            'min_coach_length': st.sidebar.slider(
                "Minimum Coach Length (pixels)", 
                50, 500, 100,
                help="Minimum pixel length for coach detection"
            ),
            'movement_threshold': st.sidebar.slider(
                "Movement Threshold", 
                10, 100, 30,
                help="Sensitivity for motion detection"
            ),
            'frame_skip': st.sidebar.slider(
                "Frame Skip", 
                1, 10, 2,
                help="Skip frames for performance (1=no skip)"
            )
        }
        
        # CPU-friendly options
        st.sidebar.subheader("Performance")
        
        resize_option = st.sidebar.selectbox(
            "Processing Resolution",
            ["Original", "720p (1280x720)", "480p (640x480)", "360p (480x360)"],
            index=2
        )
        
        resize_map = {
            "Original": None,
            "720p (1280x720)": (1280, 720),
            "480p (640x480)": (640, 480),
            "360p (480x360)": (480, 360)
        }
        
        config['cpu_friendly_resize'] = resize_map[resize_option]
        
        # Component detection settings
        st.sidebar.subheader("Door Detection")
        
        config['door_detection'] = {
            'min_door_area': st.sidebar.slider("Min Door Area", 500, 5000, 1000),
            'max_door_area': st.sidebar.slider("Max Door Area", 10000, 100000, 50000)
        }
        
        return config
    
    def render_upload_section(self):
        """Render video upload section"""
        st.header("📁 Video Upload")
        
        uploaded_file = st.file_uploader(
            "Choose a train video file",
            type=['mp4', 'avi', 'mov', 'mkv'],
            help="Upload a side-view video of a moving train"
        )
        
        # Video ID input
        video_id = st.text_input(
            "Video ID", 
            value="12309",
            help="Identifier for this video (used in naming output files)"
        )
        
        return uploaded_file, video_id
    
    def render_processing_section(self, uploaded_file, video_id, config):
        """Render video processing section"""
        st.header("🔄 Video Processing")
        
        if uploaded_file is not None:
            # Display video info
            st.success(f"Video uploaded: {uploaded_file.name} ({uploaded_file.size / (1024*1024):.1f} MB)")
            
            col1, col2, col3 = st.columns([1, 1, 2])
            
            with col1:
                process_video = st.button("🚀 Process Video", type="primary")
            
            with col2:
                if st.session_state.processing_results:
                    st.success("✅ Processing Complete")
            
            if process_video:
                self.process_video(uploaded_file, video_id, config)
        else:
            st.info("Please upload a video file to begin processing.")
    
    def process_video(self, uploaded_file, video_id, config):
        """Process the uploaded video"""
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_file:
                tmp_file.write(uploaded_file.read())
                temp_video_path = tmp_file.name
            
            # Create output directory
            output_dir = os.path.join("output", f"processed_{video_id}")
            os.makedirs(output_dir, exist_ok=True)
            
            # Initialize processor
            processor = VideoProcessor(config)
            
            # Processing with progress bar
            with st.spinner("Processing video... This may take a few minutes."):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Simulate progress updates (in real implementation, this would be callback-based)
                status_text.text("Loading video...")
                progress_bar.progress(10)
                
                # Process video
                results = processor.process_video(temp_video_path, output_dir, video_id)
                progress_bar.progress(50)
                
                if results['success']:
                    status_text.text("Processing components...")
                    
                    # Process components for each coach
                    component_detector = ComponentDetector(config)
                    component_results = {}
                    
                    for coach_id, frame_paths in results['frame_paths'].items():
                        coach_output_dir = os.path.join(output_dir, coach_id)
                        component_result = component_detector.process_frame_batch(
                            frame_paths, coach_output_dir
                        )
                        component_results[coach_id] = component_result
                    
                    progress_bar.progress(80)
                    status_text.text("Generating coverage report...")
                    
                    # Generate coverage analysis
                    report_generator = ReportGenerator()
                    all_frames = []
                    for frame_list in results['frame_paths'].values():
                        all_frames.extend(frame_list)
                    
                    coverage_analysis = report_generator.analyze_frame_coverage(all_frames)
                    
                    # Generate reports
                    pdf_report = os.path.join(output_dir, f"{video_id}_coverage_report.pdf")
                    html_report = os.path.join(output_dir, f"{video_id}_coverage_report.html")
                    
                    report_generator.generate_pdf_report(
                        coverage_analysis, results, pdf_report
                    )
                    report_generator.generate_html_report(
                        coverage_analysis, results, html_report
                    )
                    
                    progress_bar.progress(100)
                    status_text.text("Processing complete!")
                    
                    # Store results in session state
                    st.session_state.processing_results = results
                    st.session_state.component_results = component_results
                    st.session_state.coverage_analysis = coverage_analysis
                    
                    st.success("🎉 Video processing completed successfully!")
                    
                else:
                    st.error(f"Processing failed: {results['error']}")
            
            # Clean up temporary file
            os.unlink(temp_video_path)
            
        except Exception as e:
            st.error(f"An error occurred during processing: {str(e)}")
            logging.error(f"Processing error: {str(e)}")
    
    def render_results_section(self):
        """Render processing results"""
        if st.session_state.processing_results is None:
            return
        
        results = st.session_state.processing_results
        
        st.header("📊 Processing Results")
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Coaches Detected", results['coach_count'])
        
        with col2:
            total_frames = sum(len(frames) for frames in results['frame_paths'].values())
            st.metric("Total Frames", total_frames)
        
        with col3:
            st.metric("Processing Time", f"{results['processing_time']:.1f}s")
        
        with col4:
            if st.session_state.coverage_analysis:
                st.metric("Coverage Images", len(st.session_state.coverage_analysis))
        
        # Coach-by-coach breakdown
        st.subheader("🚃 Coach Breakdown")
        
        coach_data = []
        for coach_id, frame_paths in results['frame_paths'].items():
            component_result = st.session_state.component_results.get(coach_id, {})
            
            coach_data.append({
                'Coach ID': coach_id,
                'Frames Extracted': len(frame_paths),
                'Doors Open': component_result.get('detection_summary', {}).get('doors_open', 0),
                'Doors Closed': component_result.get('detection_summary', {}).get('doors_closed', 0),
                'Total Detections': component_result.get('total_detections', 0)
            })
        
        df_coaches = pd.DataFrame(coach_data)
        st.dataframe(df_coaches, use_container_width=True)
        
        # Visualizations
        self.render_visualizations(df_coaches)
    
    def render_visualizations(self, df_coaches):
        """Render data visualizations"""
        st.subheader("📈 Analysis Visualizations")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Coach detection chart
            if not df_coaches.empty:
                fig_coaches = px.bar(
                    df_coaches, 
                    x='Coach ID', 
                    y='Total Detections',
                    title='Detections per Coach',
                    color='Total Detections',
                    color_continuous_scale='viridis'
                )
                fig_coaches.update_layout(height=400)
                st.plotly_chart(fig_coaches, use_container_width=True)
        
        with col2:
            # Door state distribution
            if not df_coaches.empty:
                total_open = df_coaches['Doors Open'].sum()
                total_closed = df_coaches['Doors Closed'].sum()
                
                fig_doors = go.Figure(data=[go.Pie(
                    labels=['Doors Open', 'Doors Closed'],
                    values=[total_open, total_closed],
                    hole=0.3
                )])
                fig_doors.update_layout(title='Door State Distribution', height=400)
                st.plotly_chart(fig_doors, use_container_width=True)
    
    def render_coverage_section(self):
        """Render coverage analysis section"""
        if st.session_state.coverage_analysis is None:
            return
        
        st.header("🎯 Coverage Analysis")
        
        coverage_images = st.session_state.coverage_analysis
        
        st.markdown(f"""
        **Coverage Summary:** {len(coverage_images)} images selected for optimal wagon coverage.
        
        These images represent the minimal set required to capture the entire wagon from nose to tail,
        eliminating redundant frames while ensuring complete visual coverage.
        """)
        
        # Display coverage images
        if coverage_images:
            st.subheader("Selected Coverage Images")
            
            # Create columns for image display
            cols_per_row = 3
            for i in range(0, len(coverage_images), cols_per_row):
                cols = st.columns(cols_per_row)
                
                for j, col in enumerate(cols):
                    idx = i + j
                    if idx < len(coverage_images):
                        coverage_img = coverage_images[idx]
                        
                        with col:
                            if os.path.exists(coverage_img.path):
                                st.image(
                                    coverage_img.path, 
                                    caption=f"Frame {coverage_img.frame_number} (Score: {coverage_img.coverage_score:.3f})",
                                    use_column_width=True
                                )
    
    def render_download_section(self):
        """Render download section for results"""
        if st.session_state.processing_results is None:
            return
        
        st.header("💾 Download Results")
        
        results = st.session_state.processing_results
        video_id = results['video_id']
        output_dir = os.path.join("output", f"processed_{video_id}")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # PDF Report
            pdf_path = os.path.join(output_dir, f"{video_id}_coverage_report.pdf")
            if os.path.exists(pdf_path):
                with open(pdf_path, "rb") as file:
                    st.download_button(
                        label="📄 Download PDF Report",
                        data=file.read(),
                        file_name=f"{video_id}_coverage_report.pdf",
                        mime="application/pdf"
                    )
        
        with col2:
            # HTML Report
            html_path = os.path.join(output_dir, f"{video_id}_coverage_report.html")
            if os.path.exists(html_path):
                with open(html_path, "r") as file:
                    st.download_button(
                        label="🌐 Download HTML Report",
                        data=file.read(),
                        file_name=f"{video_id}_coverage_report.html",
                        mime="text/html"
                    )
        
        with col3:
            # Processing results JSON
            import json
            results_json = json.dumps(results, indent=2, default=str)
            st.download_button(
                label="📋 Download Processing Data",
                data=results_json,
                file_name=f"{video_id}_processing_results.json",
                mime="application/json"
            )
    
    def run(self):
        """Main application runner"""
        self.render_header()
        
        # Sidebar configuration
        config = self.render_sidebar()
        
        # Main content
        uploaded_file, video_id = self.render_upload_section()
        
        self.render_processing_section(uploaded_file, video_id, config)
        
        self.render_results_section()
        
        self.render_coverage_section()
        
        self.render_download_section()
        
        # Footer
        st.markdown("---")
        st.markdown("**Train Wagon Analyzer** - Advanced Computer Vision for Railway Analysis")

def main():
    """Main entry point"""
    try:
        app = TrainWagonAnalyzerUI()
        app.run()
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        logging.error(f"Application error: {str(e)}")

if __name__ == "__main__":
    main()