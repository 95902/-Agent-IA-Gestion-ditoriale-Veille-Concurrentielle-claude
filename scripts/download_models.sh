#!/bin/bash

# ============================================
# Download Models Script
# Downloads required AI models for the project
# ============================================

set -e  # Exit on error

echo "📥 Downloading AI Models for Editorial AI Agent"
echo "=============================================="

# Create models directory
mkdir -p models/llm
mkdir -p models/embeddings
mkdir -p models/stable-diffusion

# ==================== LLM MODELS ====================

echo ""
echo "📦 Downloading LLM Model (Mistral 7B Instruct)..."
echo "Note: This is a large download (~4GB)"

# Check if model already exists
if [ -f "models/llm/mistral-7b-instruct-v0.2.Q4_K_M.gguf" ]; then
    echo "✅ LLM model already exists, skipping download"
else
    echo "Downloading from Hugging Face..."

    # Download Mistral 7B Instruct (GGUF format)
    # Using a quantized version for better performance
    wget -P models/llm/ \
        "https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF/resolve/main/mistral-7b-instruct-v0.2.Q4_K_M.gguf" \
        || echo "⚠️  Download failed. Please download manually from: https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF"

    echo "✅ LLM model downloaded"
fi

# ==================== EMBEDDINGS MODELS ====================

echo ""
echo "📦 Downloading Embeddings Model (all-MiniLM-L6-v2)..."

if [ -d "models/embeddings/all-MiniLM-L6-v2" ]; then
    echo "✅ Embeddings model already exists, skipping download"
else
    # Download sentence-transformers model
    python3 << EOF
from sentence_transformers import SentenceTransformer
print("Downloading embeddings model...")
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', cache_folder='./models/embeddings')
print("✅ Embeddings model downloaded")
EOF
fi

# ==================== STABLE DIFFUSION (OPTIONAL) ====================

echo ""
echo "📦 Stable Diffusion Model (Optional)..."
echo "Note: SD model is ~5GB. Skip if you don't need image generation."
read -p "Download Stable Diffusion model? (y/N): " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    if [ -d "models/stable-diffusion/stable-diffusion-v1-5" ]; then
        echo "✅ Stable Diffusion model already exists, skipping download"
    else
        echo "Downloading Stable Diffusion 1.5..."

        python3 << EOF
from diffusers import StableDiffusionPipeline
import torch

print("Downloading Stable Diffusion model...")
pipe = StableDiffusionPipeline.from_pretrained(
    "runwayml/stable-diffusion-v1-5",
    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
    cache_dir="./models/stable-diffusion"
)
print("✅ Stable Diffusion model downloaded")
EOF
    fi
else
    echo "⏭️  Skipping Stable Diffusion download"
fi

# ==================== SPACY MODELS ====================

echo ""
echo "📦 Downloading spaCy Language Models..."

# French model
if python3 -m spacy info fr_core_news_lg &> /dev/null; then
    echo "✅ French spaCy model already installed"
else
    echo "Downloading French spaCy model..."
    python3 -m spacy download fr_core_news_lg
    echo "✅ French spaCy model installed"
fi

# English model
if python3 -m spacy info en_core_web_lg &> /dev/null; then
    echo "✅ English spaCy model already installed"
else
    echo "Downloading English spaCy model..."
    python3 -m spacy download en_core_web_lg
    echo "✅ English spaCy model installed"
fi

# ==================== SUMMARY ====================

echo ""
echo "=============================================="
echo "✅ Model Download Complete!"
echo "=============================================="
echo ""
echo "Downloaded models:"
echo "  - LLM: Mistral 7B Instruct (GGUF)"
echo "  - Embeddings: all-MiniLM-L6-v2"
echo "  - spaCy: fr_core_news_lg, en_core_web_lg"
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "  - Stable Diffusion: v1.5"
fi
echo ""
echo "Total disk space used: ~5-10GB"
echo ""
echo "Next steps:"
echo "  1. Run ./scripts/setup_database.sh to initialize database"
echo "  2. Configure .env file with your settings"
echo "  3. Run docker-compose up -d to start services"
echo ""
