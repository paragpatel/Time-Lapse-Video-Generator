import argparse
import os
import re
import shutil
import subprocess
from tqdm import tqdm
from PIL import Image, ImageDraw, ImageFont
import multiprocessing as mp
from multiprocessing import Pool
import psutil
import time

# --- Configuration Constants ---
TEMP_STAMPED_DIR = "./temp_stamped_images"
FPS = 1
TEXT_COLOR = (255, 255, 255)  # White in RGB
FONT_SIZE = 30
BOX_COLOR = (0, 0, 0, 128)  # Black with 50% opacity (RGBA)
BOX_PADDING = 10
MAX_WORKERS = mp.cpu_count()  # Default: use all CPU cores

# --- Function to Get Target Resolution ---
def get_target_resolution(quality_str):
    """Maps a quality string (e.g., '720p') to a resolution tuple (width, height)."""
    resolutions = {
        "480p": (854, 480),
        "720p": (1280, 720),
        "1080p": (1920, 1080),
    }
    return resolutions.get(quality_str, (1280, 720))

# --- Function to Format Timestamp ---
def format_timestamp(filename):
    """
    Extracts YYYYMMDD_HHmmss from the start of the filename.
    Returns: DD/MM/YYYY HH:MM:SS
    """
    # Regex to capture YYYYMMDD_HHmmss at the start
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

# --- Memory Tracking Helper ---
def get_memory_usage():
    """Get current process memory usage in MB."""
    process = psutil.Process()
    return process.memory_info().rss / 1024 / 1024  # Convert bytes to MB

# --- Function to Add Timestamp to Image ---
def add_timestamp_to_image(image_path, timestamp_text, target_size, output_path, max_upscale=2.0):
    """
    Opens an image, resizes it, adds a timestamp overlay, and saves it.

    Args:
        image_path: Path to the source image
        timestamp_text: Text to overlay on the image
        target_size: Tuple (width, height) for the output size
        output_path: Path where the stamped image will be saved
    """
    try:
        # Open and process the image
        img = Image.open(image_path)

        # Convert to RGB if necessary (handles RGBA, grayscale, etc.)
        if img.mode != 'RGB':
            img = img.convert('RGB')

        # Calculate upscale factors
        width_scale = target_size[0] / img.width
        height_scale = target_size[1] / img.height
        max_scale = max(width_scale, height_scale)

        # Determine scaling strategy based on upscale factor
        if max_scale > max_upscale:
            # Limit upscaling to max_upscale, then letterbox
            scale_factor = min(max_upscale, width_scale, height_scale)
            new_width = int(img.width * scale_factor)
            new_height = int(img.height * scale_factor)

            try:
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            except AttributeError:
                img = img.resize((new_width, new_height), Image.LANCZOS)

            # Center the scaled image in target resolution (letterbox)
            final_img = Image.new('RGB', target_size, (0, 0, 0))
            paste_x = (target_size[0] - new_width) // 2
            paste_y = (target_size[1] - new_height) // 2
            final_img.paste(img, (paste_x, paste_y))
        else:
            # Original scale-to-fill logic (upscaling is acceptable)
            img_aspect = img.width / img.height
            target_aspect = target_size[0] / target_size[1]

            if img_aspect > target_aspect:
                # Image is wider - scale based on height
                new_height = target_size[1]
                new_width = int(new_height * img_aspect)
            else:
                # Image is taller or same - scale based on width
                new_width = target_size[0]
                new_height = int(new_width / img_aspect)

            # Resize image to fill dimensions
            try:
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            except AttributeError:
                img = img.resize((new_width, new_height), Image.LANCZOS)

            # Crop to exact target size (center crop)
            final_img = Image.new('RGB', target_size, (0, 0, 0))
            offset_x = (new_width - target_size[0]) // 2
            offset_y = (new_height - target_size[1]) // 2

            # If image is smaller than target, center it
            if new_width < target_size[0] or new_height < target_size[1]:
                paste_x = (target_size[0] - new_width) // 2
                paste_y = (target_size[1] - new_height) // 2
                final_img.paste(img, (paste_x, paste_y))
            else:
                # Crop from center
                cropped = img.crop((offset_x, offset_y,
                                   offset_x + target_size[0],
                                   offset_y + target_size[1]))
                final_img = cropped

        # Add timestamp overlay
        draw = ImageDraw.Draw(final_img, 'RGBA')

        # Try to use a nicer font, fall back to default if not available
        try:
            # Try common font paths for different systems
            font_paths = [
                "/System/Library/Fonts/Helvetica.ttc",  # macOS
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
                "C:\\Windows\\Fonts\\arial.ttf",  # Windows
            ]
            font = None
            for font_path in font_paths:
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, FONT_SIZE)
                    break
            if font is None:
                font = ImageFont.load_default()
        except Exception:
            font = ImageFont.load_default()

        # Get text bounding box for positioning
        bbox = draw.textbbox((0, 0), timestamp_text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # Position in bottom-right corner
        text_x = target_size[0] - text_width - 20
        text_y = target_size[1] - text_height - 20

        # Draw background box
        box_coords = [
            (text_x - BOX_PADDING, text_y - BOX_PADDING),
            (text_x + text_width + BOX_PADDING, text_y + text_height + BOX_PADDING)
        ]
        draw.rectangle(box_coords, fill=BOX_COLOR)

        # Draw text
        draw.text((text_x, text_y), timestamp_text, font=font, fill=TEXT_COLOR)

        # Save the final image
        final_img.save(output_path, 'JPEG', quality=95)
        return True, None

    except Exception as e:
        return False, str(e)

# --- Worker Function for Multiprocessing ---
def process_image_worker(args):
    """Worker function to process a single image (for multiprocessing pool)."""
    idx, full_path, target_resolution, temp_dir, max_upscale = args

    filename = os.path.basename(full_path)
    timestamp_text = format_timestamp(filename)

    if timestamp_text is None:
        return (idx, False, f"Invalid filename format: {filename}", None)

    # Create output path with sequential numbering for FFmpeg
    output_filename = f"img_{idx:05d}.jpg"
    output_path = os.path.join(temp_dir, output_filename)

    # Add timestamp to image
    success, error_msg = add_timestamp_to_image(full_path, timestamp_text, target_resolution, output_path, max_upscale)

    if success:
        return (idx, True, None, output_path)
    else:
        return (idx, False, error_msg, None)

# --- Progress Display Helper ---
def print_stage_header(stage_num, total_stages, stage_name):
    """Print a formatted stage header."""
    print(f"\n{'='*60}")
    print(f"STAGE {stage_num}/{total_stages}: {stage_name}")
    print(f"{'='*60}")

# --- Main Logic ---
def create_timelapse(input_folder, output_file, pause_ms, quality, max_workers=None, max_upscale=2.0, auto_resolution=True):
    TOTAL_STAGES = 4
    current_stage = 0

    # Track start time and memory
    start_time = time.time()
    start_memory = get_memory_usage()

    # Determine worker count
    if max_workers is None:
        max_workers = MAX_WORKERS
    else:
        max_workers = min(max_workers, mp.cpu_count())

    print("\n" + "="*60)
    print("OPTIMIZED VIDEO CREATION PIPELINE - 4 STAGES")
    print("="*60)
    print(f"Input: {input_folder}")
    print(f"Output: {output_file}")
    print(f"Workers: {max_workers} parallel processes")
    print(f"Memory (start): {start_memory:.1f} MB")

    # Setup variables
    duration = pause_ms / 1000.0

    # Detect source resolution if auto_resolution is enabled
    source_resolution = None
    if auto_resolution:
        image_extensions = ('.jpg', '.jpeg', '.png')
        all_files = [
            os.path.join(input_folder, f)
            for f in os.listdir(input_folder)
            if f.lower().endswith(image_extensions)
        ]
        all_files.sort()

        if all_files:
            from video_common import detect_source_resolution, calculate_smart_resolution
            source_resolution = detect_source_resolution(all_files, sample_size=20)

            if source_resolution:
                print(f"Detected source resolution: {source_resolution[0]}x{source_resolution[1]}")

                # Calculate smart resolution
                smart_width, smart_height, adjusted_quality = calculate_smart_resolution(
                    source_resolution, quality, max_upscale
                )

                if adjusted_quality != quality:
                    print(f"⚠️  Adjusted resolution from {quality} to {adjusted_quality}")
                    print(f"   (Limiting upscale to {max_upscale}x to maintain quality and reduce file size)")
                    quality = adjusted_quality
                    target_resolution = (smart_width, smart_height)
                else:
                    target_resolution = get_target_resolution(quality)
            else:
                target_resolution = get_target_resolution(quality)
    else:
        target_resolution = get_target_resolution(quality)

    target_res_str = f"{target_resolution[0]}x{target_resolution[1]}"

    print(f"Duration per Image: {duration} seconds")
    print(f"Resolution: {target_res_str}")
    if source_resolution:
        upscale_factor = max(target_resolution[0] / source_resolution[0], target_resolution[1] / source_resolution[1])
        print(f"Upscale factor: {upscale_factor:.2f}x (max: {max_upscale}x)")

    # STAGE 1: Preparation
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "PREPARATION")

    prep_tasks = ["Cleaning temporary directory", "Scanning for images"]
    prep_pbar = tqdm(total=len(prep_tasks), desc="Setup", unit="task", leave=True)

    # Cleanup temporary files before starting
    if os.path.exists(TEMP_STAMPED_DIR):
        shutil.rmtree(TEMP_STAMPED_DIR)
    os.makedirs(TEMP_STAMPED_DIR)
    prep_pbar.set_description("Setup: Temp directory cleaned")
    prep_pbar.update(1)

    # Find and sort image files
    image_extensions = ('.jpg', '.jpeg', '.png')

    all_files = [
        os.path.join(input_folder, f)
        for f in os.listdir(input_folder)
        if f.lower().endswith(image_extensions)
    ]
    # Sort files alphabetically (chronologically, based on filename format)
    all_files.sort()
    prep_pbar.set_description(f"Setup: Found {len(all_files)} images")
    prep_pbar.update(1)
    prep_pbar.close()

    if len(all_files) == 0:
        print("❌ Error: No image files found in input folder.")
        return

    # STAGE 2: Adding Timestamps to Images
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "ADDING TIMESTAMPS TO IMAGES")
    print(f"Processing {len(all_files)} images with {max_workers} parallel workers...")

    stage2_start = time.time()
    stamped_images = []
    skipped_count = 0
    error_count = 0

    # Prepare arguments for multiprocessing
    worker_args = [
        (idx, full_path, target_resolution, TEMP_STAMPED_DIR, max_upscale)
        for idx, full_path in enumerate(all_files)
    ]

    # Process images in parallel
    with Pool(processes=max_workers) as pool:
        # Use imap_unordered for better performance with progress bar
        results = pool.imap_unordered(process_image_worker, worker_args)

        # Progress bar
        stamp_pbar = tqdm(
            total=len(all_files),
            desc="Stage 2/4: Adding timestamps",
            unit="img",
            leave=True
        )

        # Collect results
        for _, success, error_msg, output_path in results:
            if success:
                stamped_images.append(output_path)
                stamp_pbar.set_postfix({
                    "✓": len(stamped_images),
                    "✗": skipped_count,
                    "Mem": f"{get_memory_usage():.0f}MB"
                })
            else:
                if error_msg and "Invalid filename" in error_msg:
                    skipped_count += 1
                    if skipped_count <= 3:
                        tqdm.write(f"⚠️  {error_msg}")
                else:
                    error_count += 1
                    if error_count <= 3:
                        tqdm.write(f"❌ Error processing image")
                        if error_msg:
                            tqdm.write(f"   Details: {error_msg}")

            stamp_pbar.update(1)

        stamp_pbar.close()

    # Sort stamped images by filename to maintain order
    stamped_images.sort()

    stage2_time = time.time() - stage2_start
    stage2_memory = get_memory_usage()

    print(f"✓ Stage 2 Complete: {len(stamped_images)} images stamped successfully")
    print(f"  Time: {stage2_time:.1f}s | Speed: {len(stamped_images)/stage2_time:.1f} img/s | Memory: {stage2_memory:.1f} MB")

    if len(stamped_images) == 0:
        print("❌ Error: No images were successfully processed.")
        return

    # STAGE 3: Creating Video (Single FFmpeg Pass)
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "CREATING VIDEO")
    print(f"Encoding {len(stamped_images)} images into video...")

    video_pbar = tqdm(total=100, desc="Stage 3/4: Encoding video", unit="%", leave=True)

    # Use FFmpeg to create video from image sequence
    # The -framerate sets input framerate, -r sets output framerate
    ffmpeg_cmd = [
        'ffmpeg', '-y',
        '-framerate', str(1.0 / duration),  # Input: images per second
        '-pattern_type', 'glob',
        '-i', os.path.join(TEMP_STAMPED_DIR, 'img_*.jpg'),
        '-c:v', 'libx264',
        '-r', str(FPS),  # Output: video framerate
        '-pix_fmt', 'yuv420p',
        '-preset', 'medium',  # Encoding speed/quality tradeoff
        '-crf', '23',  # Quality (lower = better, 23 is default)
        output_file
    ]

    try:
        video_pbar.update(10)  # Starting

        # Run FFmpeg
        subprocess.run(
            ffmpeg_cmd,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        video_pbar.update(90)  # Completed
        video_pbar.close()
        print(f"✓ Stage 3 Complete: Video created successfully")

    except subprocess.CalledProcessError as e:
        video_pbar.close()
        print("❌ FFmpeg error during video creation.")
        print(f"Error output: {e.stderr}")
        return

    # STAGE 4: Cleanup
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "CLEANUP")

    cleanup_tasks = ["Removing temporary stamped images"]
    cleanup_pbar = tqdm(total=len(cleanup_tasks), desc="Stage 4/4: Cleanup", unit="task", leave=True)

    if os.path.exists(TEMP_STAMPED_DIR):
        shutil.rmtree(TEMP_STAMPED_DIR)
    cleanup_pbar.set_description("Stage 4/4: Temp directory removed")
    cleanup_pbar.update(1)
    cleanup_pbar.close()

    print(f"✓ Stage 4 Complete: Cleanup finished")

    # Final Summary
    end_time = time.time()
    end_memory = get_memory_usage()
    total_time = end_time - start_time

    print("\n" + "="*60)
    print("✅ ALL STAGES COMPLETED SUCCESSFULLY")
    print("="*60)
    print(f"📁 Output file: {output_file}")
    print(f"📊 Total images processed: {len(stamped_images)}/{len(all_files)}")
    print(f"⏱️  Duration per image: {duration} seconds")
    print(f"🎬 Resolution: {target_res_str}")
    print(f"🚀 Method: Parallel processing + single-pass encoding")
    print(f"⚡ Workers: {max_workers} parallel processes")
    print(f"⏰ Total time: {total_time:.1f}s ({total_time/60:.1f} minutes)")
    print(f"🏃 Processing speed: {len(all_files)/total_time:.1f} images/sec")
    print(f"💾 Memory usage: {start_memory:.1f} MB → {end_memory:.1f} MB (Δ {end_memory-start_memory:+.1f} MB)")
    print("="*60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a time-lapse video with optimized parallel processing.")
    parser.add_argument('-i', '--input_folder', required=True, help="Input folder containing time-stamped images.")
    parser.add_argument('-o', '--output_file', default="timelapse_output.mp4", help="Output video file name (Default: timelapse_output.mp4).")
    parser.add_argument('-p', '--pause_ms', type=int, default=1000, help="Duration each image is shown in milliseconds (Default: 1000).")
    parser.add_argument('-q', '--quality', default="720p", choices=["480p", "720p", "1080p"], help="Video resolution (e.g., 720p, 1080p).")
    parser.add_argument('-w', '--workers', type=int, default=None, help=f"Number of parallel workers (Default: {MAX_WORKERS} = CPU count).")

    args = parser.parse_args()

    # Validation
    if not os.path.isdir(args.input_folder):
        print(f"Error: Input folder '{args.input_folder}' not found.")
    else:
        create_timelapse(args.input_folder, args.output_file, args.pause_ms, args.quality, args.workers)
