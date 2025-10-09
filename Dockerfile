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

# Copy the application script
COPY create_video_optimized.py .

# Create directories for input/output
RUN mkdir -p /input /output /app/temp_stamped_images

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Default command (can be overridden)
ENTRYPOINT ["python", "create_video_optimized.py"]
CMD ["-i", "/input", "-o", "/output/timelapse_output.mp4"]
