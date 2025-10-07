import argparse
import os
import re
import shutil
from moviepy.editor import ImageClip, TextClip, CompositeVideoClip, ColorClip, concatenate_videoclips

# --- Configuration Constants ---
FPS = 1
TEXT_COLOR = "white"
FONT_SIZE = 30
TEMP_DIR = "./temp_segments_moviepy"

# --- Function to Get Target Resolution ---
def get_target_resolution(quality_str):
    """Maps a quality string (e.g., '720p') to a (W, H) tuple."""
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
    Returns: DD/MM/YYYY HH.MM.SS (using dot for time separation)
    """
    match = re.match(r'^(\d{8})_(\d{6})', filename)
    
    if match:
        raw_ts = match.group(0)
        
        day = raw_ts[6:8]
        month = raw_ts[4:6]
        year = raw_ts[0:4]
        
        hour = raw_ts[9:11]
        minute = raw_ts[11:13]
        second = raw_ts[13:15]
        
        # Use dot for time separation (HH.MM.SS) to avoid FFmpeg parsing conflict
        return f"{day}/{month}/{year} {hour}.{minute}.{second}"
    else:
        return None

# --- Function to Process a Single Image into a Standardized Clip ---
def process_image(full_path, filename, duration, target_w, target_h):
    """Scales, pads, and adds the timestamp overlay to a single image clip."""
    
    timestamp_text = format_timestamp(filename)
    if not timestamp_text:
        print(f"Skipping file with invalid name format: {filename}")
        return None

    # 1. Create Base Image Clip
    img_clip = ImageClip(full_path, duration=duration)
    
    # 2. Scaling and Padding (Equivalent to FFmpeg scale/pad filters)
    
    # Create a black background clip at the target resolution
    background_clip = ColorClip(size=(target_w, target_h), color=(0, 0, 0), duration=duration)
    
    # --- FIX: Correct proportional scaling for "CONTAIN" (fit within bounds) ---
    # Calculate the scaling factor needed to fit the image entirely within the target resolution.
    # We use the smaller scale factor (target/original) to ensure neither dimension is exceeded.
    scale_w = target_w / img_clip.w
    scale_h = target_h / img_clip.h
    scale_factor = min(scale_w, scale_h)
    
    # Calculate new dimensions based on the scale factor
    new_w = int(img_clip.w * scale_factor)
    new_h = int(img_clip.h * scale_factor)
    
    # Resize the image using explicit width and height (compatible with MoviePy 1.0.3)
    img_clip = img_clip.resize(width=new_w, height=new_h)
    
    # Composite the resized image clip onto the black background, centering it
    # This is equivalent to the pad filter
    final_image_clip = CompositeVideoClip([
        background_clip, 
        img_clip.set_position("center")
    ])

    # 3. Create Timestamp Text Clip (Equivalent to FFmpeg drawtext filter)
    # Note: MoviePy handles text rendering, including box properties, separately.
    text_clip = TextClip(
        txt=timestamp_text,
        fontsize=FONT_SIZE,
        color=TEXT_COLOR,
        bg_color="black", # MoviePy's way to create the background box
        kerning=2,
        font='DejaVu-Sans-Bold',
    ).set_duration(duration)
    
    # Calculate position (20 pixels from bottom/right, matching the FFmpeg expression)
    # The boxborderw/opacity is handled by the bg_color and is less granular than FFmpeg
    text_w, text_h = text_clip.size
    x_pos = target_w - text_w - 20
    y_pos = target_h - text_h - 20

    # 4. Final Composition
    final_clip = CompositeVideoClip([
        final_image_clip, 
        text_clip.set_position((x_pos, y_pos))
    ])
    
    # Ensure the final clip size is exactly the target resolution
    final_clip.size = (target_w, target_h)
    
    return final_clip

# --- Main Logic ---
def create_timelapse_moviepy(input_folder, output_file, pause_ms, quality):
    
    print("--- MoviePy Video Creation Settings ---")
    
    # Setup variables
    duration = pause_ms / 1000.0
    target_w, target_h = get_target_resolution(quality)
    
    print(f"Input: {input_folder} | Output: {output_file}")
    print(f"Duration per Image: {duration} seconds")
    print(f"Resolution: {target_w}x{target_h}")
    print("---------------------------------------")

    # Find and sort image files
    image_extensions = ('.jpg', '.jpeg', '.png')
    all_files = [
        os.path.join(input_folder, f) 
        for f in os.listdir(input_folder) 
        if f.lower().endswith(image_extensions)
    ]
    all_files.sort()

    if not all_files:
        print("❌ Error: No image files found.")
        return

    clips = []
    
    # --- 1. Process Clips ---
    print(f"Processing {len(all_files)} images...")
    for full_path in all_files:
        filename = os.path.basename(full_path)
        clip = process_image(full_path, filename, duration, target_w, target_h)
        if clip:
            clips.append(clip)

    if not clips:
        print("❌ Error: Zero valid clips created. Check input image filenames.")
        return

    # --- 2. Concatenation and Final Export ---
    print("Concatenating clips and exporting final video (this may take a moment)...")

    # Concatenate clips (MoviePy ensures consistency here, solving the SAR issues)
    final_video = concatenate_videoclips(clips)

    # Write file: optimized for speed/quality balance
    # Using 'libx264' and 'medium' preset for good results.
    try:
        final_video.write_videofile(
            output_file, 
            codec='libx264', 
            fps=FPS, 
            preset='medium', # Trade-off between speed and compression
            audio_codec='aac',
            verbose=False,
            logger=None,
            temp_audiofile=os.path.join(TEMP_DIR, "temp-audio.m4a"),
            remove_temp=True
        )
        print(f"✅ Video creation complete: {output_file}")
    except Exception as e:
        print(f"❌ MoviePy error during video export: {e}")

    # --- 3. Cleanup ---
    if os.path.exists(TEMP_DIR):
        shutil.rmtree(TEMP_DIR, ignore_errors=True)

if __name__ == "__main__":
    
    # NOTE: You must install moviepy before running this script: pip install moviepy
    
    parser = argparse.ArgumentParser(description="MoviePy time-lapse video generator with scaling and timestamp overlay.")
    parser.add_argument('-i', '--input_folder', required=True, help="Input folder containing time-stamped images.")
    parser.add_argument('-o', '--output_file', default="timelapse_moviepy_output.mp4", help="Output video file name.")
    parser.add_argument('-p', '--pause_ms', type=int, default=1000, help="Duration each image is shown in milliseconds (Default: 1000).")
    parser.add_argument('-q', '--quality', default="720p", choices=["480p", "720p", "1080p"], help="Video resolution (e.g., 720p, 1080p).")
    
    args = parser.parse_args()
    
    if not os.path.isdir(args.input_folder):
        print(f"Error: Input folder '{args.input_folder}' not found.")
    else:
        create_timelapse_moviepy(args.input_folder, args.output_file, args.pause_ms, args.quality)
