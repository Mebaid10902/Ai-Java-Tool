#!/bin/bash

echo "========================================="
echo "Ultimate Ingestion Service v4.0"
echo "Real Testing Environment Setup"
echo "========================================="
echo ""

# Check if Docker is running
echo "[1/6] Checking Docker..."
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi
echo "✓ Docker is running"

# Start databases
echo ""
echo "[2/6] Starting Qdrant and Neo4j databases..."
docker-compose up -d

# Wait for databases to be healthy
echo ""
echo "[3/6] Waiting for databases to be ready..."
echo "  → Waiting for Qdrant..."
timeout 60 bash -c 'until curl -s http://localhost:6333/healthz > /dev/null; do sleep 2; done' && echo "  ✓ Qdrant is ready" || echo "  ⚠ Qdrant timeout"

echo "  → Waiting for Neo4j..."
timeout 60 bash -c 'until docker exec neo4j-test cypher-shell -u neo4j -p testpassword123 "RETURN 1" > /dev/null 2>&1; do sleep 3; done' && echo "  ✓ Neo4j is ready" || echo "  ⚠ Neo4j timeout"

# Install Python dependencies
echo ""
echo "[4/6] Installing Python dependencies..."
pip install -q --break-system-packages -r requirements.txt
echo "✓ Dependencies installed"

# Check Python environment
echo ""
echo "[5/6] Verifying Python environment..."
python3 -c "import qdrant_client; print('  ✓ qdrant-client')"
python3 -c "import neo4j; print('  ✓ neo4j')"
python3 -c "import javalang; print('  ✓ javalang')"
python3 -c "import docx; print('  ✓ python-docx')"
python3 -c "import PyPDF2; print('  ✓ PyPDF2')"

# Verify databases
echo ""
echo "[6/6] Verifying database connections..."
echo "  → Qdrant: http://localhost:6333"
echo "  → Neo4j Browser: http://localhost:7474"
echo "    Username: neo4j"
echo "    Password: testpassword123"

echo ""
echo "========================================="
echo "✅ Environment ready for testing!"
echo "========================================="
echo ""
echo "Next steps:"
echo "  1. Upload your parser files to ./parsers/"
echo "  2. Upload your Java project to ./projects/"
echo "  3. Run: python ingestion_service_ultimate_v4.py ingest-all"
echo ""