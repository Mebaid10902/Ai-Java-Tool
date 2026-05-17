# Spring AI - Enterprise AI Copilot for Java Projects

An intelligent, enterprise-grade AI-powered copilot system for analyzing, understanding, and optimizing Java/Spring projects. Leveraging advanced AI/ML techniques including Graph Neural Networks (GNN), Reinforcement Learning (RL), and multi-modal document parsing.

![Version](https://img.shields.io/badge/version-4.0-blue)
![Python](https://img.shields.io/badge/python-3.9+-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## 🎯 Features

### Core Capabilities
- **Intelligent Code Analysis**: Deep Java code parsing with dependency tracking and method call resolution
- **Multi-Source Understanding**: Unified parsing of Java source code, logs, documentation, SQL schemas, and configuration files
- **Vector Search**: Fast semantic search across all project artifacts using Qdrant vector database
- **Graph-Based Knowledge**: Relationship mapping using Neo4j for enterprise architecture understanding
- **AI-Powered Insights**: LLM integration for intelligent explanations and recommendations
- **Correlation-Aware Analysis**: Cross-reference links between code, logs, documentation, and schemas

### AI/ML Components
- **Graph Neural Networks (GNN)**: Advanced embeddings with attention mechanisms
- **Reinforcement Learning**: RL-based planning with experience replay for optimization
- **Architecture Validation**: Automated validation of code structure against best practices
- **Reflection Engine**: Continuous learning and improvement of analysis results
- **Hallucination Detection**: Output validation and guardrails for reliable AI responses

### Parsers
- **Java Parser**: Full AST analysis of Java source code (classes, methods, fields, dependencies)
- **Log Parser**: Structured log analysis with error pattern detection
- **Documentation Parser**: Multi-format support (DOCX, PDF, Markdown)
- **SQL Parser**: Database schema analysis and entity-relationship mapping
- **Configuration Parser**: YAML/JSON/properties file analysis

## 🏗️ Architecture

```
Spring AI
├── Backend (Python FastAPI)
│   ├── API Routes (RESTful endpoints)
│   ├── Services (Copilot, Ingestion, Graph, GNN)
│   ├── Parsers (Java, Logs, Docs, SQL, Config)
│   ├── Agents (Analysis, Planning, Validation)
│   ├── RL (Reinforcement Learning planning)
│   └── LLM (Integration with language models)
├── Frontend (React + Vite)
│   ├── Copilot Interface
│   ├── Project Management
│   ├── Health Monitoring
│   └── Analysis Dashboard
└── Databases
    ├── Qdrant (Vector Database - Semantic Search)
    └── Neo4j (Graph Database - Relationships)
```

## 📋 Prerequisites

- **Python**: 3.9 or higher
- **Node.js**: 18+ (for frontend)
- **Docker & Docker Compose**: For database containers
- **Git**: Version control

## 🚀 Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/your-org/Spring_AI.git
cd Spring_AI
```

### 2. Automated Setup (Linux/macOS)
```bash
chmod +x setup.sh
./setup.sh
```

### 3. Manual Setup (Windows or Step-by-Step)

#### Install Python Dependencies
```bash
pip install -r requirements.txt
```

#### Start Databases
```bash
docker-compose up -d
```

Verify databases are running:
```bash
# Qdrant Vector DB
curl http://localhost:6333/healthz

# Neo4j Graph DB (username: neo4j, password: testpassword)
http://localhost:7474
```

#### Frontend Setup
```bash
cd frontend/springTool
npm install
npm run dev
```

#### Start Backend API
```bash
# Ensure you're in the root directory
python -m uvicorn api.routes:app --reload --port 8000
```

## 📁 Project Structure

```
Spring_AI/
├── agents/                 # AI agents for analysis and planning
│   ├── agent_complete.py   # Complete agent implementation
│   ├── agent_controller.py # Agent orchestration
│   ├── agent_dependency.py # Dependency analysis agent
│   └── agents_extended.py  # Extended capabilities
├── api/                    # FastAPI routes and endpoints
│   └── routes.py          # All REST API endpoints
├── clients/               # Database and service clients
│   ├── graph_service.py   # Neo4j graph operations
│   ├── qdrant_client.py   # Vector database client
│   └── app/models/        # Data models
├── frontend/              # React frontend
│   └── springTool/        # Vite React app
│       ├── src/
│       │   ├── App.jsx
│       │   ├── pages/     # Page components
│       │   ├── api.js     # API client
│       │   └── styles/    # CSS styles
│       └── package.json
├── llm/                   # Large Language Model integration
│   ├── llm_client_v2.py
│   └── fine_tuning.py
├── models/                # Model configurations
│   ├── setup_tinyllama.bat
│   └── test_tinyllama.py
├── parsers/               # Multi-format parsers
│   ├── java_parser.py     # Java source code parsing
│   ├── log_parser.py      # Log file analysis
│   ├── doc_parser.py      # Documentation parsing
│   ├── sql_parser.py      # SQL schema analysis
│   └── config_parser.py   # Configuration file parsing
├── prompt/                # Prompt engineering components
│   ├── prompt_builder.py
│   ├── prompt_templates.py
│   ├── prompt_router.py
│   ├── guardrails.py      # Safety guardrails
│   ├── hallucination_detector.py
│   └── output_validator.py
├── rl/                    # Reinforcement Learning
│   ├── rl_planner.py      # RL-based planning
│   ├── architecture_validator.py
│   └── reflection.py      # Learning and reflection
├── services/              # Core services
│   ├── copilot_service.py # Main copilot service (v4.0)
│   ├── gnn_service.py     # Graph Neural Network service
│   └── langgrpah_service.py # LangGraph integration
├── security/              # Security modules
├── ingestion_service.py   # Project ingestion and processing
├── docker-compose.yml     # Database containers
├── requirements.txt       # Python dependencies
└── setup.sh              # Automated setup script
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the root directory:

```env
# Database
QDRANT_URL=http://localhost:6333
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=testpassword

# LLM
OLLAMA_BASE_URL=http://localhost:11434
MODEL_NAME=llama2

# API
API_HOST=0.0.0.0
API_PORT=8000
```

### Database Configuration

#### Qdrant (Vector Database)
- **URL**: http://localhost:6333
- **gRPC**: localhost:6334
- **Purpose**: Semantic search across project artifacts

#### Neo4j (Graph Database)
- **HTTP**: http://localhost:7474
- **Bolt**: bolt://localhost:7687
- **Default Credentials**: neo4j / testpassword
- **Purpose**: Knowledge graph for code relationships

## 🛠️ Development

### Running Tests
```bash
# Run all tests
pytest

# Run specific test
pytest test_copilot.py -v

# Test minimal setup
python test_minimal.py

# Test Qdrant integration
python Test_qdrant.py
```

### Running Individual Services

#### Ingestion Service
```bash
python ingestion_service.py
```

#### Graph Service Testing
```bash
python test_graph_service.py
```

### Frontend Development
```bash
cd frontend/springTool
npm run dev     # Development server with hot reload
npm run build   # Production build
npm run lint    # ESLint checking
```

## 📡 API Endpoints

The FastAPI server provides comprehensive endpoints for:

### Project Management
- `POST /api/projects/upload` - Upload and analyze a project
- `GET /api/projects` - List all ingested projects
- `GET /api/projects/{id}` - Get project details

### Copilot Analysis
- `POST /api/copilot/analyze` - Analyze code/logs/documentation
- `POST /api/copilot/investigate-performance` - Performance issue investigation
- `POST /api/copilot/check-health` - System health check
- `POST /api/copilot/audit-config` - Configuration audit

### Knowledge Graph
- `GET /api/graph/relationships` - Query code relationships
- `GET /api/graph/entities` - Get identified entities
- `POST /api/graph/search` - Graph-based search

### Vector Search
- `POST /api/search/semantic` - Semantic search across artifacts
- `GET /api/search/code` - Code-specific search

### Health & Monitoring
- `GET /api/health` - API health status
- `GET /api/health/databases` - Database connectivity status

## 🎓 Usage Examples

### Analyze a Java Project
```python
from ingestion_service import ingest_project_ultimate

# Ingest project
result = ingest_project_ultimate(
    project_path="/path/to/java/project",
    project_name="my-project"
)
print(result)
```

### Query via Copilot
```python
from services.copilot_service import run_copilot

# Get copilot analysis
analysis = run_copilot(
    query="What are the main entry points in my application?",
    project_id="my-project"
)
print(analysis)
```

### Search Code Semantically
```python
from clients.qdrant_client import search_vector

# Find similar code
results = search_vector(
    query="database connection setup",
    top_k=5
)
```

## 📊 Performance Monitoring

- **Health Checks**: Built-in endpoints for database and service health
- **Metrics**: Track ingestion speed, query latency, and accuracy
- **Logging**: Comprehensive logging with colorlog integration

## 🔒 Security Features

- **Output Validation**: Guardrails prevent unsafe AI responses
- **Hallucination Detection**: Validates AI-generated content
- **Configuration Auditing**: Security checks on configuration files
- **Secret Detection**: Identifies potential exposed credentials

## 🤝 Contributing

1. Create a feature branch: `git checkout -b feature/amazing-feature`
2. Commit changes: `git commit -m 'Add amazing feature'`
3. Push to branch: `git push origin feature/amazing-feature`
4. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 📚 Documentation

- [API Documentation](http://localhost:8000/docs) - Available when API is running
- [Setup Guide](./setup.sh) - Automated environment setup
- [Configuration](./config_parser.py) - Configuration file examples

## 🐛 Troubleshooting

### Databases Won't Start
```bash
# Check Docker
docker ps

# View logs
docker logs qdrant-test
docker logs neo4j-test

# Restart
docker-compose restart
```

### Python Dependencies Issue
```bash
# Clear cache and reinstall
pip cache purge
pip install -r requirements.txt --no-cache-dir
```

### Frontend Port Already In Use
```bash
# Change port in vite.config.js or run on different port
cd frontend/springTool
npm run dev -- --port 3001
```

## 📧 Support

For questions or issues, please:
1. Check existing GitHub issues
2. Review the troubleshooting section
3. Create a new issue with detailed information

## 🙏 Acknowledgments

Built with powerful technologies:
- **FastAPI** - Modern Python web framework
- **React** - UI library
- **LangGraph** - Agent framework
- **Qdrant** - Vector database
- **Neo4j** - Graph database
- **Ollama** - Local LLM inference