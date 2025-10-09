#!/bin/bash

set -e

IMAGE_NAME="pegome/video-timelapse-creator"
TAG="latest"  # change as needed

# Optional: prompt for Docker login
echo "🔐 Logging into Docker..."
docker login -u pegome

# Ensure Buildx is available
if ! docker buildx version > /dev/null 2>&1; then
    echo "❌ Docker Buildx is not installed. Please update Docker to a recent version."
    exit 1
fi

# Create a new builder if not exists
BUILDER_NAME="multiarch-builder"
if ! docker buildx inspect "$BUILDER_NAME" > /dev/null 2>&1; then
    docker buildx create --name "$BUILDER_NAME" --use
else
    docker buildx use "$BUILDER_NAME"
fi

# Build and push multi-arch image
echo "🚧 Building and pushing $IMAGE_NAME:$TAG for linux/amd64 and linux/arm64..."
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  --tag "$IMAGE_NAME:$TAG" \
  --push \
  .

echo "✅ Done. Image pushed as $IMAGE_NAME:$TAG"