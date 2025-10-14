"""
Audio-Synced Video Creator
Creates videos synchronized with audio files based on timestamps.

The video timeline follows the audio timestamps rather than sequential image display.
Each audio file's timestamp determines when it appears in the video.
"""

import argparse
import os
import shutil
import subprocess
import json
from tqdm import tqdm
from datetime import timedelta
import time
import multiprocessing as mp

# Import shared utilities
from video_common import (
    get_target_resolution,
    parse_timestamp_from_filename,
    format_datetime_to_display,
    get_memory_usage,
    create_frame_with_timestamp,
    print_stage_header,
    discover_image_files,
    FPS,
    FONT_SIZE_LARGE
)

# --- Configuration Constants ---
TEMP_STAMPED_DIR = "./temp_stamped_images"
TEMP_AUDIO_DIR = "./temp_audio_segments"
MAX_WORKERS = mp.cpu_count()


# --- Audio Processing Functions ---
def get_audio_duration(audio_path):
    """
    Uses ffprobe to get the duration of an audio file in seconds.
    Returns: float (duration in seconds) or None on error
    """
    try:
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'json',
            audio_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        duration = float(data['format']['duration'])
        return duration
    except Exception:
        return None


def discover_audio_files(audio_folder):
    """
    Discovers audio files in the given folder and extracts their metadata.
    Returns: List of tuples (start_time: datetime, duration: float, file_path: str)
    """
    if not audio_folder or not os.path.isdir(audio_folder):
        return []

    audio_extensions = ('.mp3', '.wav', '.m4a', '.aac', '.mp4', '.ogg', '.flac', '.3gp', '.amr')
    audio_files = []

    for filename in os.listdir(audio_folder):
        if not filename.lower().endswith(audio_extensions):
            continue

        file_path = os.path.join(audio_folder, filename)
        start_time = parse_timestamp_from_filename(filename)

        if start_time is None:
            continue

        duration = get_audio_duration(file_path)
        if duration is None:
            continue

        audio_files.append((start_time, duration, file_path))

    # Sort by start time
    audio_files.sort(key=lambda x: x[0])
    return audio_files


# --- Frame Generation ---
def generate_frame_for_time(target_time, target_resolution, output_path):
    """
    Generates a frame for a specific time with timestamp overlay.
    Creates a black frame with the timestamp in the center.

    Args:
        target_time: datetime object for the timestamp to display
        target_resolution: (width, height) tuple
        output_path: Where to save the generated frame
    """
    timestamp_text = format_datetime_to_display(target_time)

    # Create a black frame with centered large timestamp (no images)
    frame = create_frame_with_timestamp(
        None,
        timestamp_text,
        target_resolution,
        position='center',
        font_size=FONT_SIZE_LARGE
    )

    # Save
    frame.save(output_path, 'JPEG', quality=95)


# --- Main Logic ---
def create_audio_synced_video(image_folder, audio_folder, output_file, quality, max_workers=None):
    """
    Creates a video synchronized with audio files based on timestamps.

    Args:
        image_folder: Folder containing timestamped images
        audio_folder: Folder containing timestamped audio files
        output_file: Output video file path
        quality: Video quality (480p, 720p, 1080p)
        max_workers: Number of parallel workers (default: CPU count)
    """
    TOTAL_STAGES = 5
    current_stage = 0

    # Track start time and memory
    start_time_epoch = time.time()
    start_memory = get_memory_usage()

    # Determine worker count
    if max_workers is None:
        max_workers = MAX_WORKERS
    else:
        max_workers = min(max_workers, mp.cpu_count())

    # Setup variables
    target_resolution = get_target_resolution(quality)
    target_res_str = f"{target_resolution[0]}x{target_resolution[1]}"

    print("\n" + "="*60)
    print("AUDIO-SYNCED VIDEO CREATION PIPELINE - 5 STAGES")
    print("="*60)
    print(f"Audio Input: {audio_folder}")
    print(f"Output: {output_file}")
    print(f"Workers: {max_workers} parallel processes")
    print(f"Memory (start): {start_memory:.1f} MB")
    print(f"Resolution: {target_res_str}")
    print(f"Mode: Audio timestamps with black frames")

    # STAGE 1: Preparation
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "PREPARATION")

    prep_pbar = tqdm(total=2, desc="Setup", unit="task", leave=True)

    # Cleanup temporary files before starting
    if os.path.exists(TEMP_STAMPED_DIR):
        shutil.rmtree(TEMP_STAMPED_DIR)
    os.makedirs(TEMP_STAMPED_DIR)
    if os.path.exists(TEMP_AUDIO_DIR):
        shutil.rmtree(TEMP_AUDIO_DIR)
    os.makedirs(TEMP_AUDIO_DIR)
    prep_pbar.set_description("Setup: Temp directories cleaned")
    prep_pbar.update(1)

    # Discover audio files
    audio_files = discover_audio_files(audio_folder)
    prep_pbar.set_description(f"Setup: Found {len(audio_files)} audio files")
    prep_pbar.update(1)
    prep_pbar.close()

    if len(audio_files) == 0:
        print("❌ Error: No valid audio files found in audio folder.")
        print("   Audio files must have YYYYMMDD_HHmmss format in filename.")
        return

    # Build timeline segments (no images needed for audio mode)
    segments = []
    for start_time, duration, audio_path in audio_files:
        segments.append({
            'start_time': start_time,
            'end_time': start_time + timedelta(seconds=duration),
            'duration': duration,
            'audio_path': audio_path,
        })

    # STAGE 2: Generate frames for each audio segment
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "GENERATING FRAMES FOR AUDIO TIMELINE")

    total_video_duration = sum(seg['duration'] for seg in segments)
    # Calculate exact frame count based on cumulative duration
    # Using ceil to ensure we have enough frames for the entire audio
    import math
    total_frames_needed = math.ceil(total_video_duration * FPS)

    print(f"Timeline: {len(segments)} audio segments")
    print(f"Total video duration: {total_video_duration:.3f} seconds")
    print(f"Total frames to generate: {total_frames_needed} (at {FPS} FPS)")

    frame_pbar = tqdm(total=total_frames_needed, desc="Generating frames", unit="frame", leave=True)

    frame_idx = 0
    cumulative_audio_time = 0.0

    for seg in segments:
        seg_start = seg['start_time']
        seg_duration = seg['duration']

        # Calculate which frames belong to this audio segment
        # Based on cumulative audio timeline
        segment_start_time = cumulative_audio_time
        segment_end_time = cumulative_audio_time + seg_duration

        # Determine frame range for this segment
        # Frames play at integer seconds: 0, 1, 2, 3...
        first_frame_idx = int(math.floor(segment_start_time))
        last_frame_idx = int(math.floor(segment_end_time))

        # Generate frames for this segment
        for frame_number in range(first_frame_idx, last_frame_idx + 1):
            # Calculate how many seconds into this audio segment this frame represents
            time_into_segment = frame_number - segment_start_time

            # Calculate the timestamp to display
            current_time = seg_start + timedelta(seconds=time_into_segment)
            frame_path = os.path.join(TEMP_STAMPED_DIR, f"frame_{frame_number:05d}.jpg")

            # Skip if we already generated this frame (can happen at boundaries)
            if os.path.exists(frame_path):
                continue

            # Generate frame (black background with timestamp)
            generate_frame_for_time(current_time, target_resolution, frame_path)

            frame_idx += 1
            frame_pbar.update(1)

        cumulative_audio_time += seg_duration

    frame_pbar.close()
    print(f"✓ Stage 2 Complete: {frame_idx} frames generated (covers {cumulative_audio_time:.3f}s of audio)")

    # STAGE 3: Concatenate audio files
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "PREPARING AUDIO TRACK")

    audio_list_file = os.path.join(TEMP_AUDIO_DIR, "audio_list.txt")
    with open(audio_list_file, 'w') as f:
        for seg in segments:
            # Use absolute paths for FFmpeg concat
            abs_path = os.path.abspath(seg['audio_path'])
            f.write(f"file '{abs_path}'\n")

    concatenated_audio = os.path.join(TEMP_AUDIO_DIR, "concatenated_audio.m4a")

    audio_pbar = tqdm(total=100, desc="Concatenating audio", unit="%", leave=True)
    audio_pbar.update(10)

    try:
        ffmpeg_audio_cmd = [
            'ffmpeg', '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', audio_list_file,
            '-af', 'volume=20dB',  # Boost volume by 20dB
            '-c:a', 'aac',
            '-b:a', '128k',
            concatenated_audio
        ]
        subprocess.run(ffmpeg_audio_cmd, check=True, capture_output=True)
        audio_pbar.update(90)
        audio_pbar.close()
        print(f"✓ Stage 3 Complete: Audio track prepared")
    except subprocess.CalledProcessError as e:
        audio_pbar.close()
        print(f"❌ Error concatenating audio:")
        if e.stderr:
            stderr_msg = e.stderr.decode() if isinstance(e.stderr, bytes) else e.stderr
            print(f"   {stderr_msg}")
        return

    # STAGE 4: Create video with audio
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "CREATING VIDEO WITH AUDIO")

    video_pbar = tqdm(total=100, desc="Encoding video", unit="%", leave=True)
    video_pbar.update(10)

    try:
        ffmpeg_cmd = [
            'ffmpeg', '-y',
            '-framerate', str(FPS),
            '-pattern_type', 'glob',
            '-i', os.path.join(TEMP_STAMPED_DIR, 'frame_*.jpg'),
            '-i', concatenated_audio,
            '-c:v', 'libx264',
            '-r', str(FPS),
            '-pix_fmt', 'yuv420p',
            '-preset', 'medium',
            '-crf', '23',
            '-c:a', 'aac',
            '-b:a', '192k',
            '-shortest',  # End video when shortest stream ends
            output_file
        ]
        subprocess.run(ffmpeg_cmd, check=True, capture_output=True)
        video_pbar.update(90)
        video_pbar.close()
        print(f"✓ Stage 4 Complete: Video with audio created")
    except subprocess.CalledProcessError as e:
        video_pbar.close()
        print(f"❌ Error creating video:")
        if e.stderr:
            stderr_msg = e.stderr.decode() if isinstance(e.stderr, bytes) else e.stderr
            print(f"   {stderr_msg}")
        return

    # STAGE 5: Cleanup
    current_stage += 1
    print_stage_header(current_stage, TOTAL_STAGES, "CLEANUP")

    cleanup_pbar = tqdm(total=2, desc="Cleanup", unit="task", leave=True)

    if os.path.exists(TEMP_STAMPED_DIR):
        shutil.rmtree(TEMP_STAMPED_DIR)
    cleanup_pbar.update(1)

    if os.path.exists(TEMP_AUDIO_DIR):
        shutil.rmtree(TEMP_AUDIO_DIR)
    cleanup_pbar.update(1)
    cleanup_pbar.close()

    print(f"✓ Stage 5 Complete: Cleanup finished")

    # Final Summary
    end_time_epoch = time.time()
    end_memory = get_memory_usage()
    total_time = end_time_epoch - start_time_epoch

    print("\n" + "="*60)
    print("✅ ALL STAGES COMPLETED SUCCESSFULLY")
    print("="*60)
    print(f"📁 Output file: {output_file}")
    print(f"🎵 Audio segments: {len(segments)}")
    print(f"📊 Total frames: {frame_idx}")
    print(f"🎬 Resolution: {target_res_str}")
    print(f"⏱️  Video duration: {total_video_duration:.1f}s ({total_video_duration/60:.1f} minutes)")
    print(f"⚡ Workers: {max_workers} parallel processes")
    print(f"⏰ Total time: {total_time:.1f}s ({total_time/60:.1f} minutes)")
    print(f"💾 Memory usage: {start_memory:.1f} MB → {end_memory:.1f} MB (Δ {end_memory-start_memory:+.1f} MB)")
    print("="*60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Create a video synchronized with audio files based on timestamps. Creates black frames with timestamps."
    )
    parser.add_argument(
        '-a', '--audio_folder',
        required=True,
        help="Input folder containing time-stamped audio files."
    )
    parser.add_argument(
        '-o', '--output_file',
        default="audio_synced_output.mp4",
        help="Output video file name (Default: audio_synced_output.mp4)."
    )
    parser.add_argument(
        '-q', '--quality',
        default="720p",
        choices=["480p", "720p", "1080p"],
        help="Video resolution (e.g., 720p, 1080p)."
    )
    parser.add_argument(
        '-w', '--workers',
        type=int,
        default=None,
        help=f"Number of parallel workers (Default: {MAX_WORKERS} = CPU count)."
    )

    args = parser.parse_args()

    # Validation
    if not os.path.isdir(args.audio_folder):
        print(f"❌ Error: Audio folder '{args.audio_folder}' not found.")
    else:
        create_audio_synced_video(
            None,  # No image folder needed
            args.audio_folder,
            args.output_file,
            args.quality,
            args.workers
        )
