# Video Creator - Usage Examples

## Unified Command (Auto-Detection)

The unified `create_video.py` script automatically detects whether your input contains images or audio files.

### Docker Usage

**Same command works for both images and audio:**

```bash
docker run --rm \
    -v "$(pwd)/input:/input:ro" \
    -v "$(pwd)/output:/output" \
    pegome/video-timelapse-creator:latest \
    -i /input -o /output/video.mp4 -q 720p
```

### Local Usage

**For images (auto-detected):**
```bash
python create_video.py -i test_images_720p -o output.mp4 -q 720p -p 1000
```

**For audio (auto-detected):**
```bash
python create_video.py -i test_audio -o output.mp4 -q 720p
```

**Force specific mode:**
```bash
python create_video.py -i ./input -o output.mp4 --mode audio
```

## Command Line Options

| Option | Description | Default | Applies To |
|--------|-------------|---------|------------|
| `-i, --input` | Input folder (images or audio) | Required | Both |
| `-o, --output` | Output video file | `output.mp4` | Both |
| `-q, --quality` | Video resolution (480p/720p/1080p) | `720p` | Both |
| `-w, --workers` | Number of parallel workers | CPU count | Both |
| `--mode` | Force mode (auto/images/audio) | `auto` | Both |
| `-p, --pause` | Duration per image in ms | `1000` | Images only |

## How Auto-Detection Works

The script examines the input folder and counts:
- **Image files**: `.jpg`, `.jpeg`, `.png`, `.bmp`, `.gif`, `.tiff`
- **Audio files**: `.mp3`, `.wav`, `.m4a`, `.aac`, `.mp4`, `.ogg`, `.flac`, `.3gp`, `.amr`

It automatically selects the appropriate mode based on which type is dominant.

## Migration from Old Commands

### Before (separate commands):
```bash
# Images
docker run --rm -v "$(pwd)/images:/input:ro" -v "$(pwd)/output:/output" \
    pegome/video-timelapse-creator:latest \
    -i /input -o /output/timelapse.mp4 -q 720p

# Audio  
docker run --rm -v "$(pwd)/audio:/input:ro" -v "$(pwd)/output:/output" \
    pegome/video-timelapse-creator:latest \
    --entrypoint python create_video_audio_sync.py \
    -a /input -o /output/audio_video.mp4 -q 720p
```

### After (unified command):
```bash
# Same command for both!
docker run --rm -v "$(pwd)/input:/input:ro" -v "$(pwd)/output:/output" \
    pegome/video-timelapse-creator:latest \
    -i /input -o /output/video.mp4 -q 720p
```

## Features

### Image Mode
- Parallel processing with multiprocessing
- Timestamp overlay on images
- Configurable duration per image
- Multiple resolution options

### Audio Mode  
- Perfect audio-video synchronization
- Black frames with centered timestamps
- Automatic audio concatenation
- Volume boost (+20dB)

## Requirements

- **Images**: Filenames must have `YYYYMMDD_HHmmss` format
- **Audio**: Filenames must have `YYYYMMDD_HHmmss` format
- **Docker**: FFmpeg included in image
- **Local**: FFmpeg must be installed separately
