FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# Repository at the pinned base commit (click 8.5.1). Built once at image time;
# tests never need the network.
RUN git init /app && cd /app \
    && git remote add origin https://github.com/pallets/click \
    && git fetch --depth 1 origin cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && git checkout -q cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && git config user.email taskforge@example.com && git config user.name taskforge

WORKDIR /app
RUN pip install --no-cache-dir -e . pytest==8.4.1