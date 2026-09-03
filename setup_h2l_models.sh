#!/bin/bash

# Ensure Ollama is running
if ! curl -s http://localhost:11434/api/tags >/dev/null; then
    echo "Ollama is not running. Please start Ollama first."
    exit 1
fi

echo "Checking and setting up h2l/ namespace models in Ollama..."

setup_model() {
    local source_model=$1
    local target_model=$2

    echo "----------------------------------------"
    echo "Processing $target_model ..."

    # Check if target model already exists
    if curl -s http://localhost:11434/api/tags | grep -q "\"name\":\"$target_model\""; then
        echo "✅ Model $target_model already exists. Skipping."
    else
        echo "⚠️ Model $target_model not found. Checking source model $source_model..."
        
        # Check if source model exists
        if ! curl -s http://localhost:11434/api/tags | grep -q "\"name\":\"$source_model\""; then
            echo "⬇️ Pulling source model $source_model (this might take a while)..."
            ollama pull $source_model
        else
            echo "✅ Source model $source_model exists locally."
        fi
        
        echo "🔄 Copying $source_model to $target_model..."
        ollama cp $source_model $target_model
        echo "✅ Successfully created $target_model"
    fi
}

setup_model "qwen2.5:7b" "h2l/qwen2.5:7b"
setup_model "scb10x/llama3.1-typhoon2-8b-instruct:latest" "h2l/typhoon2-8b-instruct:latest"
setup_model "scb10x/typhoon2.1-gemma3-4b:latest" "h2l/typhoon2.1-gemma3-4b:latest"

echo "----------------------------------------"
echo "All h2l/ models are ready to use!"
