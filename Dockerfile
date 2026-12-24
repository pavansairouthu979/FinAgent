FROM node:22-bookworm-slim AS web
WORKDIR /ui
COPY frontend/ .
RUN npm ci --legacy-peer-deps && npm run build
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr fonts-dejavu-core libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=10001:10001 . .
COPY --from=web /ui/dist frontend/dist
RUN mkdir -p data .cache && chown 10001:10001 /app data .cache
ENV HF_HOME=/app/.cache HOME=/app OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
USER 10001
EXPOSE 5173 8002
CMD ["sh","-c","python setup_demo.py && exec python run_local.py --container"]
