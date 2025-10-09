import argparse
import os
import re
import shutil
import subprocess
from tqdm import tqdm

# --- Configuration Constants (Matches the Shell Script) ---
TEMP_DIR = "./temp_segments"
CONCAT_LIST = "concat_list.txt"
FPS = 1
TEXT_COLOR = "white"
FONT_SIZE = 30
BOX_COLOR = "black@0.5"
BOX_BORDER_WIDTH = 10

# --- Function to Get Target Resolution ---
def get_target_resolution(quality_str):
    """Maps a quality string (e.g., '720p') to a resolution string."""
    resolutions = {
        "480p": "854x480",
        "720p": "1280x720",
        "1080p": "1920x1080",
    }
    return resolutions.get(quality_str, "1280x720")

# --- Function to Format Timestamp ---
def format_timestamp(filename):
    """
    Extracts YYYYMMDD_HHmmss from the start of the filename.
    Returns: DD/MM/YYYY HH.MM.SS (using dot to avoid FFmpeg colon conflict)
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
        
        # Use dot for time separation (HH.MM.SS) to fix FFmpeg parsing error
        return f"{day}/{month}/{year} {hour}.{minute}.{second}"
    else:
        return "Time Unknown"

# --- Progress Display Helper ---
def print_stage_header(stage_num, total_stages, stage_name):
    """Print a formatted stage header."""
    print(f"\n{'='*60}")
    print(f"STAGE {stage_num}/{total_stages}: {stage_name}")
    print(f"{'='*60}")

# --- Main Logic ---
def create_timelapse(input_folder, output_file, pause_ms, quality):
    TOTAL_STAGES = 4
    current_stage = 0

    print("\n" + "="*60)
    print("VIDEO CREATION PIPELINE - 4 STAGES")
    print("="*60)
    print(f"Input: {input_folder}")
    print(f"Output: {output_file}")
    
    # Setup variables
    duration = pause_ms / 1000.0
    target_res_str = get_target_resolution(quality)
    target_res_pad = target_res_str.replace('x', ':') # e.g., '1280:720'

    print(f"Duration per Image: {duration} seconds")
    print(f"Resolution: {target_res_str}")

    # STAGE 1: Preparation
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "PREPARATION")

    prep_tasks = ["Cleaning temporary directory", "Removing old concat list", "Scanning for images"]
    prep_pbar = tqdm(total=len(prep_tasks), desc="Setup", unit="task", leave=True)

    # Cleanup temporary files before starting
    if os.path.exists(TEMP_DIR):
        shutil.rmtree(TEMP_DIR)
    os.makedirs(TEMP_DIR)
    prep_pbar.set_description("Setup: Temp directory cleaned")
    prep_pbar.update(1)

    if os.path.exists(CONCAT_LIST):
        os.remove(CONCAT_LIST)
    prep_pbar.set_description("Setup: Concat list cleaned")
    prep_pbar.update(1)

    # Find and sort image files
    image_extensions = ('.jpg', '.jpeg', '.png')

    # os.listdir is fast, but we need sorted full paths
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

    segment_count = 0
    processed_files = []

    # STAGE 2: Creating Video Segments
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "CREATING VIDEO SEGMENTS")
    print(f"Processing {len(all_files)} images into video segments...")

    segments_pbar = tqdm(
        all_files,
        desc="Stage 2/4: Creating segments",
        unit="img",
        leave=True,
        position=0
    )

    for full_path in segments_pbar:
        filename = os.path.basename(full_path)
        timestamp_text = format_timestamp(filename)
        segment_file = os.path.join(TEMP_DIR, f"segment_{segment_count}.mp4")

        segments_pbar.set_description(f"Stage 2/4: Processing {filename[:30]}...")

        if timestamp_text == "Time Unknown":
            tqdm.write(f"⚠️  Skipping file with invalid name format: {filename}")
            continue

        # Construct the complex FFmpeg filter string
        # FIXES 2 & 3: setsar=1 added for concat stability; target_res_pad used for pad fix
        video_filter = (
            f"setsar=1,scale={target_res_str}:force_original_aspect_ratio=decrease,"
            f"pad={target_res_pad}:(ow-iw)/2:(oh-ih)/2,"
            f"drawtext=text='{timestamp_text}':fontcolor={TEXT_COLOR}:fontsize={FONT_SIZE}:"
            f"x=(w-text_w-20):y=(h-text_h-20):box=1:boxcolor={BOX_COLOR}:boxborderw={BOX_BORDER_WIDTH}"
        )

        ffmpeg_cmd = [
            'ffmpeg', '-y', 
            '-loop', '1', 
            '-i', full_path, 
            '-t', str(duration), 
            '-vf', video_filter,
            '-c:v', 'libx264',
            '-pix_fmt', 'yuv420p',
            '-r', str(FPS),
            segment_file
        ]

        # Use subprocess to call FFmpeg (errors hidden unless verbose flag is added)
        try:
            # We redirect output to null to match the quiet behavior of the bash script
            subprocess.run(ffmpeg_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # Add to concatenation list
            with open(CONCAT_LIST, 'a') as f:
                f.write(f"file '{segment_file}'\n")

            processed_files.append(segment_file)
            segment_count += 1
            segments_pbar.set_postfix({"✓ Created": segment_count})
        except subprocess.CalledProcessError:
            tqdm.write(f"❌ FFmpeg error creating segment for {filename}. Command failed.")
            tqdm.write("Check your FFmpeg installation and file permissions.")
            continue

    segments_pbar.close()
    print(f"✓ Stage 2 Complete: {segment_count} segments created successfully")


    # STAGE 3: Concatenation
    if segment_count > 0:
        current_stage += 1
        print_stage_header(current_stage, TOTAL_STAGES, "CONCATENATING SEGMENTS")
        print(f"Merging {segment_count} segments into final video...")

        concat_pbar = tqdm(total=100, desc="Stage 3/4: Concatenating", unit="%", leave=True)

        # Use the robust concat demuxer with -c copy (requires perfect segment match, now guaranteed by setsar=1)
        concat_cmd = [
            'ffmpeg', '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', CONCAT_LIST,
            '-c', 'copy',
            output_file
        ]

        try:
            concat_pbar.update(30)  # Starting concatenation
            subprocess.run(concat_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            concat_pbar.update(70)  # Completed
            concat_pbar.close()
            print(f"✓ Stage 3 Complete: Video merged successfully")
        except subprocess.CalledProcessError:
            concat_pbar.close()
            print("❌ FFmpeg error during final concatenation. Check temporary files and disk space.")
            return
    else:
        print("❌ Error: No image files were processed. Check input path and filename format.")
        return

    # STAGE 4: Cleanup
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "CLEANUP")

    cleanup_tasks = ["Removing temporary segments", "Removing concat list"]
    cleanup_pbar = tqdm(total=len(cleanup_tasks), desc="Stage 4/4: Cleanup", unit="task", leave=True)

    if os.path.exists(TEMP_DIR):
        shutil.rmtree(TEMP_DIR)
    cleanup_pbar.set_description("Stage 4/4: Temp directory removed")
    cleanup_pbar.update(1)

    if os.path.exists(CONCAT_LIST):
        os.remove(CONCAT_LIST)
    cleanup_pbar.set_description("Stage 4/4: Concat list removed")
    cleanup_pbar.update(1)
    cleanup_pbar.close()

    print(f"✓ Stage 4 Complete: Cleanup finished")

    # Final Summary
    print("\n" + "="*60)
    print("✅ ALL STAGES COMPLETED SUCCESSFULLY")
    print("="*60)
    print(f"📁 Output file: {output_file}")
    print(f"📊 Total images processed: {segment_count}/{len(all_files)}")
    print(f"⏱️  Duration per image: {duration} seconds")
    print(f"🎬 Resolution: {target_res_str}")
    print("="*60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a time-lapse video with custom settings and a timestamp overlay.")
    parser.add_argument('-i', '--input_folder', required=True, help="Input folder containing time-stamped images.")
    parser.add_argument('-o', '--output_file', default="timelapse_output.mp4", help="Output video file name (Default: timelapse_output.mp4).")
    parser.add_argument('-p', '--pause_ms', type=int, default=1000, help="Duration each image is shown in milliseconds (Default: 1000).")
    parser.add_argument('-q', '--quality', default="720p", choices=["480p", "720p", "1080p"], help="Video resolution (e.g., 720p, 1080p).")
    
    args = parser.parse_args()
    
    # Validation
    if not os.path.isdir(args.input_folder):
        print(f"Error: Input folder '{args.input_folder}' not found.")
    else:
        create_timelapse(args.input_folder, args.output_file, args.pause_ms, args.quality)