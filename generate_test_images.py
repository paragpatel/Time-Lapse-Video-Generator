#!/usr/bin/env python3
"""
Generate 500 sample 720p images for testing video creation.
"""
import os
from PIL import Image, ImageDraw, ImageFont
import random
from datetime import datetime, timedelta

def generate_test_images(output_dir: str, count: int = 500, width: int = 1280, height: int = 720):
    """
    Generate test images with varying colors and frame numbers.
    Images are named using YYYYMMDD_HHmmss format for video script compatibility.

    Args:
        output_dir: Directory to save images
        count: Number of images to generate
        width: Image width (default 1280 for 720p)
        height: Image height (default 720 for 720p)
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    print(f"Generating {count} images at {width}x{height} resolution...")
    print(f"Using timestamp naming pattern: YYYYMMDD_HHmmss")

    # Start from a base timestamp and increment by 1 second for each image
    base_time = datetime(2024, 1, 1, 0, 0, 0)  # Start from Jan 1, 2024

    for i in range(count):
        # Calculate timestamp for this image (1 second intervals)
        current_time = base_time + timedelta(seconds=i)
        # Create image with random gradient background
        img = Image.new('RGB', (width, height))
        draw = ImageDraw.Draw(img)

        # Generate random colors for gradient
        r1, g1, b1 = random.randint(50, 200), random.randint(50, 200), random.randint(50, 200)
        r2, g2, b2 = random.randint(50, 200), random.randint(50, 200), random.randint(50, 200)

        # Draw gradient
        for y in range(height):
            ratio = y / height
            r = int(r1 + (r2 - r1) * ratio)
            g = int(g1 + (g2 - g1) * ratio)
            b = int(b1 + (b2 - b1) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        # Add frame number text
        try:
            # Try to use a larger font
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 100)
        except:
            # Fallback to default font
            font = ImageFont.load_default()

        text = f"Frame {i+1:04d}"

        # Get text bounding box for centering
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        x = (width - text_width) // 2
        y = (height - text_height) // 2

        # Draw text with outline for visibility
        outline_color = (255, 255, 255) if (r1 + g1 + b1) < 384 else (0, 0, 0)
        text_color = (0, 0, 0) if outline_color == (255, 255, 255) else (255, 255, 255)

        # Draw outline
        for offset_x in [-2, 0, 2]:
            for offset_y in [-2, 0, 2]:
                draw.text((x + offset_x, y + offset_y), text, font=font, fill=outline_color)

        # Draw main text
        draw.text((x, y), text, font=font, fill=text_color)

        # Save image with timestamp naming pattern: YYYYMMDD_HHmmss
        timestamp_str = current_time.strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp_str}.png"
        filepath = os.path.join(output_dir, filename)
        img.save(filepath, 'PNG', optimize=True)

        if (i + 1) % 50 == 0:
            print(f"Generated {i + 1}/{count} images...")

    print(f"\n✓ Successfully generated {count} images in '{output_dir}'")
    print(f"  Resolution: {width}x{height}")
    print(f"  Format: PNG")
    print(f"  Naming: YYYYMMDD_HHmmss.png")
    print(f"  Time range: {base_time.strftime('%Y-%m-%d %H:%M:%S')} to {current_time.strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    output_directory = "test_images_720p"
    generate_test_images(output_directory, count=500)
