FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Create config directory for credentials
RUN mkdir -p /config && chmod 755 /config

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy server code
COPY server.py .

# Create non-root user (uid 1000 to match typical Linux user)
RUN useradd -m -u 1000 -s /bin/bash mcp && \
    chown -R mcp:mcp /app /config

# Set environment variables for credential paths
ENV GOOGLE_CALENDAR_CREDENTIALS_PATH=/config/credentials.json
ENV GOOGLE_CALENDAR_TOKEN_PATH=/config/token.json

# Switch to non-root user
USER mcp

# Run with unbuffered output (critical for stdio transport)
ENTRYPOINT ["python", "-u", "server.py"]
