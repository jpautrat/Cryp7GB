# Use CUDA base image for GPU support
FROM nvidia/cuda:12.3.1-runtime-ubuntu22.04

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p logs data models/pretrained

# Set environment variables
ENV PYTHONPATH=/app
ENV CUDA_VISIBLE_DEVICES=0
ENV SERVICE_NAME=model_service
ENV SERVICE_PORT=8503
ENV REGISTRY_HOST=service_registry
ENV REGISTRY_PORT=8500
ENV MESSAGE_BUS_SERVERS=kafka:9092

# Set critical environment variables for institutional-grade operation
ENV SIMULATION_MODE=false
ENV TEST_MODE=false
ENV LIVE_TRADING_ONLY=true
ENV USE_REAL_DATA=true
ENV USE_REAL_MODELS=true
ENV VALIDATE_MODELS=true

# Expose port
EXPOSE 8503

# Start model service
CMD ["python3", "-m", "src.services.model.model_service"]
