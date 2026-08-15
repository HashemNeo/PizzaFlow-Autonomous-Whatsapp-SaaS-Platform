#!/bin/sh
set -e

# Start Ollama in background
ollama serve &
OLLAMA_PID=$!

# Wait for Ollama to be ready
echo "Waiting for Ollama to start..."
until curl -s http://localhost:11434/api/tags > /dev/null 2>&1; do
    sleep 1
done

echo "Ollama is ready. Pre-loading router model..."

# Pre-load the permanent router model
ollama run qwen3:8b "Hello" > /dev/null 2>&1

echo "Router model pre-loaded. Available models:"
ollama list

# Keep container running
wait $OLLAMA_PID