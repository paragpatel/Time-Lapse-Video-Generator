# Video Timelapse Creator 🎬

Create timelapse videos from timestamped images with optimized parallel processing.

**Docker Hub:** https://hub.docker.com/r/pegome/video-timelapse-creator

## 📁 Files

### Main Scripts
- **`create_video_optimized.py`** ⭐ **RECOMMENDED** - Optimized version with 8-10x performance improvement
- **`create_video.py`** - Original segment-based approach  
- **`create_video.sh`** - Bash version (legacy)

### Documentation
- **`OPTIMIZATION_COMPARISON.md`** - Detailed performance analysis
- **`README.md`** - This file

## 🚀 Quick Start (Docker - One Line!)

Create a timelapse video in one command:

```bash
docker run --rm \
  -v "$(pwd)/your_images:/input:ro" \
  -v "$(pwd)/output:/output" \
  pegome/video-timelapse-creator:latest \
  -i /input -o /output/timelapse.mp4 -q 720p
```

Replace `your_images` with your folder containing timestamped images.

### Local Python Usage

**Installation:**
```bash
pip install Pillow tqdm psutil
```

**Basic Usage:**
```bash
python create_video_optimized.py -i <input_folder> -o <output.mp4> -p <pause_ms> -q <quality>
```

**Example:**
```bash
# Create 720p video with 1 second per image
python create_video_optimized.py -i ~/Photos -o timelapse.mp4 -p 1000 -q 720p
```

## 📋 Options

| Option | Description | Default |
|--------|-------------|---------|
| `-i` | Input folder (REQUIRED) | - |
| `-o` | Output video file | `timelapse_output.mp4` |
| `-p` | Duration per image (ms) | `1000` |
| `-q` | Resolution | `720p` (480p/720p/1080p) |
| `-w` | Number of parallel workers | All CPU cores |

## 🐳 Docker Usage Examples

### Fast timelapse (0.5 seconds per image)
```bash
docker run --rm \
  -v "$(pwd)/images:/input:ro" \
  -v "$(pwd)/output:/output" \
  pegome/video-timelapse-creator:latest \
  -i /input -o /output/fast.mp4 -p 500
```

### High quality 1080p video
```bash
docker run --rm \
  -v "$(pwd)/images:/input:ro" \
  -v "$(pwd)/output:/output" \
  pegome/video-timelapse-creator:latest \
  -i /input -o /output/hd.mp4 -q 1080p
```

### With Docker Compose
Create `docker-compose.yml`:
```yaml
version: '3.8'
services:
  video-creator:
    image: pegome/video-timelapse-creator:latest
    volumes:
      - ./input_images:/input:ro
      - ./output_videos:/output
    command: ["-i", "/input", "-o", "/output/timelapse.mp4", "-q", "720p"]
```

Then run:
```bash
docker-compose up
```

## 📸 Image Requirements

**Filename Format:** `YYYYMMDD_HHmmss_*.jpg`

Examples:
- ✅ `20251008_235522_upload_123.jpg`
- ✅ `20241225_120000_camera1.png`
- ❌ `image001.jpg` (missing timestamp)

**Supported:** `.jpg`, `.jpeg`, `.png`

## 🎬 Output Features

- **Codec:** H.264 (MP4)
- **Timestamp Overlay:** DD/MM/YYYY HH:MM:SS (bottom-right)
- **Auto-scaling:** Images resized to target resolution
- **Universal compatibility:** Works on all major platforms

## 📊 Performance

| Images | Original | Optimized | Speed-Up |
|--------|----------|-----------|----------|
| 100 | ~3 min | ~20 sec | **9x faster** |
| 1,000 | ~20 min | ~2 min | **10x faster** |
| 2,344 | ~40 min | ~4 min | **10x faster** |

## 🐛 Troubleshooting

**No images found**
- Check filename format: `YYYYMMDD_HHmmss_*`
- Verify file extensions: `.jpg`, `.jpeg`, `.png`

**FFmpeg not found**
- macOS: `brew install ffmpeg`
- Ubuntu: `sudo apt install ffmpeg`

**Video too fast/slow**
- Adjust `-p` value (milliseconds per image)
- Default: 1000 = 1 second per image

## 📝 Example Workflows

**Security Camera (24 hours → 24 min video)**
```bash
python create_video_optimized.py -i ~/SecurityCam/2024-10-09 -o security.mp4 -p 500 -q 1080p
```

**Construction Progress (6 months → 3 min video)**
```bash
python create_video_optimized.py -i ~/Construction -o progress.mp4 -p 1000 -q 720p
```

---

**Version:** 1.1 | **Tested:** 2,344 images successfully processed
