FROM python:3.12-slim

WORKDIR /app

# Install deps first so Docker caches this layer when only code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY optibot/ optibot/

# Runs once and exits (0 on success). Pass the key at runtime: --env-file .env
CMD ["python", "main.py"]
