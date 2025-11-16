#!/bin/bash

# ============================================
# Start Services Script
# Starts all services for Editorial AI Agent
# ============================================

set -e  # Exit on error

echo "🚀 Starting Editorial AI Agent Services"
echo "=============================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "✅ Created .env file. Please review and update with your settings."
fi

# Check if models are downloaded
if [ ! -f "models/llm/mistral-7b-instruct-v0.2.Q4_K_M.gguf" ]; then
    echo "⚠️  LLM model not found. Please run ./scripts/download_models.sh first."
    read -p "Download models now? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        ./scripts/download_models.sh
    else
        echo "❌ Cannot start without models. Exiting."
        exit 1
    fi
fi

# Check if database is initialized
if [ ! -f "data/database/editorial.db" ]; then
    echo "⚠️  Database not initialized. Running setup..."
    ./scripts/setup_database.sh
fi

# Start services with Docker Compose
echo ""
echo "🐳 Starting Docker containers..."
docker-compose up -d

# Wait for services to be ready
echo ""
echo "⏳ Waiting for services to be ready..."
sleep 5

# Check service health
echo ""
echo "🔍 Checking service health..."

# Check API
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ API is running (http://localhost:8000)"
else
    echo "⚠️  API may not be ready yet. Check logs: docker-compose logs api"
fi

# Check n8n
if curl -s http://localhost:5678 > /dev/null; then
    echo "✅ n8n is running (http://localhost:5678)"
else
    echo "⚠️  n8n may not be ready yet. Check logs: docker-compose logs n8n"
fi

# Check Redis
if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis is running"
else
    echo "⚠️  Redis may not be ready yet. Check logs: docker-compose logs redis"
fi

# Display summary
echo ""
echo "=============================================="
echo "✅ Services Started Successfully!"
echo "=============================================="
echo ""
echo "🌐 Access Points:"
echo "  - API:          http://localhost:8000"
echo "  - API Docs:     http://localhost:8000/api/docs"
echo "  - Frontend:     http://localhost:5173"
echo "  - n8n:          http://localhost:5678 (admin/changeme)"
echo ""
echo "📊 Useful Commands:"
echo "  - View logs:    docker-compose logs -f [service]"
echo "  - Stop:         docker-compose down"
echo "  - Restart:      docker-compose restart [service]"
echo "  - Rebuild:      docker-compose up -d --build"
echo ""
echo "📚 Documentation:"
echo "  - README.md"
echo "  - docs/SETUP.md"
echo "  - docs/LEGAL_COMPLIANCE.md"
echo ""
