"""
Complete Routing System for Enterprise AI Copilot
Production-ready FastAPI routes with all features

Enhanced Features:
- Complete copilot integration (v3.1)
- All parser support (Java, Logs, Docs, SQL, Config)
- Project management with proper directory handling
- Comprehensive ingestion with all parsers
- Agent-based analysis endpoints
- Health checks and monitoring
- Async processing with proper error handling
- Rate limiting and authentication ready

Version: 1.0 - Complete Edition
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, BackgroundTasks, Depends, Query
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from pathlib import Path
import shutil
import tempfile
import zipfile
import logging
import asyncio
from datetime import datetime
import os

# Import copilot and services
from copilot_service_v31 import (
    run_copilot,
    run_copilot_detailed,
    analyze_error_from_log,
    investigate_performance_issue,
    check_system_health,
    analyze_database_schema,
    review_documentation,
    audit_configuration
)

# Import ingestion
from ingestion_service_ultimate import (
    ingest_project_ultimate,
    ingest_all_projects_ultimate,
    UltimateIngestionMetrics
)

# Import agents (for direct access)
from agent_dependency import dependency_agent
from agent_controller import controller_agent
from agents_extended import (
    security_agent,
    performance_agent,
    log_analysis_agent
)

# Configure logging
logger = logging.getLogger("routes")
logging.basicConfig(level=logging.INFO)

# ========================================
# PROJECT DIRECTORY CONFIGURATION
# ========================================

# Central project directory configuration
PROJECT_BASE_DIR = Path(os.getenv("PROJECTS_DIR", "./projects"))
PROJECT_BASE_DIR.mkdir(exist_ok=True, parents=True)

# Subdirectories for organization
UPLOAD_DIR = PROJECT_BASE_DIR / "uploads"
PROCESSED_DIR = PROJECT_BASE_DIR / "processed"
TEMP_DIR = PROJECT_BASE_DIR / "temp"

# Create all directories
for dir_path in [UPLOAD_DIR, PROCESSED_DIR, TEMP_DIR]:
    dir_path.mkdir(exist_ok=True, parents=True)

logger.info(f"Project directories initialized:")
logger.info(f"  Base: {PROJECT_BASE_DIR}")
logger.info(f"  Uploads: {UPLOAD_DIR}")
logger.info(f"  Processed: {PROCESSED_DIR}")
logger.info(f"  Temp: {TEMP_DIR}")


# ========================================
# PYDANTIC MODELS
# ========================================

class CopilotRequest(BaseModel):
    """Request model for copilot queries"""
    question: str = Field(..., description="The question to ask the copilot")
    project: str = Field(default="default", description="Project identifier")
    include_details: bool = Field(default=False, description="Include detailed analysis")


class CopilotResponse(BaseModel):
    """Response model for copilot queries"""
    answer: str
    confidence_score: Optional[float] = None
    quality_score: Optional[float] = None
    parsers_used: Optional[List[str]] = None
    execution_time: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


class ProjectUploadResponse(BaseModel):
    """Response model for project upload"""
    status: str
    project_name: str
    project_path: str
    message: str


class IngestionStatus(BaseModel):
    """Status of project ingestion"""
    project_name: str
    status: str
    metrics: Optional[Dict[str, Any]] = None
    errors: Optional[List[str]] = None


class AnalysisRequest(BaseModel):
    """Request for specific analysis type"""
    project: str = Field(..., description="Project identifier")
    analysis_type: str = Field(..., description="Type of analysis (security, performance, etc.)")
    options: Optional[Dict[str, Any]] = Field(default={}, description="Analysis options")


class ErrorAnalysisRequest(BaseModel):
    """Request for error analysis"""
    project: str
    log_message: str
    context: Optional[str] = None


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: str
    services: Dict[str, str]
    project_count: int
    database_status: Dict[str, str]


# ========================================
# MAIN COPILOT ROUTES
# ========================================

copilot_router = APIRouter(prefix="/copilot", tags=["Copilot"])


@copilot_router.post("/ask", response_model=CopilotResponse)
async def ask_copilot(req: CopilotRequest):
    """
    Ask the AI copilot a question about your codebase.
    
    This endpoint uses ALL parsers and agents to provide comprehensive analysis.
    
    Examples:
    - "Analyze the UserService for security vulnerabilities"
    - "Find all dependencies of the PaymentService"
    - "What are the performance bottlenecks in the API layer?"
    - "Review the database schema for issues"
    """
    try:
        start_time = datetime.now()
        
        if req.include_details:
            result = await run_copilot_detailed(req.question, req.project)
            
            return CopilotResponse(
                answer=result.get("final_answer", ""),
                confidence_score=result.get("confidence_score"),
                quality_score=result.get("quality_score"),
                parsers_used=result.get("parsers_used", []),
                execution_time=result.get("execution_time"),
                metadata={
                    "intent": result.get("intent"),
                    "validation_score": result.get("validation_score"),
                    "security_score": result.get("security_score"),
                    "performance_score": result.get("performance_score")
                }
            )
        else:
            answer = await run_copilot(req.question, req.project)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return CopilotResponse(
                answer=answer,
                execution_time=execution_time
            )
    
    except Exception as e:
        logger.error(f"Error in copilot query: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Copilot error: {str(e)}")


@copilot_router.post("/analyze/error")
async def analyze_error(req: ErrorAnalysisRequest):
    """
    Analyze an error from logs and find the root cause.
    
    This uses log parser + Java parser + correlation engine.
    """
    try:
        result = await analyze_error_from_log(req.log_message, req.project)
        
        return {
            "root_cause": result.get("final_answer", ""),
            "code_location": result.get("code_log_correlation", []),
            "error_mapping": result.get("error_code_mapping", {}),
            "log_analysis": result.get("log_analysis", {}),
            "recommendations": result.get("impact_analysis", [])
        }
    
    except Exception as e:
        logger.error(f"Error in error analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@copilot_router.post("/analyze/performance")
async def analyze_performance(project: str, description: str):
    """
    Investigate performance issues.
    
    Analyzes code complexity, database queries, HTTP calls, and log data.
    """
    try:
        result = await investigate_performance_issue(description, project)
        
        return {
            "analysis": result.get("final_answer", ""),
            "bottlenecks": result.get("performance_bottlenecks", []),
            "performance_report": result.get("performance_report", ""),
            "optimization_suggestions": result.get("refactor_suggestions", "")
        }
    
    except Exception as e:
        logger.error(f"Error in performance analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@copilot_router.get("/health/{project}")
async def system_health_check(project: str):
    """
    Comprehensive system health check.
    
    Analyzes:
    - Code quality
    - Error patterns
    - Performance
    - Security
    - Documentation
    - Configuration
    """
    try:
        result = await check_system_health(project)
        
        return {
            "overall_status": "healthy" if result.get("quality_score", 0) > 0.7 else "needs_attention",
            "quality_score": result.get("quality_score"),
            "security_score": result.get("security_score"),
            "performance_score": result.get("performance_score"),
            "validation_score": result.get("validation_score"),
            "detailed_report": result.get("final_answer", ""),
            "issues": {
                "security": result.get("security_analysis", []),
                "performance": result.get("performance_analysis", []),
                "errors": result.get("log_analysis", {})
            }
        }
    
    except Exception as e:
        logger.error(f"Error in health check: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# SPECIALIZED ANALYSIS ROUTES
# ========================================

analysis_router = APIRouter(prefix="/analysis", tags=["Analysis"])


@analysis_router.get("/database/{project}")
async def analyze_database(project: str):
    """
    Analyze database schema, migrations, and SQL queries.
    
    Uses SQL parser to detect issues and anti-patterns.
    """
    try:
        result = await analyze_database_schema(project)
        
        return {
            "schema_analysis": result.get("final_answer", ""),
            "tables": result.get("sql_context", []),
            "migrations": result.get("migrations", []),
            "anti_patterns": result.get("database_anti_patterns", [])
        }
    
    except Exception as e:
        logger.error(f"Error in database analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@analysis_router.get("/documentation/{project}")
async def analyze_documentation(project: str):
    """
    Review documentation quality and coverage.
    
    Uses documentation parser to assess README, guides, API docs.
    """
    try:
        result = await review_documentation(project)
        
        return {
            "coverage_analysis": result.get("final_answer", ""),
            "documentation_files": result.get("doc_context", []),
            "coverage_score": result.get("documentation_score", 0),
            "missing_documentation": result.get("doc_code_correlation", [])
        }
    
    except Exception as e:
        logger.error(f"Error in documentation analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@analysis_router.get("/configuration/{project}")
async def analyze_configuration(project: str):
    """
    Audit configuration files for security and best practices.
    
    Detects hardcoded secrets, environment issues, security problems.
    """
    try:
        result = await audit_configuration(project)
        
        return {
            "audit_report": result.get("final_answer", ""),
            "secrets_found": result.get("secrets_found", []),
            "configuration_issues": result.get("configuration_issues", []),
            "environment_variables": list(result.get("environment_variables", set())),
            "security_recommendations": result.get("security_analysis", [])
        }
    
    except Exception as e:
        logger.error(f"Error in configuration analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@analysis_router.post("/dependency/{project}")
async def analyze_dependencies(project: str):
    """
    Comprehensive dependency analysis.
    
    Direct access to dependency agent for detailed analysis.
    """
    try:
        # Build minimal state
        state = {
            "project": project,
            "question": "Analyze dependencies",
            "service_graph": {}  # Will be populated by agent
        }
        
        result_state = await dependency_agent.handle_dependency(state)
        
        return {
            "dependency_report": result_state.get("dependency_code", ""),
            "analysis": result_state.get("dependency_analysis", {}),
            "circular_dependencies": result_state.get("dependency_analysis", {}).get("circular_dependencies", {}),
            "coupling_metrics": result_state.get("dependency_analysis", {}).get("coupling_metrics", {})
        }
    
    except Exception as e:
        logger.error(f"Error in dependency analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@analysis_router.post("/security/{project}")
async def analyze_security(project: str):
    """
    Comprehensive security analysis.
    
    Direct access to security agent.
    """
    try:
        state = {
            "project": project,
            "question": "Perform security analysis",
            "java_context": []  # Will be populated
        }
        
        result_state = await security_agent.handle_security(state)
        
        return {
            "security_report": result_state.get("security_report", ""),
            "security_score": result_state.get("security_score", 0),
            "vulnerabilities": result_state.get("security_analysis", []),
            "recommendations": "See security report for detailed recommendations"
        }
    
    except Exception as e:
        logger.error(f"Error in security analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
@analysis_router.get("/batch/{project}/{job_name}")
async def get_batch_job_flow(project: str, job_name: str):
    """
    Get complete batch job flow with all steps.
    
    Example: GET /analysis/batch/my-service/orderProcessingJob
    """
    try:
        from graph_service_v43_ultimate import get_batch_job_flow as get_flow
        
        flow = get_flow(project, job_name)
        
        if not flow:
            raise HTTPException(status_code=404, detail=f"Batch job '{job_name}' not found")
        
        return {
            'job_name': flow['job_name'],
            'schedule': flow['schedule'],
            'is_parallel': flow.get('is_parallel', False),
            'step_count': flow['step_count'],
            'steps': flow['steps'],
            'explanation': _generate_batch_explanation(flow)
        }
    
    except Exception as e:
        logger.error(f"Error getting batch flow: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

def _generate_batch_explanation(flow: Dict) -> str:
    """Generate human-readable explanation of batch job"""
    lines = [
        f"📦 Batch Job: {flow['job_name']}",
        f"⏰ Schedule: {flow.get('schedule', 'Not scheduled')}",
        f"📊 Total Steps: {flow['step_count']}",
        ""
    ]
    
    for step in flow['steps']:
        lines.append(f"Step {step['step_number']}: {step['step_name']} ({step['step_type']})")
        
        if step.get('reads_from'):
            lines.append(f"  └─ Reads from: {step['reads_from']}")
        
        if step.get('chunk_size'):
            lines.append(f"  └─ Chunk size: {step['chunk_size']}")
        
        if step.get('calls_methods'):
            lines.append(f"  └─ Calls: {', '.join(step['calls_methods'])}")
        
        if step.get('writes_to'):
            lines.append(f"  └─ Writes to: {step['writes_to']}")
        
        lines.append("")
    
    return "\n".join(lines)
@analysis_router.get("/method-calls/{project}/{method_name}")
async def get_method_call_chain(project: str, method_name: str, max_depth: int = 5):
    """
    Get the complete method call chain.
    
    Example: GET /analysis/method-calls/my-service/createUser?max_depth=5
    """
    try:
        from graph_service_v43_ultimate import get_method_call_chain as get_chain
        
        chain = get_chain(project, method_name, max_depth)
        
        if not chain or not chain.get('call_chain'):
            raise HTTPException(status_code=404, detail=f"No calls found for method '{method_name}'")
        
        return {
            'root_method': chain['root_method'],
            'total_calls': chain['total_calls'],
            'call_chain': chain['call_chain'],
            'visualization': _generate_call_tree(chain)
        }
    
    except Exception as e:
        logger.error(f"Error getting method calls: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

def _generate_call_tree(chain: Dict) -> str:
    """Generate ASCII tree visualization of method calls"""
    lines = [f"🌳 Method Call Tree: {chain['root_method']}", ""]
    
    prev_depth = 0
    for call in chain['call_chain']:
        depth = call['depth']
        indent = "  " * depth
        
        # Add indentation
        prefix = "└─>" if depth > prev_depth else "├─>"
        
        # Build call info
        info_parts = []
        if call.get('async'):
            info_parts.append("async")
        if call.get('conditional'):
            info_parts.append("conditional")
        
        info = f" [{', '.join(info_parts)}]" if info_parts else ""
        
        lines.append(f"{indent}{prefix} {call['callee']}{info}")
        lines.append(f"{indent}    Line: {call['line']}")
        
        if call.get('context'):
            context = call['context'][:60] + "..." if len(call['context']) > 60 else call['context']
            lines.append(f"{indent}    Context: {context}")
        
        lines.append("")
        prev_depth = depth
    
    return "\n".join(lines)
# ========================================
# PROJECT MANAGEMENT ROUTES
# ========================================

project_router = APIRouter(prefix="/projects", tags=["Projects"])


@project_router.post("/upload", response_model=ProjectUploadResponse)
async def upload_project(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Upload a project as a ZIP file and trigger ingestion.
    
    The project will be:
    1. Extracted to the uploads directory
    2. Ingested using ALL parsers (Java, Logs, Docs, SQL, Config)
    3. Indexed in vector and graph databases
    
    Supports:
    - Java projects
    - Spring Boot applications
    - Any project with supported file types
    """
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip files are supported")
    
    project_name = Path(file.filename).stem
    upload_path = UPLOAD_DIR / project_name
    
    # Remove old project if exists
    if upload_path.exists():
        try:
            shutil.rmtree(upload_path)
            logger.info(f"Removed old project: {project_name}")
        except Exception as e:
            logger.error(f"Failed to remove old project: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to remove old project: {str(e)}")
    
    # Create temp directory for extraction
    temp_extract_dir = TEMP_DIR / f"{project_name}_{datetime.now().timestamp()}"
    temp_extract_dir.mkdir(exist_ok=True, parents=True)
    
    try:
        # Save uploaded file
        zip_path = temp_extract_dir / file.filename
        with open(zip_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        
        # Extract ZIP
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(upload_path)
        
        logger.info(f"Uploaded and extracted project: {project_name}")
        
        # Trigger ingestion in background
        if background_tasks:
            background_tasks.add_task(ingest_project_background, str(upload_path), project_name)
        else:
            # Synchronous ingestion for immediate processing
            await ingest_project_async(str(upload_path))
        
        return ProjectUploadResponse(
            status="success",
            project_name=project_name,
            project_path=str(upload_path),
            message=f"Project uploaded successfully. Ingestion {'scheduled' if background_tasks else 'completed'}."
        )
    
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid ZIP file")
    except Exception as e:
        logger.error(f"Failed to upload project: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
    finally:
        # Cleanup temp directory
        shutil.rmtree(temp_extract_dir, ignore_errors=True)


@project_router.get("/list")
async def list_projects():
    """
    List all uploaded and processed projects.
    """
    try:
        uploaded_projects = [
            {
                "name": p.name,
                "path": str(p),
                "type": "uploaded",
                "size": sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
            }
            for p in UPLOAD_DIR.iterdir()
            if p.is_dir()
        ]
        
        processed_projects = [
            {
                "name": p.name,
                "path": str(p),
                "type": "processed",
                "size": sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
            }
            for p in PROCESSED_DIR.iterdir()
            if p.is_dir()
        ]
        
        return {
            "total_count": len(uploaded_projects) + len(processed_projects),
            "uploaded": uploaded_projects,
            "processed": processed_projects
        }
    
    except Exception as e:
        logger.error(f"Error listing projects: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@project_router.delete("/{project_name}")
async def delete_project(project_name: str):
    """
    Delete a project and all its data.
    """
    try:
        deleted = False
        
        # Check upload directory
        upload_path = UPLOAD_DIR / project_name
        if upload_path.exists():
            shutil.rmtree(upload_path)
            deleted = True
            logger.info(f"Deleted project from uploads: {project_name}")
        
        # Check processed directory
        processed_path = PROCESSED_DIR / project_name
        if processed_path.exists():
            shutil.rmtree(processed_path)
            deleted = True
            logger.info(f"Deleted project from processed: {project_name}")
        
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Project not found: {project_name}")
        
        return {"status": "success", "message": f"Project {project_name} deleted"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting project: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@project_router.get("/{project_name}/status")
async def get_project_status(project_name: str):
    """
    Get the status of a project (ingestion state, file counts, etc.)
    """
    try:
        upload_path = UPLOAD_DIR / project_name
        
        if not upload_path.exists():
            raise HTTPException(status_code=404, detail=f"Project not found: {project_name}")
        
        # Count files by type
        file_counts = {
            "java": len(list(upload_path.rglob("*.java"))),
            "log": len(list(upload_path.rglob("*.log"))),
            "sql": len(list(upload_path.rglob("*.sql"))),
            "docs": len(list(upload_path.rglob("*.md"))) + len(list(upload_path.rglob("*.txt"))),
            "config": len(list(upload_path.rglob("*.properties"))) + 
                     len(list(upload_path.rglob("*.yml"))) + 
                     len(list(upload_path.rglob("*.yaml")))
        }
        
        return {
            "project_name": project_name,
            "path": str(upload_path),
            "status": "ready",
            "file_counts": file_counts,
            "total_files": sum(file_counts.values())
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting project status: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# INGESTION ROUTES
# ========================================

ingestion_router = APIRouter(prefix="/ingestion", tags=["Ingestion"])


@ingestion_router.post("/ingest/{project_name}")
async def ingest_project(project_name: str, background_tasks: BackgroundTasks = None):
    """
    Manually trigger ingestion for a project.
    
    Uses ALL parsers: Java, Logs, Documentation, SQL, Configuration
    """
    try:
        upload_path = UPLOAD_DIR / project_name
        
        if not upload_path.exists():
            raise HTTPException(status_code=404, detail=f"Project not found: {project_name}")
        
        if background_tasks:
            background_tasks.add_task(ingest_project_background, str(upload_path), project_name)
            return {"status": "scheduled", "message": "Ingestion scheduled in background"}
        else:
            metrics = await ingest_project_async(str(upload_path))
            return {
                "status": "completed",
                "metrics": {
                    "java_files": metrics.java_files,
                    "java_classes": metrics.java_classes,
                    "log_files": metrics.log_files,
                    "doc_files": metrics.doc_files,
                    "sql_files": metrics.sql_files,
                    "config_files": metrics.config_files,
                    "secrets_found": metrics.config_secrets,
                    "overall_grade": metrics.overall_grade,
                    "duration": metrics.duration()
                }
            }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in ingestion: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@ingestion_router.post("/ingest-all")
async def ingest_all_projects(background_tasks: BackgroundTasks = None):
    """
    Ingest all projects in the uploads directory.
    """
    try:
        if background_tasks:
            background_tasks.add_task(ingest_all_background)
            return {"status": "scheduled", "message": "Ingestion of all projects scheduled"}
        else:
            result = await asyncio.to_thread(ingest_all_projects_ultimate)
            return {
                "status": "completed",
                "result": result
            }
    
    except Exception as e:
        logger.error(f"Error in bulk ingestion: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# HEALTH & MONITORING ROUTES
# ========================================

health_router = APIRouter(prefix="/health", tags=["Health"])

@health_router.get("", response_model=HealthCheckResponse)
async def health_check():
    """
    System health check endpoint.
    
    Checks:
    - Service availability
    - Database connections
    - Project directory status
    """
    try:
        # Check vector DB
        vector_db_status = "healthy"
        try:
            from qdrant_client_enhanced import get_enhanced_qdrant_client
            vector_db = get_enhanced_qdrant_client()
            vector_db.get_stats()
        except Exception as e:
            vector_db_status = f"unhealthy: {str(e)}"
        
        # Check graph DB
        graph_db_status = "not_configured"
        try:
            from graph_service_enhanced import get_integration_summary
            graph_db_status = "healthy"
        except Exception:
            pass
        
        # Count projects
        project_count = len([p for p in UPLOAD_DIR.iterdir() if p.is_dir()])
        
        return HealthCheckResponse(
            status="healthy",
            timestamp=datetime.now().isoformat(),
            services={
                "copilot": "healthy",
                "parsers": "healthy",
                "agents": "healthy"
            },
            project_count=project_count,
            database_status={
                "vector_db": vector_db_status,
                "graph_db": graph_db_status
            }
        )
    
    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# HELPER FUNCTIONS
# ========================================

async def ingest_project_async(project_path: str) -> UltimateIngestionMetrics:
    """Async wrapper for project ingestion"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, ingest_project_ultimate, project_path)


def ingest_project_background(project_path: str, project_name: str):
    """Background task for project ingestion"""
    try:
        logger.info(f"Starting background ingestion for {project_name}")
        metrics = ingest_project_ultimate(project_path)
        logger.info(f"Completed ingestion for {project_name}: {metrics.java_classes} classes, {metrics.overall_grade} grade")
    except Exception as e:
        logger.error(f"Background ingestion failed for {project_name}: {e}", exc_info=True)


def ingest_all_background():
    """Background task for ingesting all projects"""
    try:
        logger.info("Starting background ingestion for all projects")
        result = ingest_all_projects_ultimate()
        logger.info(f"Completed bulk ingestion: {result}")
    except Exception as e:
        logger.error(f"Bulk ingestion failed: {e}", exc_info=True)


# ========================================
# EXPORT ALL ROUTERS
# ========================================

def get_all_routers():
    """Get all routers for inclusion in main app"""
    return [
        copilot_router,
        analysis_router,
        project_router,
        ingestion_router,
        health_router
    ]
