#!/usr/bin/env python3
"""
Unified Video Creator
Intelligently creates videos from either images or audio files based on input content.

Auto-detects:
- Image mode: Creates timelapse video from timestamped images
- Audio mode: Creates audio-synced video with timestamps from audio files
"""

import argparse
import os
import sys

# Import both creation modules
from create_video_optimized import create_timelapse
from create_video_audio_sync import create_audio_synced_video


def detect_input_type(input_folder):
    """
    Detects whether the input folder contains primarily images or audio files.

    Returns:
        'images': If folder contains image files
        'audio': If folder contains audio files
        None: If folder is empty or contains neither
    """
    if not os.path.isdir(input_folder):
        return None

    # Define supported extensions
    image_extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff')
    audio_extensions = ('.mp3', '.wav', '.m4a', '.aac', '.mp4', '.ogg', '.flac', '.3gp', '.amr')

    # Count files by type
    image_count = 0
    audio_count = 0

    try:
        for filename in os.listdir(input_folder):
            lower_name = filename.lower()
            if lower_name.endswith(image_extensions):
                image_count += 1
            elif lower_name.endswith(audio_extensions):
                audio_count += 1
    except Exception:
        return None

    # Determine primary content type
    if image_count > 0 and audio_count == 0:
        return 'images'
    elif audio_count > 0 and image_count == 0:
        return 'audio'
    elif audio_count > image_count:
        return 'audio'
    elif image_count > audio_count:
        return 'images'
    else:
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Intelligent video creator - automatically detects and processes images or audio files.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Auto-detect and process (images or audio)
  %(prog)s -i ./input -o output.mp4 -q 720p

  # Force image processing mode
  %(prog)s -i ./images -o timelapse.mp4 --mode images -p 1000

  # Force audio processing mode
  %(prog)s -i ./audio -o audio_video.mp4 --mode audio
        """
    )

    parser.add_argument(
        '-i', '--input',
        required=True,
        help="Input folder containing timestamped images or audio files."
    )
    parser.add_argument(
        '-o', '--output',
        default="output.mp4",
        help="Output video file name (Default: output.mp4)."
    )
    parser.add_argument(
        '-q', '--quality',
        default="720p",
        choices=["480p", "720p", "1080p"],
        help="Video resolution (Default: 720p)."
    )
    parser.add_argument(
        '-w', '--workers',
        type=int,
        default=None,
        help="Number of parallel workers (Default: CPU count)."
    )
    parser.add_argument(
        '--mode',
        choices=['auto', 'images', 'audio'],
        default='auto',
        help="Force processing mode (Default: auto-detect)."
    )

    # Image-specific options
    parser.add_argument(
        '-p', '--pause',
        type=int,
        default=1000,
        help="[Images only] Duration each image is shown in milliseconds (Default: 1000)."
    )

    args = parser.parse_args()

    # Validate input folder
    if not os.path.isdir(args.input):
        print(f"❌ Error: Input folder '{args.input}' not found.")
        sys.exit(1)

    # Detect or use forced mode
    if args.mode == 'auto':
        detected_mode = detect_input_type(args.input)
        if detected_mode is None:
            print(f"❌ Error: Could not detect content type in '{args.input}'.")
            print("   Folder must contain either image files or audio files.")
            print("   Use --mode to force a specific mode.")
            sys.exit(1)
        mode = detected_mode
        print(f"🔍 Auto-detected: {mode.upper()} mode")
    else:
        mode = args.mode
        print(f"🎯 Forced mode: {mode.upper()}")

    print()

    # Route to appropriate processor
    if mode == 'images':
        create_timelapse(
            input_folder=args.input,
            output_file=args.output,
            pause_ms=args.pause,
            quality=args.quality,
            max_workers=args.workers,
            max_upscale=2.0,  # Limit upscaling to 2x
            auto_resolution=True  # Enable auto-resolution detection
        )
    elif mode == 'audio':
        create_audio_synced_video(
            image_folder=None,  # Not used in audio mode
            audio_folder=args.input,
            output_file=args.output,
            quality=args.quality,
            max_workers=args.workers
        )
    else:
        print(f"❌ Error: Unknown mode '{mode}'")
        sys.exit(1)


if __name__ == "__main__":
    main()
