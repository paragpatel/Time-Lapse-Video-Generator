# Time-Lapse Video Generator

This project provides scripts to generate time-lapse videos from a sequence of time-stamped image files, offering two different processing engines:

- **Python/MoviePy Engine**: Highly reliable solution with advanced image manipulation, scaling, and text overlays
- **Bash/FFmpeg Engine**: Lightning-fast raw encoding for maximum performance

The entire workflow is containerized using Docker for consistent, reliable execution across any system.

---

## 🚀 Prerequisites

You need the following installed on your system:

1. **Docker Desktop** or **Docker Engine** (required for containerized execution)
2. **Python 3.10+** (optional, only for local execution)
3. **FFmpeg** (optional, only for local Bash script execution)

---

## 🛠 Project Files

| File | Description | Engine |
|------|-------------|--------|
| `timelapse_moviepy.py` | Python script using MoviePy for reliable video processing, image scaling, and timestamp overlay | Python |
| `create_video.sh` | Bash script using FFmpeg for extremely fast video creation | Bash |
| `Dockerfile` | Defines the isolated environment with all dependencies and security policy fixes | Docker |
| `requirements.txt` | Python dependencies (moviepy, Pillow) with tested versions | Python |
| `run_timelapse.sh` | Primary wrapper script that handles Docker build, volume mounting, and engine execution | Bash/Docker |

---

## 📋 Image File Naming Convention

Images **must** be named with timestamps at the beginning of the filename:

```
Format: YYYYMMDD_HHmmss_[optional_description].[ext]
Example: 20250107_143022_camera1.jpg
```

Supported image formats: `.png`, `.jpg`, `.jpeg` (case-insensitive)

---

## 🐳 Dockerized Execution (Recommended)

Using Docker ensures you always run with the exact tested versions of all dependencies.

### Step 1: Make the Wrapper Executable

```bash
chmod +x run_timelapse.sh
```

### Step 2: Choose Your Engine

Use the `run_timelapse.sh` script with the `-e` flag to specify which engine to run.

| Engine Option | Script Used | Best For |
|--------------|-------------|----------|
| `-e python` | `timelapse_moviepy.py` | Reliability, image scaling, text overlays |
| `-e bash` | `create_video.sh` | Maximum speed, resource efficiency |

### Example 1: Python/MoviePy Engine (Reliable)

```bash
./run_timelapse.sh \
    -e python \
    -i test_images \
    -o output/final_reliable.mp4 \
    -p 500 \
    -q 720p
```

### Example 2: Bash/FFmpeg Engine (Fastest)

```bash
./run_timelapse.sh \
    -e bash \
    -i test_images \
    -o output/final_fast.mp4 \
    -p 500 \
    -q 720p
```

### Command-Line Arguments

| Argument | Description | Default | Example |
|----------|-------------|---------|---------|
| `-e` | Engine choice (`python` or `bash`) | **Required** | `-e python` |
| `-i` | Input folder containing images | **Required** | `-i test_images` |
| `-o` | Output video file path | `output/timelapse.mp4` | `-o final.mp4` |
| `-p` | Duration per image in milliseconds | `1000` | `-p 500` |
| `-q` | Video resolution | `720p` | `-q 1080p` |

**Supported resolutions**: `480p` (854x480), `720p` (1280x720), `1080p` (1920x1080)

---

## 🖥 Local Execution (Advanced Users)

If you prefer to run scripts directly on your host machine without Docker:

### Step 1: Install Dependencies

#### For Python Engine:
```bash
pip install -r requirements.txt
```

#### For Bash Engine:
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg

# Check installation
ffmpeg -version
```

### Step 2: Run Python Engine Locally

```bash
python timelapse_moviepy.py \
    -i /path/to/images \
    -o output_video.mp4 \
    -p 500 \
    -q 720p
```

### Step 3: Run Bash Engine Locally

```bash
chmod +x create_video.sh

./create_video.sh \
    -i /path/to/images \
    -o output_video.mp4 \
    -p 500 \
    -q 720p
```

**Note**: Local execution requires manual dependency management and may produce inconsistent results across different systems.

---

## ⚡ Performance Comparison

| Metric | Python/MoviePy | Bash/FFmpeg |
|--------|----------------|-------------|
| **Speed** | Moderate (3-5x slower) | ⚡ Fastest |
| **Memory Usage** | High (~500MB-2GB) | Low (~100-200MB) |
| **CPU Usage** | Higher overhead | Optimized |
| **Image Scaling** | Advanced (contain mode) | Basic |
| **Text Overlay** | High quality | Basic |
| **Dependencies** | Many (Python, MoviePy, ImageMagick) | Minimal (FFmpeg only) |
| **Best For** | Quality & features | Speed & efficiency |

### When to Use Each Engine:

**Python/MoviePy** ✅
- Need high-quality image scaling
- Want advanced text overlays
- Quality over speed
- Complex processing requirements

**Bash/FFmpeg** ✅
- Processing large batches (100+ images)
- Production environments
- Resource-constrained systems
- Maximum speed is priority

---

## 🔧 Troubleshooting

### Issue: "moov atom not found" error

**Cause**: FFmpeg failed to create valid MP4 segments  
**Solution**: Check that input images are valid and not corrupted

```bash
# Verify images
file test_images/*.jpg

# Check FFmpeg logs
docker run --rm -v $(pwd)/test_images:/app/test_images timelapse-maker bash -c "ls -lh /app/test_images"
```

### Issue: "Unable to read font" error (Python engine)

**Cause**: ImageMagick cannot find the specified font  
**Solution**: The Dockerfile installs DejaVu fonts automatically. If using locally, install fonts:

```bash
# macOS
brew install fontconfig

# Ubuntu/Debian
sudo apt-get install fonts-dejavu-core
```

### Issue: Container exits immediately

**Cause**: Input folder path is incorrect  
**Solution**: Ensure the input folder exists and contains images:

```bash
ls -la test_images/
```

### Issue: Permission denied on output folder

**Solution**: Ensure the output folder exists and has write permissions:

```bash
mkdir -p output
chmod 755 output
```

---

## 📁 Project Structure

```
.
├── Dockerfile                 # Container definition
├── requirements.txt           # Python dependencies
├── timelapse_moviepy.py      # Python engine
├── create_video.sh           # Bash engine
├── run_timelapse.sh          # Docker wrapper script
├── test_images/              # Input images folder
│   ├── 20250107_120000.jpg
│   ├── 20250107_120100.jpg
│   └── ...
└── output/                   # Output videos folder
    └── final.mp4
```

---

## 🎬 Output Video Specifications

- **Codec**: H.264 (libx264)
- **Pixel Format**: yuv420p (compatible with most players)
- **Frame Rate**: 1 fps (configurable)
- **Aspect Ratio**: Maintains original with letterboxing
- **Text Overlay**: Timestamp in DD/MM/YYYY HH.MM.SS format (bottom-right)

---

## 📝 License

This project is provided as-is for educational and commercial use.

---

## 🤝 Contributing

Feel free to submit issues or pull requests for improvements!

---

## 💡 Tips

1. **Always use Docker for consistent results** across different systems
2. **Use the Bash engine** for large batches to save time
3. **Use the Python engine** when you need precise control over image quality
4. **Test with a small batch** (3-5 images) before processing hundreds
5. **Organize images in chronological order** by using proper timestamp naming

---

## 📞 Support

For issues or questions:
1. Check the Troubleshooting section
2. Verify your image filenames follow the naming convention
3. Ensure Docker is running properly
4. Check FFmpeg/Python logs for specific errors