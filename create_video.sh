#!/bin/bash

# --- Default Configuration ---
INPUT_FOLDER=""                    # Will be set by arguments
OUTPUT_FILE="timelapse_output.mp4"
PAUSE_MS=1000                      # Time each image is shown (in ms)
VIDEO_QUALITY="720p"               # Target resolution
FPS=1                              # Frame rate (for concatenation)
TEXT_COLOR="white"                 # Timestamp text color
FONT_SIZE=30                       # Timestamp font size

# Background Box for Text Visibility
BOX_COLOR="black@0.5"              # Black box with 50% opacity
BOX_BORDER_WIDTH=10                # Padding around the text

# Temporary files
TEMP_DIR="./temp_segments"
CONCAT_LIST="concat_list.txt"

# --- Function to Show Usage ---
usage() {
    echo "Usage: $0 -i <input_folder> [-o <output_file>] [-p <pause_ms>] [-q <quality>]"
    echo ""
    echo "  NOTE: This script assumes filenames START with a timestamp like 'YYYYMMDD_HHmmss'."
    echo ""
    echo "  -i <folder>     Input folder containing time-stamped images (REQUIRED)."
    echo "  -o <file.mp4>   Output video file name (Default: $OUTPUT_FILE)."
    echo "  -p <ms>         Duration each image is shown in milliseconds (Default: $PAUSE_MS)."
    echo "  -q <quality>    Video resolution (e.g., 720p, 1080p) (Default: $VIDEO_QUALITY)."
    exit 1
}

# --- Parse Command Line Arguments ---
while getopts "i:o:p:q:" opt; do
    case ${opt} in
        i) INPUT_FOLDER=$OPTARG ;;
        o) OUTPUT_FILE=$OPTARG ;;
        p) PAUSE_MS=$OPTARG ;;
        q) VIDEO_QUALITY=$OPTARG ;;
        *) usage ;;
    esac
done

# Check if input folder is provided
if [ -z "$INPUT_FOLDER" ]; then
    echo "Error: Input folder (-i) is required."
    usage
fi

# --- Setup and Pre-calculations ---

# Convert PAUSE_MS to duration in seconds (FFmpeg input)
DURATION=$(awk "BEGIN {print $PAUSE_MS / 1000}")

# Define the target resolution based on quality string
case "$VIDEO_QUALITY" in
    "480p") TARGET_RES="854x480" ;;
    "720p") TARGET_RES="1280x720" ;;
    "1080p") TARGET_RES="1920x1080" ;;
    *) echo "Warning: Quality $VIDEO_QUALITY not recognized. Using 720p."; TARGET_RES="1280x720" ;;
esac

# Create temp directory and clean up old files
mkdir -p "$TEMP_DIR"
rm -f "$CONCAT_LIST"
SEGMENT_COUNT=0

# --- Function to get and format the timestamp ---
# FIX 1: Using dot (.) instead of colon (:) for time separator to avoid FFmpeg parsing errors.
get_formatted_timestamp() {
    local filename="$1"
    
    # Simple extraction assuming the timestamp is the first 15 characters (YYYYMMDD_HHmmss)
    local raw_ts="${filename:0:15}" 
    
    if [[ "$raw_ts" =~ ^[0-9]{8}_[0-9]{6}$ ]]; then
        local year=${raw_ts:0:4}
        local month=${raw_ts:4:2}
        local day=${raw_ts:6:2}
        
        local hour=${raw_ts:9:2}
        local minute=${raw_ts:11:2}
        local second=${raw_ts:13:2}
        
        # Output format for the video (DD/MM/YYYY HH.MM.SS)
        echo "$day/$month/$year $hour.$minute.$second"
    else
        echo "Time Unknown"
    fi
}

# --- Main Processing Loop (with error checking) ---
echo "--- Video Creation Settings ---"
echo "Input: $INPUT_FOLDER | Output: $OUTPUT_FILE"
echo "Duration per Image: $DURATION seconds"
echo "Resolution: $TARGET_RES"
echo "-------------------------------"

# Shell globbing sorts alphabetically/chronologically
for FULL_PATH in "$INPUT_FOLDER"/*.{png,jpg,jpeg,PNG,JPG,JPEG}; do
    
    # Skip if no files matched the glob (e.g., if the folder was empty)
    [ -e "$FULL_PATH" ] || continue 

    FILENAME=$(basename "$FULL_PATH")

    # Double check for valid image extension
    if [[ "$FILENAME" =~ \.(png|jpg|jpeg|PNG|JPG|JPEG)$ ]]; then

        TIMESTAMP_TEXT=$(get_formatted_timestamp "$FILENAME")
        SEGMENT_FILE="$TEMP_DIR/segment_${SEGMENT_COUNT}.mp4"

        echo "Processing: $FILENAME"
        
        # Create segment with error checking
        ffmpeg -y \
            -loop 1 \
            -i "$FULL_PATH" \
            -t "$DURATION" \
            -vf "scale=$TARGET_RES:force_original_aspect_ratio=decrease,pad=${TARGET_RES/x/:}:(ow-iw)/2:(oh-ih)/2,setsar=1,drawtext=text='$TIMESTAMP_TEXT':fontcolor=$TEXT_COLOR:fontsize=$FONT_SIZE:x=(w-text_w-20):y=(h-text_h-20):box=1:boxcolor=$BOX_COLOR:boxborderw=$BOX_BORDER_WIDTH" \
            -c:v libx264 \
            -pix_fmt yuv420p \
            -r "$FPS" \
            "$SEGMENT_FILE" 2>&1 | tee /tmp/ffmpeg_segment_${SEGMENT_COUNT}.log

        # Check if FFmpeg succeeded and file exists
        if [ $? -ne 0 ] || [ ! -f "$SEGMENT_FILE" ] || [ ! -s "$SEGMENT_FILE" ]; then
            echo "❌ Error: Failed to create segment for $FILENAME"
            echo "Check log: /tmp/ffmpeg_segment_${SEGMENT_COUNT}.log"
            continue
        fi

        # Verify the segment is valid
        ffmpeg -v error -i "$SEGMENT_FILE" -f null - 2>&1 | tee /tmp/ffmpeg_verify_${SEGMENT_COUNT}.log
        if [ $? -ne 0 ]; then
            echo "❌ Error: Segment $SEGMENT_FILE is corrupted"
            echo "Check log: /tmp/ffmpeg_verify_${SEGMENT_COUNT}.log"
            rm -f "$SEGMENT_FILE"
            continue
        fi

        echo "✓ Successfully created segment $SEGMENT_COUNT"
        SEGMENT_COUNT=$((SEGMENT_COUNT + 1))
    fi
done

# --- Modify the Concatenation Block ---

if [ "$SEGMENT_COUNT" -gt 0 ]; then
    echo "Concatenating $SEGMENT_COUNT segments (using concat filter) into $OUTPUT_FILE..."
    
    # 1. Create a list of all segment inputs (-i)
    # 2. Use the 'concat' filter to join them
    # 3. Specify the output codec/format for wide compatibility

    INPUT_STRING=""
    for i in $(seq 0 $((SEGMENT_COUNT - 1))); do
        INPUT_STRING+="-i $TEMP_DIR/segment_${i}.mp4 "
    done

    # Get the number of inputs (equal to SEGMENT_COUNT)
    FILTER_COMPLEX="[0:v][1:v]" 
    # Add more inputs dynamically if necessary, but for a clean test, let's keep it simple

    # General robust command structure using the filter:
    ffmpeg -y \
        $INPUT_STRING \
        -filter_complex "[0:v][1:v][2:v]concat=n=$SEGMENT_COUNT:v=1:a=0[v]" \
        -map "[v]" \
        -c:v libx264 \
        -pix_fmt yuv420p \
        -r "$FPS" \
        "$OUTPUT_FILE"

    echo "✅ Video creation complete: $OUTPUT_FILE"
# ... rest of the script
else
    echo "❌ Error: No image files were processed. Check input path and filename format."
fi

# --- Cleanup ---
echo "Cleaning up temporary files..."
rm -rf "$TEMP_DIR"
rm -f "$CONCAT_LIST"