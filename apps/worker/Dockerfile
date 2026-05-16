FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md /app/
COPY apps /app/apps
COPY packages /app/packages
RUN pip install --no-cache-dir -e .
CMD ["python", "-m", "apps.worker.main"]
