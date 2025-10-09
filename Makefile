.PHONY: help install test clean docker-build docker-run docker-clean

help:
	@echo "Available commands:"
	@echo "  make install       - Install Python dependencies"
	@echo "  make test          - Run test with sample images"
	@echo "  make clean         - Clean temporary files"
	@echo "  make docker-build  - Build Docker image"
	@echo "  make docker-run    - Run Docker container"
	@echo "  make docker-clean  - Remove Docker containers and images"

install:
	pip install -r requirements.txt

test:
	python create_video_optimized.py -i test_images -o output_videos/test.mp4 -p 500 -q 480p

clean:
	rm -rf temp_stamped_images/
	rm -rf temp/
	rm -f concat_list.txt
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete

docker-build:
	docker-compose build

docker-run:
	docker-compose up

docker-clean:
	docker-compose down
	docker rmi timelapse-video-creator 2>/dev/null || true

all: install test
