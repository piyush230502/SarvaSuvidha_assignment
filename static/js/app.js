// Train Wagon Analysis System JavaScript

class TrainAnalysisSystem {
    constructor() {
        this.sampleData = {
            coach_count: 8,
            processing_time: 127.3,
            total_frames: 89,
            coverage_images: 12,
            coaches: [
                {"id": "12309_1", "frames": 15, "doors_open": 2, "doors_closed": 1, "total_detections": 3},
                {"id": "12309_2", "frames": 12, "doors_open": 1, "doors_closed": 2, "total_detections": 3},
                {"id": "12309_3", "frames": 11, "doors_open": 0, "doors_closed": 3, "total_detections": 3},
                {"id": "12309_4", "frames": 13, "doors_open": 3, "doors_closed": 0, "total_detections": 3},
                {"id": "12309_5", "frames": 10, "doors_open": 1, "doors_closed": 1, "total_detections": 2},
                {"id": "12309_6", "frames": 9, "doors_open": 2, "doors_closed": 2, "total_detections": 4},
                {"id": "12309_7", "frames": 11, "doors_open": 1, "doors_closed": 2, "total_detections": 3},
                {"id": "12309_8", "frames": 8, "doors_open": 0, "doors_closed": 1, "total_detections": 1}
            ]
        };
        
        this.isProcessing = false;
        this.uploadedFile = null;
        this.charts = {};
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.initializeSliders();
        this.ensureElementsVisible();
    }

    ensureElementsVisible() {
        // Make sure all necessary elements are visible
        const sidebar = document.querySelector('.sidebar');
        const resultsSection = document.getElementById('resultsSection');
        
        if (sidebar) {
            sidebar.style.display = 'block';
        }
        
        // Ensure results section exists but is hidden initially
        if (resultsSection) {
            resultsSection.classList.add('hidden');
        }
    }

    setupEventListeners() {
        // File upload
        const uploadArea = document.getElementById('uploadArea');
        const videoInput = document.getElementById('videoInput');
        
        if (uploadArea && videoInput) {
            uploadArea.addEventListener('click', () => videoInput.click());
            uploadArea.addEventListener('dragover', this.handleDragOver.bind(this));
            uploadArea.addEventListener('drop', this.handleDrop.bind(this));
            uploadArea.addEventListener('dragleave', this.handleDragLeave.bind(this));
            
            videoInput.addEventListener('change', this.handleFileSelect.bind(this));
        }
        
        // Process button
        const processBtn = document.getElementById('processBtn');
        if (processBtn) {
            processBtn.addEventListener('click', this.processVideo.bind(this));
        }
        
        // Download buttons
        document.querySelectorAll('.download-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const type = e.target.closest('.download-btn').dataset.type;
                this.downloadFile(type);
            });
        });

        // Info details toggle functionality
        document.querySelectorAll('.info-details').forEach(details => {
            const summary = details.querySelector('summary');
            if (summary) {
                summary.addEventListener('click', (e) => {
                    e.preventDefault();
                    details.toggleAttribute('open');
                });
            }
        });
    }

    initializeSliders() {
        const sliders = document.querySelectorAll('.slider');
        sliders.forEach(slider => {
            const valueSpan = slider.nextElementSibling;
            
            if (valueSpan && valueSpan.classList.contains('slider-value')) {
                // Set initial value
                valueSpan.textContent = slider.value;
                
                slider.addEventListener('input', (e) => {
                    valueSpan.textContent = e.target.value;
                });
            }
        });
    }

    handleDragOver(e) {
        e.preventDefault();
        e.currentTarget.classList.add('dragover');
    }

    handleDragLeave(e) {
        e.preventDefault();
        e.currentTarget.classList.remove('dragover');
    }

    handleDrop(e) {
        e.preventDefault();
        e.currentTarget.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            this.handleFile(files[0]);
        }
    }

    handleFileSelect(e) {
        const file = e.target.files[0];
        if (file) {
            this.handleFile(file);
        }
    }

    handleFile(file) {
        // Validate file type
        const validTypes = ['video/mp4', 'video/avi', 'video/mov', 'video/x-msvideo'];
        const validExtensions = /\.(mp4|avi|mov|mkv)$/i;
        
        if (!validTypes.includes(file.type) && !file.name.match(validExtensions)) {
            alert('Please upload a valid video file (MP4, AVI, MOV, MKV)');
            return;
        }

        // Validate file size (500MB limit)
        if (file.size > 500 * 1024 * 1024) {
            alert('File size must be less than 500MB');
            return;
        }

        this.uploadedFile = file;
        this.displayFileInfo(file);
    }

    displayFileInfo(file) {
        const fileInfo = document.getElementById('fileInfo');
        const fileDetails = fileInfo.querySelector('.file-details');
        
        if (!fileDetails) return;
        
        const sizeInMB = (file.size / (1024 * 1024)).toFixed(2);
        const lastModified = new Date(file.lastModified).toLocaleDateString();
        
        fileDetails.innerHTML = `
            <div class="file-detail">
                <span><strong>Name:</strong></span>
                <span>${file.name}</span>
            </div>
            <div class="file-detail">
                <span><strong>Size:</strong></span>
                <span>${sizeInMB} MB</span>
            </div>
            <div class="file-detail">
                <span><strong>Type:</strong></span>
                <span>${file.type || 'Video file'}</span>
            </div>
            <div class="file-detail">
                <span><strong>Last Modified:</strong></span>
                <span>${lastModified}</span>
            </div>
        `;
        
        fileInfo.classList.remove('hidden');
    }

    async processVideo() {
        if (!this.uploadedFile) {
            alert('Please upload a video file first');
            return;
        }

        if (this.isProcessing) return;

        this.isProcessing = true;
        this.showProcessingUI();

        try {
            // Simulate processing with progress updates
            await this.simulateProcessing();
            this.showResults();
        } catch (error) {
            console.error('Processing error:', error);
            alert('An error occurred during processing. Please try again.');
        } finally {
            this.isProcessing = false;
            this.resetProcessingUI();
        }
    }

    showProcessingUI() {
        const processBtn = document.getElementById('processBtn');
        const progressSection = document.getElementById('progressSection');
        
        if (processBtn) {
            processBtn.classList.add('processing');
            const btnText = processBtn.querySelector('.btn-text');
            const spinner = processBtn.querySelector('.loading-spinner');
            
            if (btnText) btnText.textContent = 'Processing...';
            if (spinner) spinner.classList.remove('hidden');
            processBtn.disabled = true;
        }
        
        if (progressSection) {
            progressSection.classList.remove('hidden');
        }
    }

    resetProcessingUI() {
        const processBtn = document.getElementById('processBtn');
        
        if (processBtn) {
            processBtn.classList.remove('processing');
            const btnText = processBtn.querySelector('.btn-text');
            const spinner = processBtn.querySelector('.loading-spinner');
            
            if (btnText) btnText.textContent = 'Process Video';
            if (spinner) spinner.classList.add('hidden');
            processBtn.disabled = false;
        }
    }

    async simulateProcessing() {
        const progressFill = document.getElementById('progressFill');
        const statusMessage = document.getElementById('statusMessage');
        
        const stages = [
            { progress: 5, message: 'Initializing video processor...' },
            { progress: 15, message: 'Loading video file...' },
            { progress: 30, message: 'Detecting coach boundaries...' },
            { progress: 50, message: 'Extracting frames from video...' },
            { progress: 70, message: 'Analyzing door states...' },
            { progress: 85, message: 'Generating coverage analysis...' },
            { progress: 95, message: 'Compiling final results...' },
            { progress: 100, message: 'Processing complete!' }
        ];

        for (const stage of stages) {
            await this.delay(600 + Math.random() * 400);
            
            if (progressFill) {
                progressFill.style.width = `${stage.progress}%`;
            }
            if (statusMessage) {
                statusMessage.textContent = stage.message;
            }
        }

        // Show completion message
        const processingResults = document.getElementById('processingResults');
        const resultsSummary = processingResults?.querySelector('.results-summary');
        
        if (processingResults && resultsSummary) {
            resultsSummary.innerHTML = `
                <p><strong>✅ Successfully processed:</strong> ${this.uploadedFile.name}</p>
                <p><strong>🚂 Coaches detected:</strong> ${this.sampleData.coach_count}</p>
                <p><strong>⏱️ Processing time:</strong> ${this.sampleData.processing_time}s</p>
                <p><strong>🎬 Total frames extracted:</strong> ${this.sampleData.total_frames}</p>
                <p><strong>🖼️ Coverage images selected:</strong> ${this.sampleData.coverage_images}</p>
            `;
            
            processingResults.classList.remove('hidden');
        }
        
        await this.delay(2000);
    }

    showResults() {
        // Hide progress section
        const progressSection = document.getElementById('progressSection');
        if (progressSection) {
            progressSection.classList.add('hidden');
        }

        // Show results section
        const resultsSection = document.getElementById('resultsSection');
        if (resultsSection) {
            resultsSection.classList.remove('hidden');
        }

        // Update all components
        this.updateMetrics();
        this.populateCoachTable();
        this.createCharts();
        this.generateCoverageImages();

        // Scroll to results with delay to allow rendering
        setTimeout(() => {
            if (resultsSection) {
                resultsSection.scrollIntoView({ 
                    behavior: 'smooth', 
                    block: 'start' 
                });
            }
        }, 300);
    }

    updateMetrics() {
        const elements = {
            coachCount: document.getElementById('coachCount'),
            frameCount: document.getElementById('frameCount'),
            processingTime: document.getElementById('processingTime'),
            coverageImages: document.getElementById('coverageImages')
        };

        if (elements.coachCount) elements.coachCount.textContent = this.sampleData.coach_count;
        if (elements.frameCount) elements.frameCount.textContent = this.sampleData.total_frames;
        if (elements.processingTime) elements.processingTime.textContent = this.sampleData.processing_time;
        if (elements.coverageImages) elements.coverageImages.textContent = this.sampleData.coverage_images;
    }

    populateCoachTable() {
        const tbody = document.getElementById('coachTableBody');
        if (!tbody) return;
        
        tbody.innerHTML = '';

        this.sampleData.coaches.forEach(coach => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td class="coach-id">${coach.id}</td>
                <td>${coach.frames}</td>
                <td class="detection-count">${coach.doors_open}</td>
                <td class="detection-count">${coach.doors_closed}</td>
                <td class="detection-count">${coach.total_detections}</td>
            `;
            tbody.appendChild(row);
        });
    }

    createCharts() {
        // Wait a bit for the DOM to be ready
        setTimeout(() => {
            this.createDetectionsChart();
            this.createDoorStateChart();
        }, 100);
    }

    createDetectionsChart() {
        const ctx = document.getElementById('detectionsChart');
        if (!ctx) return;

        const chartContext = ctx.getContext('2d');
        
        if (this.charts.detections) {
            this.charts.detections.destroy();
        }

        const coachLabels = this.sampleData.coaches.map(coach => coach.id.replace('12309_', 'Coach '));
        const detectionData = this.sampleData.coaches.map(coach => coach.total_detections);

        this.charts.detections = new Chart(chartContext, {
            type: 'bar',
            data: {
                labels: coachLabels,
                datasets: [{
                    label: 'Total Detections',
                    data: detectionData,
                    backgroundColor: ['#1FB8CD', '#FFC185', '#B4413C', '#ECEBD5', '#5D878F', '#DB4545', '#D2BA4C', '#964325'],
                    borderColor: ['#1FB8CD', '#FFC185', '#B4413C', '#ECEBD5', '#5D878F', '#DB4545', '#D2BA4C', '#964325'],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    title: {
                        display: true,
                        text: 'Door Detections by Coach'
                    }
                }
            }
        });
    }

    createDoorStateChart() {
        const ctx = document.getElementById('doorStateChart');
        if (!ctx) return;

        const chartContext = ctx.getContext('2d');
        
        if (this.charts.doorState) {
            this.charts.doorState.destroy();
        }

        const totalOpen = this.sampleData.coaches.reduce((sum, coach) => sum + coach.doors_open, 0);
        const totalClosed = this.sampleData.coaches.reduce((sum, coach) => sum + coach.doors_closed, 0);

        this.charts.doorState = new Chart(chartContext, {
            type: 'pie',
            data: {
                labels: ['Doors Open', 'Doors Closed'],
                datasets: [{
                    data: [totalOpen, totalClosed],
                    backgroundColor: ['#1FB8CD', '#FFC185'],
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20
                        }
                    },
                    title: {
                        display: true,
                        text: 'Overall Door State Distribution'
                    }
                }
            }
        });
    }

    generateCoverageImages() {
        const coverageGrid = document.getElementById('coverageGrid');
        if (!coverageGrid) return;
        
        coverageGrid.innerHTML = '';

        // Generate coverage images with realistic frame numbers
        const coverageImages = [
            { frame: 1, score: 95, position: 'Train Nose' },
            { frame: 12, score: 88, position: 'Coach 1' },
            { frame: 23, score: 92, position: 'Coach 2' },
            { frame: 34, score: 85, position: 'Coach 3' },
            { frame: 45, score: 91, position: 'Coach 4' },
            { frame: 56, score: 87, position: 'Coach 5' },
            { frame: 67, score: 90, position: 'Coach 6' },
            { frame: 78, score: 89, position: 'Coach 7' },
            { frame: 89, score: 94, position: 'Train Tail' }
        ];

        coverageImages.forEach((img, index) => {
            const imageDiv = document.createElement('div');
            imageDiv.className = 'coverage-image';
            imageDiv.innerHTML = `
                <div class="coverage-placeholder">🚂</div>
                <div class="coverage-caption">
                    Frame ${img.frame}<br>
                    ${img.position}<br>
                    Score: ${img.score}%
                </div>
            `;
            coverageGrid.appendChild(imageDiv);
        });
    }

    downloadFile(type) {
        const videoId = document.getElementById('videoId')?.value || 'train_analysis';
        let filename, content, mimeType;

        switch (type) {
            case 'pdf':
                filename = `${videoId}_coverage_report.pdf`;
                content = 'PDF report content would be generated here using libraries like jsPDF';
                mimeType = 'application/pdf';
                break;
            case 'html':
                filename = `${videoId}_interactive_report.html`;
                content = this.generateHTMLReport();
                mimeType = 'text/html';
                break;
            case 'json':
                filename = `${videoId}_results.json`;
                content = JSON.stringify({
                    ...this.sampleData,
                    metadata: {
                        video_file: this.uploadedFile?.name || 'N/A',
                        generated_at: new Date().toISOString(),
                        video_id: videoId
                    }
                }, null, 2);
                mimeType = 'application/json';
                break;
            case 'zip':
                filename = `${videoId}_annotated_images.zip`;
                content = 'ZIP archive would contain all annotated images and processed coach videos';
                mimeType = 'application/zip';
                break;
            default:
                console.error('Unknown download type:', type);
                return;
        }

        // Create and trigger download
        try {
            const blob = new Blob([content], { type: mimeType });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            a.style.display = 'none';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

            // Show feedback
            this.showDownloadFeedback(filename);
        } catch (error) {
            console.error('Download error:', error);
            alert('Download failed. Please try again.');
        }
    }

    generateHTMLReport() {
        const timestamp = new Date().toLocaleString();
        const videoId = document.getElementById('videoId')?.value || 'train_analysis';
        
        return `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Train Analysis Report - ${videoId}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 40px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        .header { text-align: center; margin-bottom: 40px; border-bottom: 2px solid #1FB8CD; padding-bottom: 20px; }
        .header h1 { color: #1FB8CD; margin: 0 0 10px 0; }
        .metrics { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 40px; }
        .metric { background: #f8f9fa; padding: 20px; border-radius: 8px; text-align: center; border-left: 4px solid #1FB8CD; }
        .metric h3 { margin: 0 0 10px 0; color: #333; font-size: 14px; }
        .metric p { margin: 0; font-size: 28px; font-weight: bold; color: #1FB8CD; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #1FB8CD; color: white; }
        tr:nth-child(even) { background-color: #f8f9fa; }
        .footer { margin-top: 40px; text-align: center; color: #666; font-size: 12px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚂 Train Wagon Analysis Report</h1>
            <p><strong>Video:</strong> ${this.uploadedFile ? this.uploadedFile.name : 'N/A'}</p>
            <p><strong>Video ID:</strong> ${videoId}</p>
            <p><strong>Generated:</strong> ${timestamp}</p>
        </div>
        
        <div class="metrics">
            <div class="metric">
                <h3>Coaches Detected</h3>
                <p>${this.sampleData.coach_count}</p>
            </div>
            <div class="metric">
                <h3>Total Frames</h3>
                <p>${this.sampleData.total_frames}</p>
            </div>
            <div class="metric">
                <h3>Processing Time</h3>
                <p>${this.sampleData.processing_time}s</p>
            </div>
            <div class="metric">
                <h3>Coverage Images</h3>
                <p>${this.sampleData.coverage_images}</p>
            </div>
        </div>
        
        <h2>🚇 Coach Breakdown Analysis</h2>
        <table>
            <thead>
                <tr>
                    <th>Coach ID</th>
                    <th>Frames Extracted</th>
                    <th>Doors Open</th>
                    <th>Doors Closed</th>
                    <th>Total Detections</th>
                </tr>
            </thead>
            <tbody>
                ${this.sampleData.coaches.map(coach => `
                    <tr>
                        <td><strong>${coach.id}</strong></td>
                        <td>${coach.frames}</td>
                        <td>${coach.doors_open}</td>
                        <td>${coach.doors_closed}</td>
                        <td><strong>${coach.total_detections}</strong></td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
        
        <div class="footer">
            <p>Generated by Train Wagon Analysis System | © 2025</p>
        </div>
    </div>
</body>
</html>`;
    }

    showDownloadFeedback(filename) {
        // Create temporary notification
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: #1FB8CD;
            color: white;
            padding: 16px 24px;
            border-radius: 8px;
            z-index: 10000;
            font-size: 14px;
            font-weight: 500;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            max-width: 300px;
        `;
        notification.innerHTML = `
            <div style="display: flex; align-items: center; gap: 8px;">
                <span>✅</span>
                <div>
                    <div style="font-weight: 600;">Download Started</div>
                    <div style="font-size: 12px; opacity: 0.9;">${filename}</div>
                </div>
            </div>
        `;
        
        document.body.appendChild(notification);
        setTimeout(() => {
            if (document.body.contains(notification)) {
                document.body.removeChild(notification);
            }
        }, 4000);
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    try {
        new TrainAnalysisSystem();
        console.log('Train Analysis System initialized successfully');
    } catch (error) {
        console.error('Failed to initialize Train Analysis System:', error);
    }
});