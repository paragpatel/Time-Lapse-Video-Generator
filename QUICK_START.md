# 🚀 Quick Start Guide

## Choose Your Method

### Method 1: Direct Python (Fastest Setup)

**Requirements:**
- Python 3.6+
- FFmpeg

**Install:**
```bash
pip install Pillow tqdm psutil
```

**Run:**
```bash
python create_video_optimized.py -i ~/Photos -o video.mp4 -p 1000 -q 720p
```

---

### Method 2: Docker (Isolated Environment)

**Requirements:**
- Docker
- Docker Compose

**Run:**
```bash
# 1. Build
docker-compose build

# 2. Add your images to input_images/

# 3. Run
docker-compose up

# 4. Video appears in output_videos/
```

---

## 📋 Parameters

| Flag | Description | Default | Example |
|------|-------------|---------|---------|
| `-i` | Input folder | Required | `-i ~/Photos` |
| `-o` | Output file | `timelapse_output.mp4` | `-o video.mp4` |
| `-p` | Duration per image (ms) | `1000` | `-p 500` |
| `-q` | Quality | `720p` | `-q 1080p` |
| `-w` | Workers (parallel) | All CPUs | `-w 8` |

---

## 🎬 Examples

### Security Camera (24 hours → 20 min video)
```bash
python create_video_optimized.py \
  -i ~/SecurityCam/2024-10-09 \
  -o security.mp4 \
  -p 500 \
  -q 1080p
```

### Construction Progress (6 months → 3 min video)
```bash
python create_video_optimized.py \
  -i ~/Construction \
  -o progress.mp4 \
  -p 1000 \
  -q 720p
```

### Fast Timelapse (0.25s per image)
```bash
python create_video_optimized.py \
  -i ~/Timelapse \
  -o fast.mp4 \
  -p 250 \
  -q 480p \
  -w 12
```

---

## 📸 Image Requirements

**Filename Format:**
```
YYYYMMDD_HHmmss_*.jpg
```

**Examples:**
- ✅ `20241008_235522_cam1.jpg`
- ✅ `20241225_120000_photo.png`
- ❌ `image001.jpg` (no timestamp)

**Supported:** `.jpg`, `.jpeg`, `.png`

---

## 🐛 Troubleshooting

**No images found:**
- Check filename format matches `YYYYMMDD_HHmmss_*`

**FFmpeg not found:**
- macOS: `brew install ffmpeg`
- Ubuntu: `sudo apt install ffmpeg`

**Too slow:**
- Increase workers: `-w 12`
- Lower quality: `-q 480p`

---

## 📊 Performance

| Images | Time (8 workers) | Speed |
|--------|------------------|-------|
| 100 | ~5 seconds | Fast |
| 1,000 | ~30 seconds | Fast |
| 2,344 | ~60 seconds | Tested ✓ |
| 10,000 | ~4 minutes | Estimated |

---

## 📚 More Info

- **Full Docs**: See `README.md`
- **Docker**: See `DOCKER_README.md`
- **Optimization Details**: See `OPTIMIZATION_COMPARISON.md`
