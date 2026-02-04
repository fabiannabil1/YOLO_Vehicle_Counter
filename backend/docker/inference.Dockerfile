# NOTE: For GPU use, switch to an NVIDIA CUDA base image and ensure nvidia-container-toolkit is installed on the host.
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements/ ./requirements/
RUN pip install --no-cache-dir -r requirements/inference.txt

COPY app/ ./app/
ENV PYTHONPATH=/app

CMD ["python", "-m", "app.workers.inference_worker"]
