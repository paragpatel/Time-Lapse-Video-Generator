# Docker Setup for Timelapse Video Creator

This document explains how to use Docker to run the optimized timelapse video creation script.

## 📋 Prerequisites

- Docker installed ([Get Docker](https://docs.docker.com/get-docker/))
- Docker Compose installed (included with Docker Desktop)

## 🚀 Quick Start

### 1. Build the Docker Image

```bash
docker-compose build
```

### 2. Prepare Your Directories

Create the required directories:

```bash
mkdir -p input_images output_videos temp
```

Place your timestamped images in `input_images/` folder.

### 3. Run the Container

**Basic usage:**
```bash
docker-compose up
```

**Run in detached mode (background):**
```bash
docker-compose up -d
```

**View logs:**
```bash
docker-compose logs -f
```

## ⚙️ Configuration

### Customize Parameters in docker-compose.yml

Edit the `command` section in `docker-compose.yml`:

```yaml
command: [
  "-i", "/input",
  "-o", "/output/my_video.mp4",  # Output filename
  "-p", "500",                     # Duration per image (ms)
  "-q", "1080p",                   # Quality (480p/720p/1080p)
  "-w", "8"                        # Number of workers
]
```

### Resource Limits

Adjust CPU and memory limits in `docker-compose.yml`:

```yaml
deploy:
  resources:
    limits:
      cpus: '8'        # Max CPUs
      memory: 4G       # Max memory
    reservations:
      cpus: '4'        # Min CPUs
      memory: 1G       # Min memory
```

## 🎯 Usage Examples

### Example 1: High-Quality Security Camera Timelapse

```yaml
command: [
  "-i", "/input",
  "-o", "/output/security_24h.mp4",
  "-p", "500",         # 0.5s per image
  "-q", "1080p",       # Full HD
  "-w", "8"            # 8 parallel workers
]
```

### Example 2: Fast Processing with Lower Quality

```yaml
command: [
  "-i", "/input",
  "-o", "/output/quick_timelapse.mp4",
  "-p", "250",         # 0.25s per image
  "-q", "480p",        # Lower quality
  "-w", "12"           # Max workers
]
```

### Example 3: Slow Timelapse (1 second per frame)

```yaml
command: [
  "-i", "/input",
  "-o", "/output/slow_timelapse.mp4",
  "-p", "1000",        # 1s per image
  "-q", "720p",
  "-w", "4"
]
```

## 🐳 Docker Commands

### Build the Image

```bash
docker-compose build
```

### Run the Container

```bash
# Run once and remove
docker-compose up

# Run in background
docker-compose up -d

# Stop running container
docker-compose down
```

### Using Docker Directly (Without Compose)

**Build:**
```bash
docker build -t timelapse-creator .
```

**Run:**
```bash
docker run --rm \
  -v $(pwd)/input_images:/input:ro \
  -v $(pwd)/output_videos:/output \
  timelapse-creator \
  -i /input \
  -o /output/timelapse.mp4 \
  -p 1000 \
  -q 720p \
  -w 4
```

## 📁 Directory Structure

```
video_maker_test/
├── Dockerfile                  # Docker image definition
├── docker-compose.yml          # Docker Compose configuration
├── requirements.txt            # Python dependencies
├── create_video_optimized.py   # Main script
├── input_images/              # Place your images here
│   ├── 20241008_120000_img1.jpg
│   ├── 20241008_120030_img2.jpg
│   └── ...
├── output_videos/             # Generated videos appear here
│   └── timelapse.mp4
└── temp/                      # Temporary files (auto-cleaned)
```

## 🔧 Environment Variables

You can set these in `docker-compose.yml`:

```yaml
environment:
  - PYTHONUNBUFFERED=1           # Real-time log output
  - OMP_NUM_THREADS=4            # OpenMP thread limit
```

## 📊 Monitoring

### View Real-Time Progress

```bash
docker-compose logs -f
```

### Check Container Status

```bash
docker-compose ps
```

### View Resource Usage

```bash
docker stats timelapse-video-creator
```

## 🐛 Troubleshooting

### Container Exits Immediately

Check logs:
```bash
docker-compose logs
```

Common issues:
- No images in input folder
- Invalid filename format
- Permissions issues

### Permission Denied Errors

Make sure directories are writable:
```bash
chmod -R 755 output_videos temp
```

### Out of Memory

Increase memory limit in `docker-compose.yml`:
```yaml
limits:
  memory: 4G
```

Or reduce workers:
```yaml
command: ["-w", "2"]
```

### FFmpeg Errors

The container includes FFmpeg. If you see errors:
1. Check input image formats (JPG, PNG supported)
2. Verify image filenames match pattern: `YYYYMMDD_HHmmss_*.jpg`
3. Check logs for specific FFmpeg error messages

## 🔄 Multi-Instance Processing

Process multiple folders in parallel:

```yaml
version: '3.8'

services:
  video-creator-1:
    build: .
    volumes:
      - ./folder1:/input:ro
      - ./output:/output
    command: ["-i", "/input", "-o", "/output/video1.mp4"]

  video-creator-2:
    build: .
    volumes:
      - ./folder2:/input:ro
      - ./output:/output
    command: ["-i", "/input", "-o", "/output/video2.mp4"]
```

Run all:
```bash
docker-compose up
```

## 📦 Image Size

The Docker image is approximately **600-800 MB** and includes:
- Python 3.11 slim base
- FFmpeg
- Pillow, tqdm, psutil

## 🔐 Security Notes

- Input directory is mounted as read-only (`:ro`)
- Container runs as non-root user (recommended for production)
- No network access required
- Temporary files are isolated in container

## 🚀 Performance Tips

1. **Use SSD storage** for input/output volumes
2. **Increase workers** (`-w`) based on CPU cores
3. **Use tmpfs** for temp directory (faster):
   ```yaml
   tmpfs:
     - /app/temp_stamped_images
   ```
4. **Batch processing**: Process multiple folders sequentially

## 📝 Example Workflow

```bash
# 1. Prepare
mkdir -p input_images output_videos temp

# 2. Copy your images
cp ~/Photos/Timelapse/* input_images/

# 3. Build
docker-compose build

# 4. Run
docker-compose up

# 5. Check output
ls -lh output_videos/

# 6. Cleanup
docker-compose down
rm -rf temp/*
```

## 🔗 Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [FFmpeg Documentation](https://ffmpeg.org/documentation.html)
- Main README.md for script usage details

---

**Version**: 1.0  
**Last Updated**: October 2024
