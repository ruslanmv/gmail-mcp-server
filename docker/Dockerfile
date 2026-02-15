FROM python:3.12-slim AS base

LABEL maintainer="HomePilot Team"
LABEL description="Gmail MCP Server — production image"

# Security: run as non-root
RUN groupadd -r mcp && useradd -r -g mcp -d /app -s /sbin/nologin mcp

WORKDIR /app

# Install dependencies first for layer caching
COPY pyproject.toml README.md LICENSE ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# Copy source
COPY src/ src/

# Install the package
RUN pip install --no-cache-dir -e .

# Create data directory for tokens
RUN mkdir -p /app/data && chown -R mcp:mcp /app

USER mcp

EXPOSE 9107

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; r = httpx.get('http://localhost:9107/health'); r.raise_for_status()" || exit 1

ENTRYPOINT ["gmail-mcp"]
