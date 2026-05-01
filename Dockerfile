FROM python:3.12-slim

LABEL maintainer="uv658 <oolove@126.com>"
LABEL description="Web-Auto Researcher — AI-powered web research agent"

# Install system dependencies for Playwright
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    gnupg \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY pyproject.toml ./
RUN pip install --no-cache-dir .

# Install Playwright browsers
RUN playwright install chromium --with-deps

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -s /bin/bash waruser
USER waruser

ENTRYPOINT ["war"]
CMD ["--help"]
