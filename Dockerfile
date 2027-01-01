FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    YOGA_API_HOST=0.0.0.0 YOGA_DB_PATH=/data/yugapro.db YOGA_UPLOAD_DIR=/data/uploads
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libportaudio2 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 yoga && install -d -o yoga -g yoga /data
COPY requirements-web.txt requirements-video.txt ./
RUN pip install --no-cache-dir -r requirements-video.txt
COPY config/ config/
COPY src/ src/
COPY js_frontend/ js_frontend/
COPY python_api.py .
USER yoga
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:5000/api/health', timeout=3)"
CMD ["python", "python_api.py"]
