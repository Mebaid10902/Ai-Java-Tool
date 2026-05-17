#!/bin/bash

# Qdrant Docker Quick Start Script
# Run this to start Qdrant and run the test

echo "════════════════════════════════════════════════════════════════"
echo "  QDRANT DOCKER QUICK START"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check Docker
echo "[1/5] Checking Docker..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found! Please install Docker Desktop first."
    exit 1
fi

if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running! Please start Docker Desktop."
    exit 1
fi
echo "✅ Docker is running"

# Start Qdrant
echo ""
echo "[2/5] Starting Qdrant container..."
docker-compose up -d qdrant

# Wait for Qdrant
echo ""
echo "[3/5] Waiting for Qdrant to be ready..."
timeout 60 bash -c 'until curl -s http://localhost:6333/healthz > /dev/null 2>&1; do sleep 2; echo -n "."; done' && echo " ✅ Ready!" || echo " ⚠️ Timeout"

# Check Python
echo ""
echo "[4/5] Checking Python dependencies..."
if python3 -c "import qdrant_client" 2>/dev/null; then
    echo "✅ qdrant-client installed"
else
    echo "⚠️ Installing qdrant-client..."
    pip install --quiet qdrant-client sentence-transformers python-dotenv
fi

# Run test
echo ""
echo "[5/5] Running Qdrant test..."
echo ""
python3 test_qdrant.py

# Done
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  ✅ DONE!"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📍 Qdrant Dashboard: http://localhost:6333/dashboard"
echo ""
echo "To stop Qdrant:"
echo "  docker-compose down"
echo ""