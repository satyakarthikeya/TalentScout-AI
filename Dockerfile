FROM python:3.10-slim

WORKDIR /app

# Copy requirements first (for better layer caching)
COPY backend/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY backend/ ./backend/

# Copy frontend
COPY frontend/ ./frontend/

# Create data directory for storing anonymized session data
RUN mkdir -p /app/data

# Expose port
EXPOSE 8000

# Set Python path to include /app so imports like 'from backend.models' work
ENV PYTHONPATH=/app

# Set data directory to use the mounted volume
ENV DATA_DIR=/app/data

# Health check using Python (since httpx is already installed)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/api/health', timeout=5)" || exit 1

# Run FastAPI application from the project root using module syntax
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
