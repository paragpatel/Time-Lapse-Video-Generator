"""
Shared utilities for video creation scripts.
Contains common functions for timestamp parsing, image processing, and video encoding.
"""

import os
import re
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import psutil

# --- Configuration Constants ---
FPS = 1
TEXT_COLOR = (255, 255, 255)  # White in RGB
FONT_SIZE_SMALL = 30  # Small font for image mode
FONT_SIZE_LARGE = 60  # Large font for audio mode
BOX_COLOR = (0, 0, 0, 128)  # Black with transparency (RGBA)
BOX_PADDING_SMALL = 10
BOX_PADDING_LARGE = 20


# --- Resolution Helper ---
def get_target_resolution(quality_str):
    """Maps a quality string (e.g., '720p') to a resolution tuple (width, height)."""
    resolutions = {
        "480p": (854, 480),
        "720p": (1280, 720),
        "1080p": (1920, 1080),
    }
    return resolutions.get(quality_str, (1280, 720))


# --- Timestamp Parsing ---
def parse_timestamp_from_filename(filename):
    """
    Extracts YYYYMMDD_HHmmss from the start of the filename.
    Returns: datetime object or None if format is invalid
    """
    match = re.match(r'^(\d{8})_(\d{6})', filename)
    if match:
        raw_ts = match.group(0)
        # Parse: YYYYMMDD_HHmmss
        dt = datetime.strptime(raw_ts, "%Y%m%d_%H%M%S")
        return dt
    else:
        return None


def format_timestamp_from_filename(filename):
    """
    Extracts YYYYMMDD_HHmmss from the start of the filename.
    Returns: DD/MM/YYYY HH:MM:SS formatted string
    """
    match = re.match(r'^(\d{8})_(\d{6})', filename)

    if match:
        raw_ts = match.group(0)

        year = raw_ts[0:4]
        month = raw_ts[4:6]
        day = raw_ts[6:8]

        hour = raw_ts[9:11]
        minute = raw_ts[11:13]
        second = raw_ts[13:15]

        return f"{day}/{month}/{year} {hour}:{minute}:{second}"
    else:
        return None


def format_datetime_to_display(dt):
    """
    Formats a datetime object to DD/MM/YYYY HH:MM:SS string.
    """
    return dt.strftime("%d/%m/%Y %H:%M:%S")


# --- Memory Tracking ---
def get_memory_usage():
    """Get current process memory usage in MB."""
    process = psutil.Process()
    return process.memory_info().rss / 1024 / 1024  # Convert bytes to MB


# --- Font Loading ---
def load_font(size=FONT_SIZE_SMALL):
    """
    Attempts to load a system font, falls back to default if unavailable.
    """
    try:
        font_paths = [
            "/System/Library/Fonts/Helvetica.ttc",  # macOS
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
            "C:\\Windows\\Fonts\\arial.ttf",  # Windows
        ]
        for font_path in font_paths:
            if os.path.exists(font_path):
                return ImageFont.truetype(font_path, size)
        return ImageFont.load_default()
    except Exception:
        return ImageFont.load_default()


# --- Image Processing ---
def create_frame_with_timestamp(image_path, timestamp_text, target_resolution,
                                position='bottom-right', font_size=FONT_SIZE_SMALL,
                                max_upscale=2.0):
    """
    Creates a frame from an image with a timestamp overlay.

    Args:
        image_path: Path to source image (or None for black frame)
        timestamp_text: Text to display on frame
        target_resolution: (width, height) tuple
        position: 'bottom-right' or 'center'
        font_size: Font size for timestamp
        max_upscale: Maximum upscaling factor allowed (default: 2.0)

    Returns:
        PIL Image object
    """
    # Load or create base image
    if image_path and os.path.exists(image_path):
        img = Image.open(image_path)
    else:
        img = Image.new('RGB', target_resolution, (0, 0, 0))

    # Convert to RGB if necessary
    if img.mode != 'RGB':
        img = img.convert('RGB')

    # Calculate upscale factors
    width_scale = target_resolution[0] / img.width
    height_scale = target_resolution[1] / img.height
    max_scale = max(width_scale, height_scale)

    # Determine scaling strategy based on upscale factor
    if max_scale > max_upscale:
        # Limit upscaling to max_upscale, then letterbox
        # Scale to max allowed size maintaining aspect ratio
        scale_factor = min(max_upscale, width_scale, height_scale)
        new_width = int(img.width * scale_factor)
        new_height = int(img.height * scale_factor)

        try:
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        except AttributeError:
            img = img.resize((new_width, new_height), Image.LANCZOS)

        # Center the scaled image in target resolution (letterbox)
        final_img = Image.new('RGB', target_resolution, (0, 0, 0))
        paste_x = (target_resolution[0] - new_width) // 2
        paste_y = (target_resolution[1] - new_height) // 2
        final_img.paste(img, (paste_x, paste_y))
    else:
        # Original scale-to-fill logic (upscaling is acceptable)
        img_aspect = img.width / img.height
        target_aspect = target_resolution[0] / target_resolution[1]

        if img_aspect > target_aspect:
            # Image is wider - scale based on height
            new_height = target_resolution[1]
            new_width = int(new_height * img_aspect)
        else:
            # Image is taller or same - scale based on width
            new_width = target_resolution[0]
            new_height = int(new_width / img_aspect)

        # Resize image to fill dimensions
        try:
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        except AttributeError:
            img = img.resize((new_width, new_height), Image.LANCZOS)

        # Crop to exact target size (center crop)
        final_img = Image.new('RGB', target_resolution, (0, 0, 0))
        offset_x = (new_width - target_resolution[0]) // 2
        offset_y = (new_height - target_resolution[1]) // 2

        # If image is smaller than target, center it
        if new_width < target_resolution[0] or new_height < target_resolution[1]:
            paste_x = (target_resolution[0] - new_width) // 2
            paste_y = (target_resolution[1] - new_height) // 2
            final_img.paste(img, (paste_x, paste_y))
        else:
            # Crop from center
            cropped = img.crop((offset_x, offset_y,
                               offset_x + target_resolution[0],
                               offset_y + target_resolution[1]))
            final_img = cropped

    # Add timestamp overlay
    draw = ImageDraw.Draw(final_img, 'RGBA')
    font = load_font(font_size)

    # Get text bounding box
    bbox = draw.textbbox((0, 0), timestamp_text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # Determine padding based on font size
    padding = BOX_PADDING_LARGE if font_size >= FONT_SIZE_LARGE else BOX_PADDING_SMALL

    # Position based on mode
    if position == 'center':
        text_x = (target_resolution[0] - text_width) // 2
        text_y = (target_resolution[1] - text_height) // 2
    else:  # bottom-right
        text_x = target_resolution[0] - text_width - 20
        text_y = target_resolution[1] - text_height - 20

    # Draw background box
    box_coords = [
        (text_x - padding, text_y - padding),
        (text_x + text_width + padding, text_y + text_height + padding)
    ]
    draw.rectangle(box_coords, fill=BOX_COLOR)

    # Draw text
    draw.text((text_x, text_y), timestamp_text, font=font, fill=TEXT_COLOR)

    return final_img


# --- Progress Display Helper ---
def print_stage_header(stage_num, total_stages, stage_name):
    """Print a formatted stage header."""
    print(f"\n{'='*60}")
    print(f"STAGE {stage_num}/{total_stages}: {stage_name}")
    print(f"{'='*60}")


# --- File Discovery ---
def discover_image_files(folder_path):
    """
    Discovers image files in the given folder.
    Returns: List of file paths sorted alphabetically
    """
    image_extensions = ('.jpg', '.jpeg', '.png')

    all_files = [
        os.path.join(folder_path, f)
        for f in os.listdir(folder_path)
        if f.lower().endswith(image_extensions)
    ]
    all_files.sort()
    return all_files


# --- Resolution Detection ---
def detect_source_resolution(image_files, sample_size=20):
    """
    Detects the average/common resolution of source images.

    Args:
        image_files: List of image file paths
        sample_size: Number of images to sample (default: 20)

    Returns:
        Tuple (width, height) representing the common resolution
    """
    if not image_files:
        return None

    # Sample a subset of images
    sample_count = min(sample_size, len(image_files))
    sample_indices = [int(i * len(image_files) / sample_count) for i in range(sample_count)]

    resolutions = []
    for idx in sample_indices:
        try:
            with Image.open(image_files[idx]) as img:
                resolutions.append((img.width, img.height))
        except Exception:
            continue

    if not resolutions:
        return None

    # Find the most common resolution
    from collections import Counter
    most_common = Counter(resolutions).most_common(1)[0][0]
    return most_common


def calculate_smart_resolution(source_resolution, requested_quality, max_upscale=2.0):
    """
    Calculates the best output resolution based on source image size.
    Prevents excessive upscaling by limiting to max_upscale factor.

    Args:
        source_resolution: (width, height) of source images
        requested_quality: User's requested quality string (e.g., "720p")
        max_upscale: Maximum upscaling factor allowed (default: 2.0)

    Returns:
        Tuple (width, height, adjusted_quality_str)
    """
    if source_resolution is None:
        return get_target_resolution(requested_quality) + (requested_quality,)

    src_width, src_height = source_resolution
    target_resolution = get_target_resolution(requested_quality)
    target_width, target_height = target_resolution

    # Calculate upscale factors
    width_scale = target_width / src_width
    height_scale = target_height / src_height
    max_scale = max(width_scale, height_scale)

    # If upscaling is within limits, use requested resolution
    if max_scale <= max_upscale:
        return target_width, target_height, requested_quality

    # Otherwise, scale down to respect max_upscale limit
    new_width = int(src_width * max_upscale)
    new_height = int(src_height * max_upscale)

    # Round to nearest standard resolution
    standard_resolutions = [
        (426, 240, "240p"),
        (640, 360, "360p"),
        (854, 480, "480p"),
        (1280, 720, "720p"),
        (1920, 1080, "1080p"),
    ]

    # Find closest standard resolution that's smaller or equal
    for std_width, std_height, quality_str in standard_resolutions:
        if std_width <= new_width and std_height <= new_height:
            best_res = (std_width, std_height, quality_str)

    # If no standard resolution fits, use calculated dimensions
    if 'best_res' not in locals():
        best_res = (new_width, new_height, f"{new_height}p")

    return best_res
