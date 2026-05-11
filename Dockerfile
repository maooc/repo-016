FROM postgres:15-bookworm

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev \
    redis-server \
    git \
    gcc \
    libpq-dev \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chmod +x /app/start.sh && \
    git init && \
    git config user.email "docker@example.com" && \
    git config user.name "Docker Baseline" && \
    git add . && \
    git commit -m "Initial project state"

EXPOSE 8000

ENTRYPOINT ["/app/start.sh"]
