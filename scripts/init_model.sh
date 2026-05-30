#!/usr/bin/env bash
# Pull phi3:mini into the persistent Ollama volume.
# Run once on first deployment — model persists across container restarts.
set -euo pipefail

echo "[init_model] Starting Ollama container..."
podman-compose up -d ollama

echo "[init_model] Waiting for Ollama to be ready..."
for i in $(seq 1 20); do
    if curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "[init_model] Ollama is ready."
        break
    fi
    echo "[init_model] Attempt $i/20 — waiting 3s..."
    sleep 3
done

echo "[init_model] Pulling phi3:mini model..."
podman exec dungeoncodex-ollama ollama pull phi3:mini

echo "[init_model] Model pull complete. Starting full stack..."
podman-compose up -d

echo "[init_model] Done. Server running on :8000"
