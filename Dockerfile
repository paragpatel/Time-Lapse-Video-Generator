FROM python:3.10-slim-bullseye

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ffmpeg \
        imagemagick \
        fontconfig \
        fonts-liberation \
        fonts-dejavu-core && \
    # Remove restrictive policies
    sed -i '/<policy domain="path"/d' /etc/ImageMagick-6/policy.xml && \
    sed -i '/<policy domain="coder"/d' /etc/ImageMagick-6/policy.xml && \
    fc-cache -f -v && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Make sure create_video.sh is executable
COPY create_video.sh .
RUN chmod +x create_video.sh

# Copy other files if needed
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY timelapse_moviepy.py .

CMD ["python", "timelapse_moviepy.py"]