# 📦 Installation Guide

Complete installation instructions for all platforms.

---

## 🚀 Quick Install (Recommended)

### Option 1: Using Make (Easiest)

```bash
make install
make test
```

### Option 2: Using pip

```bash
pip install -r requirements.txt
python create_video_optimized.py -i test_images -o test.mp4
```

### Option 3: Using Docker

```bash
docker-compose build
docker-compose up
```

---

## 📋 System Requirements

### Minimum
- **CPU**: 2 cores
- **RAM**: 512 MB
- **Disk**: 100 MB free
- **OS**: macOS 10.13+, Ubuntu 18.04+, Windows 10+

### Recommended
- **CPU**: 4+ cores (for parallel processing)
- **RAM**: 2 GB
- **Disk**: 1 GB free (for large projects)
- **SSD**: For better I/O performance

---

## 🔧 Prerequisites

### 1. Python Installation

**macOS:**
```bash
brew install python3
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install python3 python3-pip
```

**Windows:**
Download from [python.org](https://python.org) or use:
```bash
winget install Python.Python.3.11
```

### 2. FFmpeg Installation

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Windows:**
```bash
winget install Gyan.FFmpeg
```

Or download from [ffmpeg.org](https://ffmpeg.org/download.html)

### 3. Docker (Optional)

**macOS/Windows:**
Install [Docker Desktop](https://www.docker.com/products/docker-desktop/)

**Ubuntu:**
```bash
sudo apt install docker.io docker-compose
sudo usermod -aG docker $USER
```

---

## 📥 Installation Methods

### Method 1: Python Virtual Environment (Recommended)

```bash
# 1. Clone or download the project
cd video_maker_test

# 2. Create virtual environment
python3 -m venv venv

# 3. Activate virtual environment
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Test installation
python create_video_optimized.py --help
```

### Method 2: System-wide Installation

```bash
# Install globally (not recommended for multiple projects)
pip3 install -r requirements.txt

# Test
python3 create_video_optimized.py --help
```

### Method 3: Docker Installation

```bash
# 1. Navigate to project
cd video_maker_test

# 2. Build Docker image
docker-compose build

# 3. Test
docker-compose run video-creator --help
```

---

## ✅ Verification

### Verify Python
```bash
python3 --version
# Should show: Python 3.6 or higher
```

### Verify pip
```bash
pip3 --version
# Should show pip version
```

### Verify FFmpeg
```bash
ffmpeg -version
# Should show FFmpeg version info
```

### Verify Python Packages
```bash
pip3 list | grep -E "Pillow|tqdm|psutil"
# Should show:
# Pillow   X.X.X
# psutil   X.X.X
# tqdm     X.X.X
```

### Run Test
```bash
python create_video_optimized.py -i test_images -o test_output.mp4 -p 500 -q 480p
# Should complete successfully and create test_output.mp4
```

---

## 🐛 Troubleshooting

### "python3: command not found"

**Fix:**
```bash
# macOS
brew install python3

# Ubuntu
sudo apt install python3

# Windows - Add Python to PATH or use py:
py -3 create_video_optimized.py --help
```

### "pip: command not found"

**Fix:**
```bash
# Install pip
python3 -m ensurepip --upgrade

# Or on Ubuntu
sudo apt install python3-pip
```

### "ffmpeg: command not found"

**Fix:** Install FFmpeg (see Prerequisites section above)

### "ModuleNotFoundError: No module named 'PIL'"

**Fix:**
```bash
pip install Pillow tqdm psutil
```

### "Permission denied" (macOS/Linux)

**Fix:**
```bash
# Use virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Or install with --user
pip install --user -r requirements.txt
```

### Docker build fails

**Fix:**
```bash
# Check Docker is running
docker ps

# Clean and rebuild
docker-compose down
docker-compose build --no-cache
```

### "No images found" error

**Fix:**
- Verify images are in the correct folder
- Check filename format: `YYYYMMDD_HHmmss_*.jpg`
- Ensure files are JPG or PNG format

---

## 🔄 Updating

### Update Python Packages
```bash
pip install --upgrade -r requirements.txt
```

### Update Docker Image
```bash
docker-compose pull
docker-compose build --no-cache
```

---

## 🗑️ Uninstallation

### Remove Python Packages
```bash
pip uninstall Pillow tqdm psutil -y
```

### Remove Virtual Environment
```bash
deactivate  # If activated
rm -rf venv/
```

### Remove Docker Images
```bash
docker-compose down
docker rmi timelapse-video-creator
```

---

## 🌍 Platform-Specific Notes

### macOS
- Use Homebrew for easy installation
- FFmpeg typically installs without issues
- System may prompt for permissions on first run

### Ubuntu/Linux
- May need `sudo` for system-wide installs
- Add user to docker group to run without sudo:
  ```bash
  sudo usermod -aG docker $USER
  newgrp docker
  ```

### Windows
- Use PowerShell or Command Prompt
- Path separators use backslash `\`
- Consider using WSL2 for better performance:
  ```bash
  wsl --install
  ```

---

## 📊 Performance Tuning

### For Large Datasets (10,000+ images)

**Increase workers:**
```bash
python create_video_optimized.py -i large_folder -o video.mp4 -w 16
```

**Use SSD for temporary files:**
```bash
# Set temp directory to SSD location
export TEMP_STAMPED_DIR=/mnt/ssd/temp
```

### For Limited Memory

**Reduce workers:**
```bash
python create_video_optimized.py -i folder -o video.mp4 -w 2
```

**Lower quality:**
```bash
python create_video_optimized.py -i folder -o video.mp4 -q 480p
```

---

## 🔐 Security Notes

### Virtual Environment (Recommended)
- Isolates dependencies
- Prevents conflicts with system packages
- Easy to remove completely

### Docker (Most Secure)
- Complete isolation
- No system-level installs required
- Easy to deploy and share

---

## 📞 Getting Help

If installation fails:

1. **Check Prerequisites**: Ensure Python 3.6+ and FFmpeg are installed
2. **Verify Versions**: Run verification commands above
3. **Check Logs**: Read error messages carefully
4. **Try Docker**: If Python installation fails, Docker is easier
5. **Clean Install**: Remove and reinstall in fresh virtual environment

---

## ✨ Post-Installation

After successful installation:

1. **Read Quick Start**: `QUICK_START.md`
2. **Try Test Images**: `make test` or run with `test_images/`
3. **Read Full Docs**: `README.md`
4. **For Docker**: See `DOCKER_README.md`

---

**Installation Support**: See project documentation  
**Version**: 2.0  
**Last Updated**: October 2024
