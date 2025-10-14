FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies (FFmpeg)
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application scripts
COPY create_video.py .
COPY create_video_optimized.py .
COPY create_video_audio_sync.py .
COPY video_common.py .

# Create directories for input/output
RUN mkdir -p /input /output /app/temp_stamped_images /app/temp_audio_segments

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Default command (can be overridden)
# Uses intelligent auto-detection for images or audio
ENTRYPOINT ["python", "create_video.py"]
CMD ["-i", "/input", "-o", "/output/output.mp4", "-q", "720p"]
