FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pipeline ./pipeline

# Run as an unprivileged user
RUN useradd --create-home --uid 10001 pipeline
USER pipeline

ENTRYPOINT ["python", "-m", "pipeline.main"]
