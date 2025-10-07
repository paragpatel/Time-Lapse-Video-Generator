#!/bin/bash

# This script builds the Docker image and runs either the Bash or Python video generator
# inside the container, mapping the input and output directories automatically.

# Configuration
DOCKER_IMAGE="timelapse-maker"

# --- Argument Parsing and Engine Selection ---

INPUT_DIR_HOST=""
OUTPUT_FILE_NAME=""
EXECUTION_ENGINE="" # bash or python
ARGS_CONTAINER=()
ALL_ARGS=("$@")

# 1. Parse engine and required file arguments
for ((i=0; i<${#ALL_ARGS[@]}; i++)); do
    ARG="${ALL_ARGS[i]}"
    
    if [[ "$ARG" == "-i" || "$ARG" == "--input_folder" ]]; then
        INPUT_DIR_HOST="${ALL_ARGS[i+1]}"
        ARGS_CONTAINER+=("$ARG" "${ALL_ARGS[i+1]}")
        i=$((i+1))
    elif [[ "$ARG" == "-o" || "$ARG" == "--output_file" ]]; then
        OUTPUT_FILE_NAME="${ALL_ARGS[i+1]}"
        # Rewrite output path to point to the mounted /app/output directory
        ARGS_CONTAINER+=("$ARG" "output/$OUTPUT_FILE_NAME")
        i=$((i+1))
    elif [[ "$ARG" == "-e" || "$ARG" == "--engine" ]]; then
        EXECUTION_ENGINE="${ALL_ARGS[i+1]}"
        i=$((i+1))
    else
        # Pass all other arguments (-p, -q, etc.) directly
        ARGS_CONTAINER+=("$ARG")
    fi
done

# --- Validation and Setup ---

if [ -z "$INPUT_DIR_HOST" ] || [ -z "$OUTPUT_FILE_NAME" ] || [ -z "$EXECUTION_ENGINE" ]; then
    echo "Usage: $0 -e <bash|python> -i <input_folder> -o <output_filename> [optional args: -p 500 -q 1080p]"
    echo "Example (Fastest): $0 -e bash -i test_images -o final_fast.mp4 -q 720p"
    echo "Example (Reliable): $0 -e python -i test_images -o final_reliable.mp4 -q 720p"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo "Error: Docker command not found. Please ensure Docker is installed and running."
    exit 1
fi

LOCAL_INPUT_PATH="$(pwd)/$INPUT_DIR_HOST"

if [ ! -d "$LOCAL_INPUT_PATH" ]; then
    echo "Error: Input folder '$LOCAL_INPUT_PATH' not found on the host machine."
    exit 1
fi

# --- 3. Build Image and Determine Execution Command ---

echo "--- Building Docker Image: $DOCKER_IMAGE ---"
docker build -t $DOCKER_IMAGE .

if [ $? -ne 0 ]; then
    echo "Error: Docker build failed."
    exit 1
fi

# Determine the command and script based on the engine choice
if [ "$EXECUTION_ENGINE" == "bash" ]; then
    EXEC_CMD=("bash" "create_video.sh")
    echo "--- Running FFmpeg (Bash) Engine ---"
elif [ "$EXECUTION_ENGINE" == "python" ]; then
    EXEC_CMD=("python" "timelapse_moviepy.py")
    echo "--- Running MoviePy (Python) Engine ---"
else
    echo "Error: Invalid engine choice. Must be 'bash' or 'python'."
    exit 1
fi

# --- 4. Run the Container ---

# The container execution command is constructed dynamically
docker run --rm \
    -v "$LOCAL_INPUT_PATH:/app/$INPUT_DIR_HOST" \
    -v "$(pwd):/app/output" \
    $DOCKER_IMAGE \
    "${EXEC_CMD[@]}" "${ARGS_CONTAINER[@]}"

echo "--- Execution Finished ---"
echo "Output video saved to: $(pwd)/$OUTPUT_FILE_NAME"
