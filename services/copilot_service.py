"""
Production-Ready AI Copilot Service v4.0
COMPLETE Integration with ALL Parsers, Databases, Agents, and CORRELATION

NEW in v4.0:
- *** CORRELATION-AWARE QUERIES *** - Uses cross-reference links
- Enhanced vector search with correlation data
- Graph queries leverage all relationships
- Documentation coverage analysis
- Error pattern tracking with source code links
- Entity-table mapping validation
- Secret usage auditing
- Complete impact analysis with ALL correlations

Enhanced Features:
- ALL parser integration (Java, Logs, Docs, Config, SQL)
- Advanced GNN embeddings with attention
- RL-based planning with experience replay
- Comprehensive architecture validation
- Reflection and continuous learning
- Vector search across ALL content types with correlations
- Graph relationship queries with correlation support
- Log analysis and code correlation
- Integration pattern detection
- Real-time performance monitoring
- Documentation and SQL schema analysis with code links
- Secret usage tracking and security auditing

Version: 4.0 - COMPLETE Edition with FULL CORRELATION SUPPORT
"""

import logging
from typing import TypedDict, List, Dict, Any, Optional, Set
from datetime import datetime
from langgraph.graph import StateGraph, END

# Core clients
from app.clients.ollama_client import generate_response

# Services
from clients import graph_service
from services.gnn_service import gnn_service
from rl.rl_planner import rl_planner_service
from rl.architecture_validator import architecture_validator
from rl.reflection import reflection_service

# ALL Parsers
from java_parser import UnifiedJavaParser
from log_parser import LogAnalyzer
from doc_parser import DocumentationParser
from sql_parser import SQLParser
from config_parser import ConfigurationParser

# Enhanced clients v4.0 with correlation support
from qdrant_service import get_ultimate_qdrant_client
qdrant_client = get_ultimate_qdrant_client()
QDRANT_V4 = True

from graph_service_ultimate_v4 import (
    get_all_http_calls,
    get_kafka_integrations,
    get_integration_summary,
    analyze_change_impact_with_all_correlations,
    get_undocumented_classes,
    get_undocumented_endpoints,
    get_documentation_coverage,
    get_classes_with_errors,
    get_error_patterns,
    get_unmapped_entities,
    get_tables_without_entities,
    get_all_secrets,
    get_classes_using_secret
)
GRAPH_V4 = True
# Prompt system
from prompt_builder import PromptBuilder
from guardrails import inject_guardrails
from hallucination_detector import detect_hallucinations
from output_validator import validate_response

# Import ALL agents
from agent_dependency import dependency_agent
from agent_controller import controller_agent
from agents_extended import (
    architecture_agent,
    impact_agent,
    refactor_agent,
    test_agent,
    doc_agent,
    static_analysis_agent,
    swagger_agent,
    metrics_agent,
    memory_agent,
    log_analysis_agent,
    security_agent,
    performance_agent,
)
from copilot_monitoring_integration import MonitoringIntegration

logger = logging.getLogger("CopilotV4.0")
logging.basicConfig(level=logging.INFO)

# Get enhanced database instances
vector_db = get_enhanced_qdrant_client()

logger.info(f"[Init] Copilot v4.0 initialized")
logger.info(f"[Init] Qdrant v4: {QDRANT_V4}, Graph v4: {GRAPH_V4}")
if QDRANT_V4 and GRAPH_V4:
    logger.info(f"[Init] ✓ Full correlation support available")
else:
    logger.info(f"[Init] ⚠ Limited correlation support")


# =========================================================
# ENHANCED STATE DEFINITION - ALL PARSERS + CORRELATION
# =========================================================

class CopilotState(TypedDict, total=False):
    # Input
    question: str
    intent: str
    project: str
    
    # Graph data
    graph_result: Dict
    integration_summary: Dict
    service_graph: Dict
    
    # Vector search results - Java
    vector_context: str
    java_context: List[Dict]
    
    # Vector search results - Documentation
    doc_context: List[Dict]
    documentation_summary: Dict
    readme_content: str
    api_docs: List[Dict]
    
    # Vector search results - SQL
    sql_context: List[Dict]
    schema_info: Dict
    migrations: List[Dict]
    database_type: str
    
    # Vector search results - Configuration
    config_context: List[Dict]
    application_config: Dict
    environment_vars: Set[str]
    secrets_found: List[Dict]
    
    # Log analysis
    log_context: List[Dict]
    log_analysis: Dict
    error_patterns: List[Dict]
    performance_issues: List[Dict]
    log_severity_score: float
    
    # Integration patterns
    http_calls: List[Dict]
    batch_operations: List[Dict]
    message_queues: List[Dict]
    integration_health: Dict
    
    # GNN embeddings
    gnn_embedding: Dict[str, List[float]]
    gnn_summary: Dict[str, Any]
    similar_nodes: List[tuple]
    
    # Planning
    rl_plan: List[str]
    plan_quality: float
    plan_explanation: Dict
    
    # Validation
    architecture_validation: Dict[str, Any]
    validation_score: int
    security_score: int
    performance_score: int
    
    # Agent outputs - Core
    dependency_code: str
    dependency_analysis: Dict
    controller_flow: str
    controller_analysis: Dict
    architecture_overview: str
    impact_analysis: List[Dict]
    impact_report: str
    
    # Agent outputs - Quality
    refactor_suggestions: str
    generated_tests: str
    generated_doc: str
    static_analysis: str
    
    # Agent outputs - API & Metrics
    swagger: str
    metrics: Dict
    memory: str
    
    # Agent outputs - Analysis
    log_analysis_report: str
    security_analysis: List[Dict]
    security_report: str
    performance_analysis: List[Dict]
    performance_report: str
    
    # *** NEW v4.0: CORRELATION DATA ***
    # Documentation correlation
    undocumented_classes: List[Dict]
    undocumented_endpoints: List[Dict]
    documentation_coverage: Dict
    doc_code_links: List[Dict]
    
    # Log/Error correlation
    classes_with_errors: List[Dict]
    error_pattern_summary: List[Dict]
    error_source_mapping: Dict
    
    # SQL/Entity correlation
    unmapped_entities: List[Dict]
    orphaned_tables: List[Dict]
    entity_table_mapping: List[Dict]
    
    # Secret/Usage correlation
    all_secrets: List[Dict]
    hardcoded_secrets: List[Dict]
    secret_usage_map: Dict
    unused_secrets: List[str]
    
    # Enhanced correlation analysis
    code_log_correlation: List[Dict]
    error_code_mapping: Dict
    performance_bottlenecks: List[Dict]
    doc_code_correlation: List[Dict]
    schema_code_correlation: List[Dict]
    secret_code_correlation: List[Dict]
    
    # Final output
    final_answer: str
    reflection: Dict
    quality_score: float
    confidence_score: float
    
    # Metadata
    execution_time: float
    timestamp: str
    parsers_used: List[str]
    correlation_level: str  # NEW: none, partial, full
# =========================================================
# ENHANCED PIPELINE STEPS
# =========================================================

async def detect_intent(state: CopilotState) -> CopilotState:
    """
    Enhanced intent detection with v4.0 correlation-aware intents.
    """
    q = state["question"].lower()
    
    # Comprehensive intent mapping including correlation queries
    intent_keywords = {
        # Code analysis
        "dependency_analysis": ["dependency", "depend", "import", "require", "uses"],
        "controller_flow": ["controller", "endpoint", "api", "route", "rest"],
        "architecture_overview": ["architecture", "structure", "design", "pattern", "layers"],
        "impact_analysis": ["impact", "affect", "change", "break", "modify"],
        "refactor": ["refactor", "improve", "optimize", "clean", "simplify"],
        
        # Testing & Documentation
        "test_generation": ["test", "testing", "unit test", "junit"],
        "doc_generation": ["document", "documentation", "readme", "javadoc"],
        "swagger": ["swagger", "openapi", "api spec", "api doc"],
        
        # Quality & Metrics
        "metrics": ["metrics", "measure", "stats", "performance metrics"],
        "static_analysis": ["static analysis", "code quality", "lint", "sonar"],
        "security": ["security", "secure", "vulnerability", "exploit", "auth"],
        
        # Database & SQL
        "database": ["database", "schema", "table", "sql", "query", "entity"],
        "database_schema": ["schema", "ddl", "create table", "migration"],
        "sql_query": ["select", "insert", "update", "delete", "sql"],
        
        # Configuration
        "configuration": ["config", "configuration", "properties", "yaml", "application"],
        "environment": ["environment", "env var", "environment variable", "settings"],
        "secrets": ["secret", "password", "api key", "credential", "token"],
        
        # Documentation Analysis
        "documentation_review": ["readme", "docs", "documentation", "guide", "tutorial"],
        "api_documentation": ["api doc", "api reference", "endpoint doc"],
        
        # Log analysis
        "log_analysis": ["log", "logs", "error log", "exception", "stack trace"],
        "error_investigation": ["error", "exception", "crash", "fail", "bug"],
        "performance_investigation": ["slow", "performance", "latency", "timeout", "response time"],
        "debugging": ["debug", "troubleshoot", "investigate", "root cause"],
        
        # Integration patterns
        "http_integration": ["http", "rest call", "api call", "webclient", "resttemplate"],
        "batch_integration": ["batch", "scheduled", "cron", "async"],
        "message_queue": ["kafka", "rabbitmq", "jms", "message", "event", "queue"],
        
        # *** NEW v4.0: CORRELATION-AWARE INTENTS ***
        "documentation_coverage": ["documentation gap", "undocumented", "doc coverage", "missing doc"],
        "error_source_tracking": ["error source", "exception source", "which class throws", "error location"],
        "entity_validation": ["entity mapping", "unmapped entity", "table mapping", "jpa validation"],
        "secret_audit": ["secret audit", "hardcoded secret", "secret usage", "credential scan"],
        "coverage_analysis": ["coverage", "gap analysis", "what's missing", "completeness"],
        "correlation": ["correlate", "link", "relationship", "connect", "trace"],
        "health_check": ["health", "status", "monitoring", "alert", "system health"],
    }
    
    # Multi-keyword matching with weighting
    intent_scores = {}
    for intent, keywords in intent_keywords.items():
        score = sum(3 if kw in q else 0 for kw in keywords)
        for kw in keywords:
            if kw in q and len(kw.split()) > 1:
                score += 2
        intent_scores[intent] = score
    
    # Find best matching intent
    if intent_scores:
        best_intent = max(intent_scores.items(), key=lambda x: x[1])
        if best_intent[1] > 0:
            state["intent"] = best_intent[0]
        else:
            state["intent"] = "general"
    else:
        state["intent"] = "general"
    
    logger.info(f"Detected intent: {state['intent']} (confidence: {best_intent[1] if intent_scores else 0})")
    
    return state


async def query_graph(state: CopilotState) -> CopilotState:
    """
    Enhanced graph queries with v4.0 correlation support.
    """
    project = state.get("project", "default")
    intent = state.get("intent", "")
    
    # Build service dependency graph
    state["graph_result"] = await graph_service.build_service_graph()
    state["service_graph"] = state["graph_result"].get("dependencies", {})
    
    # Get integration summary
    try:
        integration_summary = await get_integration_summary(project=project)
        state["integration_summary"] = integration_summary
        
        # Get specific integration data based on intent
        if "http" in intent:
            state["http_calls"] = await get_all_http_calls(project=project)
        
        if "kafka" in intent or "message" in intent:
            state["message_queues"] = await get_kafka_integrations(project=project)
        
    except Exception as e:
        logger.warning(f"Could not fetch integration data: {e}")
        state["integration_summary"] = {}
    
    # *** NEW v4.0: CORRELATION-AWARE GRAPH QUERIES ***
    if GRAPH_V4:
        try:
            # Documentation coverage queries
            if "documentation" in intent or "coverage" in intent or "undocumented" in intent:
                state["undocumented_classes"] = await get_undocumented_classes(project)
                state["undocumented_endpoints"] = await get_undocumented_endpoints(project)
                state["documentation_coverage"] = await get_documentation_coverage(project)
                logger.info(f"Retrieved doc coverage: {state['documentation_coverage']}")
            
            # Error pattern queries
            if "error" in intent or "exception" in intent or "log" in intent:
                state["classes_with_errors"] = await get_classes_with_errors(project, min_errors=3)
                state["error_pattern_summary"] = await get_error_patterns(project, min_count=5)
                logger.info(f"Retrieved {len(state.get('classes_with_errors', []))} error-prone classes")
            
            # Entity-table mapping queries
            if "database" in intent or "entity" in intent or "schema" in intent:
                state["unmapped_entities"] = await get_unmapped_entities(project)
                state["orphaned_tables"] = await get_tables_without_entities(project)
                logger.info(f"Retrieved {len(state.get('unmapped_entities', []))} unmapped entities")
            
            # Secret audit queries
            if "secret" in intent or "security" in intent or "credential" in intent:
                all_secrets = await get_all_secrets(project, hardcoded_only=False)
                state["all_secrets"] = all_secrets
                state["hardcoded_secrets"] = [s for s in all_secrets if s.get('is_hardcoded')]
                logger.info(f"Retrieved {len(all_secrets)} secrets ({len(state['hardcoded_secrets'])} hardcoded)")
        
        except Exception as e:
            logger.warning(f"Graph v4 correlation queries failed: {e}")
    else:
        logger.info("Graph v4 not available - skipping correlation queries")
    
    logger.info(f"Retrieved graph with {len(state['graph_result'])} nodes")
    
    return state


async def retrieve_vector_context(state: CopilotState) -> CopilotState:
    """
    Enhanced vector retrieval with v4.0 correlation support.
    """
    question = state["question"]
    intent = state.get("intent", "general")
    project = state.get("project", "default")
    parsers_used = []
    
    # Build comprehensive context
    context_parts = []
    
    # 1. Java code context with correlation data
    try:
        java_results = vector_db.search_classes(question, top_k=5)
        state["java_context"] = [
            {
                'name': r.payload.get('name'),
                'type': r.payload.get('element_type'),
                'package': r.payload.get('package'),
                'complexity': r.payload.get('cyclomatic_complexity'),
                'has_integrations': r.payload.get('has_integrations', False),
                'preview': r.payload.get('text_preview', '')[:200],
                # NEW v4.0: Correlation data
                'documented_by': r.payload.get('documented_by', []),
                'error_patterns': r.payload.get('error_patterns', []),
                'maps_to_tables': r.payload.get('maps_to_tables', []),
                'uses_secrets': r.payload.get('uses_secrets', []),
            }
            for r in java_results
        ]
        
        if state["java_context"]:
            parsers_used.append("java")
            context_parts.append("📝 Relevant Java Classes:\n" + "\n".join(
                f"- {c['name']} ({c['type']}) - Complexity: {c['complexity']}" +
                (f" [Documented by: {', '.join(c['documented_by'][:2])}]" if c.get('documented_by') else "") +
                (f" [⚠️ Errors: {len(c['error_patterns'])}]" if c.get('error_patterns') else "")
                for c in state["java_context"][:3]
            ))
    except Exception as e:
        logger.warning(f"Java context retrieval failed: {e}")
        state["java_context"] = []
    
    # 2. Documentation context with correlation
    if any(kw in intent for kw in ['doc', 'readme', 'documentation', 'guide', 'api_doc', 'coverage', 'undocumented']):
        try:
            doc_results = vector_db.search_documentation(question, top_k=5)
            state["doc_context"] = [
                {
                    'file_name': r.payload.get('file_name'),
                    'doc_type': r.payload.get('doc_type'),
                    'title': r.payload.get('title'),
                    'preview': r.payload.get('content_preview', '')[:200],
                    # NEW v4.0: Correlation data
                    'documents_classes': r.payload.get('documents_classes', []),
                    'describes_endpoints': r.payload.get('describes_endpoints', []),
                }
                for r in doc_results
            ]
            
            if state["doc_context"]:
                parsers_used.append("documentation")
                context_parts.append("\n📚 Relevant Documentation:\n" + "\n".join(
                    f"- {d['file_name']}: {d.get('title', 'No title')}" +
                    (f" [Documents: {', '.join(d['documents_classes'][:2])}]" if d.get('documents_classes') else "")
                    for d in state["doc_context"][:3]
                ))
            
            # *** NEW v4.0: Use correlation queries for coverage analysis ***
            if QDRANT_V4 and ("undocumented" in intent or "coverage" in intent):
                undoc_classes = vector_db.search_undocumented_classes(project, top_k=20)
                if undoc_classes:
                    state["undocumented_classes"] = undoc_classes
                    context_parts.append(f"\n⚠️ Found {len(undoc_classes)} undocumented classes (showing top 5):\n" + "\n".join(
                        f"- {c['name']} (complexity: {c['complexity']})"
                        for c in undoc_classes[:5]
                    ))
        
        except Exception as e:
            logger.warning(f"Documentation context retrieval failed: {e}")
            state["doc_context"] = []
    
    # 3. SQL/Database context with entity correlation
    if any(kw in intent for kw in ['database', 'schema', 'sql', 'table', 'migration', 'entity']):
        try:
            sql_results = vector_db.search_sql(question, top_k=5)
            state["sql_context"] = [
                {
                    'file_name': r.payload.get('file_name'),
                    'table_count': r.payload.get('table_count', 0),
                    'database_type': r.payload.get('database_type'),
                    # NEW v4.0: Correlation data
                    'mapped_by_entities': r.payload.get('mapped_by_entities', []),
                }
                for r in sql_results
            ]
            
            if state["sql_context"]:
                parsers_used.append("sql")
                context_parts.append("\n🗄️ Relevant SQL/Schema:\n" + "\n".join(
                    f"- {s['file_name']}: {s['table_count']} tables" +
                    (f" [Mapped by: {', '.join(s['mapped_by_entities'][:2])}]" if s.get('mapped_by_entities') else "")
                    for s in state["sql_context"][:3]
                ))
            
            # *** NEW v4.0: Use correlation queries for unmapped entities ***
            if QDRANT_V4 and ("unmapped" in intent or "entity" in intent):
                unmapped = vector_db.search_unmapped_entities(project)
                if unmapped:
                    state["unmapped_entities"] = unmapped
                    context_parts.append(f"\n⚠️ Found {len(unmapped)} unmapped entities:\n" + "\n".join(
                        f"- {e['name']} → Expected table: {e['expected_table']}"
                        for e in unmapped[:5]
                    ))
        
        except Exception as e:
            logger.warning(f"SQL context retrieval failed: {e}")
            state["sql_context"] = []
    
    # 4. Configuration context with secret usage correlation
    if any(kw in intent for kw in ['config', 'configuration', 'environment', 'secret', 'properties', 'credential']):
        try:
            config_results = vector_db.search_configuration(question, has_secrets=True if "secret" in intent else None, top_k=5)
            state["config_context"] = [
                {
                    'file_name': r.payload.get('file_name'),
                    'config_type': r.payload.get('config_type'),
                    'properties': r.payload.get('property_count', 0),
                    'has_secrets': r.payload.get('has_secrets', False),
                    # NEW v4.0: Correlation data
                    'used_by_classes': r.payload.get('used_by_classes', []),
                }
                for r in config_results
            ]
            
            if state["config_context"]:
                parsers_used.append("configuration")
                context_parts.append("\n⚙️ Relevant Configuration:\n" + "\n".join(
                    f"- {c['file_name']} ({c['config_type']}): {c['properties']} properties" +
                    (" ⚠️ Has secrets" if c.get('has_secrets') else "") +
                    (f" [Used by: {len(c['used_by_classes'])} classes]" if c.get('used_by_classes') else "")
                    for c in state["config_context"][:3]
                ))
            
            # *** NEW v4.0: Use correlation queries for hardcoded secrets ***
            if QDRANT_V4 and "secret" in intent:
                hardcoded = vector_db.find_hardcoded_secrets(top_k=50)
                if hardcoded and len(hardcoded[0]) > 0:
                    state["hardcoded_secrets"] = [
                        {
                            'file': r.payload.get('file_name'),
                            'keys': r.payload.get('secret_keys', []),
                            'used_by': r.payload.get('used_by_classes', [])
                        }
                        for r in hardcoded[0]
                    ]
                    context_parts.append(f"\n🔴 SECURITY ALERT: {len(hardcoded[0])} files with hardcoded secrets!")
        
        except Exception as e:
            logger.warning(f"Config context retrieval failed: {e}")
            state["config_context"] = []
    
    # 5. Log context with error source correlation
    if any(kw in intent for kw in ['error', 'log', 'debug', 'performance', 'exception']):
        try:
            log_results = vector_db.search_logs(question, has_errors=True if "error" in intent else None, top_k=10)
            state["log_context"] = [
                {
                    'file_path': r.payload.get('file_path'),
                    'severity': r.payload.get('severity', 'INFO'),
                    'error_count': r.payload.get('error_count', 0),
                    # NEW v4.0: Correlation data
                    'may_be_thrown_by': r.payload.get('may_be_thrown_by', []),
                }
                for r in log_results
            ]
            
            if state["log_context"]:
                parsers_used.append("logs")
                context_parts.append("\n📋 Relevant Log Files:\n" + "\n".join(
                    f"- {l['file_path']}: {l['error_count']} errors" +
                    (f" [May be thrown by: {', '.join(l['may_be_thrown_by'][:2])}]" if l.get('may_be_thrown_by') else "")
                    for l in state["log_context"][:5]
                ))
            
            # *** NEW v4.0: Use correlation queries for error-prone classes ***
            if QDRANT_V4 and ("error" in intent or "exception" in intent):
                error_prone = vector_db.search_classes_with_errors(project, min_errors=3)
                if error_prone:
                    state["classes_with_errors"] = error_prone
                    context_parts.append(f"\n🔥 Found {len(error_prone)} error-prone classes:\n" + "\n".join(
                        f"- {c['name']}: {c['error_count']} different errors"
                        for c in error_prone[:5]
                    ))
        
        except Exception as e:
            logger.warning(f"Log context retrieval failed: {e}")
            state["log_context"] = []
    
    # 6. Integration pattern context
    if any(kw in intent for kw in ['http', 'batch', 'kafka', 'message', 'integration']):
        try:
            if 'http' in intent:
                http_results = vector_db.search_http_calls(question, top_k=5)
                state["http_calls"] = [
                    {
                        'client_type': r.payload.get('client_type'),
                        'method': r.payload.get('method'),
                        'url': r.payload.get('url_pattern'),
                        'class': r.payload.get('class_name')
                    }
                    for r in http_results
                ]
                
                if state.get("http_calls"):
                    context_parts.append("\n🌐 HTTP Integrations:\n" + "\n".join(
                        f"- {h['client_type']}: {h['method']} {h['url']}"
                        for h in state["http_calls"][:3]
                    ))
        
        except Exception as e:
            logger.warning(f"Integration pattern retrieval failed: {e}")
    
    # Combine all context
    state["vector_context"] = "\n".join(context_parts) if context_parts else "No specific context found."
    state["parsers_used"] = parsers_used
    
    # Determine correlation level
    if QDRANT_V4 and GRAPH_V4:
        state["correlation_level"] = "full"
    elif QDRANT_V4 or GRAPH_V4:
        state["correlation_level"] = "partial"
    else:
        state["correlation_level"] = "none"
    
    logger.info(f"Retrieved comprehensive vector context ({len(context_parts)} sections, parsers: {parsers_used}, correlation: {state['correlation_level']})")
    
    return state


async def analyze_correlations(state: CopilotState) -> CopilotState:
    """
    NEW v4.0: Dedicated correlation analysis step.
    Builds comprehensive cross-reference reports.
    """
    intent = state.get("intent", "")
    project = state.get("project", "default")
    
    # Skip if not correlation-focused
    if not any(kw in intent for kw in ['correlate', 'coverage', 'undocumented', 'unmapped', 'secret', 'error', 'health']):
        return state
    
    logger.info("[v4.0] Running correlation analysis...")
    
    # 1. Documentation-Code correlation
    doc_context = state.get("doc_context", [])
    java_context = state.get("java_context", [])
    
    if doc_context and java_context:
        doc_code_links = []
        for doc in doc_context:
            doc_classes = doc.get('documents_classes', [])
            for class_name in doc_classes:
                if any(c['name'] == class_name for c in java_context):
                    doc_code_links.append({
                        'document': doc['file_name'],
                        'class': class_name,
                        'type': 'documented'
                    })
        
        state["doc_code_correlation"] = doc_code_links
        logger.info(f"  → Doc-Code: {len(doc_code_links)} links")
    
    # 2. Log-Code correlation
    log_context = state.get("log_context", [])
    if log_context and java_context:
        error_source_map = {}
        for log in log_context:
            thrown_by = log.get('may_be_thrown_by', [])
            for class_name in thrown_by:
                if class_name not in error_source_map:
                    error_source_map[class_name] = []
                error_source_map[class_name].append({
                    'log_file': log.get('file_path'),
                    'error_count': log.get('error_count', 0)
                })
        
        state["error_source_mapping"] = error_source_map
        logger.info(f"  → Log-Code: {len(error_source_map)} error sources mapped")
    
    # 3. SQL-Entity correlation
    sql_context = state.get("sql_context", [])
    if sql_context and java_context:
        entity_table_links = []
        for sql in sql_context:
            entities = sql.get('mapped_by_entities', [])
            for entity_name in entities:
                if any(c['name'] == entity_name for c in java_context):
                    entity_table_links.append({
                        'sql_file': sql['file_name'],
                        'entity': entity_name,
                        'type': 'mapped'
                    })
        
        state["schema_code_correlation"] = entity_table_links
        logger.info(f"  → SQL-Entity: {len(entity_table_links)} mappings")
    
    # 4. Secret-Usage correlation
    config_context = state.get("config_context", [])
    if config_context and java_context:
        secret_usage_map = {}
        for config in config_context:
            using_classes = config.get('used_by_classes', [])
            for class_name in using_classes:
                if class_name not in secret_usage_map:
                    secret_usage_map[class_name] = []
                secret_usage_map[class_name].append({
                    'config_file': config['file_name'],
                    'has_secrets': config.get('has_secrets', False)
                })
        
        state["secret_code_correlation"] = secret_usage_map
        logger.info(f"  → Secret-Usage: {len(secret_usage_map)} classes using secrets")
    
    logger.info("[v4.0] Correlation analysis complete")
    
    return state


async def analyze_logs(state: CopilotState) -> CopilotState:
    """
    Analyze logs for errors, performance, and patterns.
    Enhanced with v4.0 correlation data.
    """
    intent = state.get("intent", "")
    
    if not any(kw in intent for kw in ['log', 'error', 'debug', 'performance']):
        state["log_analysis"] = {}
        state["log_severity_score"] = 0.0
        return state
    
    log_context = state.get("log_context", [])
    error_patterns = state.get("error_patterns", [])
    
    if not log_context and not error_patterns:
        state["log_analysis"] = {}
        state["log_severity_score"] = 0.0
        return state
    
    # Analyze severity
    severity_weights = {
        'FATAL': 10,
        'ERROR': 7,
        'WARN': 3,
        'INFO': 1,
        'DEBUG': 0.5,
        'TRACE': 0.1
    }
    
    total_severity = sum(
        severity_weights.get(log.get('severity', 'INFO'), 1) 
        for log in log_context
    )
    
    if log_context:
        avg_severity = total_severity / len(log_context)
        severity_score = min(100, avg_severity * 10)
    else:
        severity_score = 0.0
    
    state["log_severity_score"] = severity_score
    
    # Build analysis summary with v4.0 correlation data
    analysis = {
        'total_files': len(log_context),
        'total_errors': sum(log.get('error_count', 0) for log in log_context),
        'severity_level': (
            'CRITICAL' if severity_score > 70 else
            'HIGH' if severity_score > 50 else
            'MEDIUM' if severity_score > 30 else
            'LOW'
        ),
        'severity_score': severity_score,
        # NEW v4.0: Include correlation data
        'error_sources': state.get("error_source_mapping", {}),
        'affected_classes': list(state.get("error_source_mapping", {}).keys()),
        'correlation_available': QDRANT_V4 or GRAPH_V4
    }
    
    state["log_analysis"] = analysis
    
    logger.info(f"Log analysis complete: {analysis['total_errors']} errors, severity: {analysis['severity_level']}, correlated: {len(analysis['affected_classes'])} classes")
    
    return state


async def compute_gnn(state: CopilotState) -> CopilotState:
    """
    Compute GNN embeddings.
    """
    try:
        embeddings = await gnn_service.compute_embeddings(state, model_type='gcn')
        state["gnn_embedding"] = embeddings
        
        if embeddings:
            summary = await gnn_service.compute_graph_summary(embeddings)
            state["gnn_summary"] = summary
            
            java_context = state.get("java_context", [])
            if java_context:
                focal_node = java_context[0].get('name')
                if focal_node:
                    similar = await gnn_service.find_similar_nodes(focal_node, top_k=5)
                    state["similar_nodes"] = similar
        
        logger.info(f"Computed GNN embeddings for {len(embeddings)} nodes")
    
    except Exception as e:
        logger.warning(f"GNN computation failed: {e}")
        state["gnn_embedding"] = {}
        state["gnn_summary"] = {}
        state["similar_nodes"] = []
    
    return state


async def run_rl_planner(state: CopilotState) -> CopilotState:
    """
    Enhanced RL planner with v4.0 correlation-aware actions.
    """
    try:
        plan = await rl_planner_service.plan(state, max_actions=10)
        state["rl_plan"] = plan
        
        quality = rl_planner_service.get_plan_quality_score(plan, state)
        state["plan_quality"] = quality
        
        explanation = rl_planner_service.explain_plan(plan)
        state["plan_explanation"] = explanation
        
        logger.info(f"Generated plan with {len(plan)} actions (quality: {quality:.2f})")
    
    except Exception as e:
        logger.warning(f"RL planning failed: {e}")
        # Default plan based on intent
        intent = state.get("intent", "general")
        if "documentation" in intent or "coverage" in intent:
            state["rl_plan"] = ["documentation_coverage_analysis", "doc_generation"]
        elif "error" in intent or "log" in intent:
            state["rl_plan"] = ["log_analysis", "error_source_analysis", "impact_analysis"]
        elif "secret" in intent or "security" in intent:
            state["rl_plan"] = ["security_analysis", "secret_audit"]
        elif "entity" in intent or "database" in intent:
            state["rl_plan"] = ["database_validation", "entity_mapping_check"]
        else:
            state["rl_plan"] = ["general_analysis"]
        state["plan_quality"] = 0.5
        state["plan_explanation"] = {}
    
    return state


async def run_agents(state: CopilotState) -> CopilotState:
    """
    Execute agents based on RL plan.
    """
    agent_map = {
        "dependency_analysis": dependency_agent.handle_dependency,
        "controller_flow": controller_agent.handle_controller,
        "architecture_overview": architecture_agent.handle_architecture,
        "impact_analysis": impact_agent.handle_impact,
        "refactor_suggestion": refactor_agent.handle_refactor,
        "test_generation": test_agent.handle_test,
        "doc_generation": doc_agent.handle_doc,
        "static_analysis": static_analysis_agent.handle_static_analysis,
        "swagger_generation": swagger_agent.handle_swagger,
        "metrics_analysis": metrics_agent.handle_metrics,
        "memory_retrieval": memory_agent.handle_memory,
        "log_analysis": log_analysis_agent.handle_log_analysis,
        "security_analysis": security_agent.handle_security,
        "performance_analysis": performance_agent.handle_performance,
    }
    
    plan = state.get("rl_plan", [])
    executed = 0
    
    for step in plan:
        if step in agent_map:
            try:
                state = await agent_map[step](state)
                executed += 1
                logger.debug(f"Executed agent: {step}")
            except Exception as e:
                logger.error(f"Error executing agent {step}: {e}")
    
    logger.info(f"Executed {executed}/{len(plan)} agents successfully")
    
    return state


async def validate_architecture(state: CopilotState) -> CopilotState:
    """
    Enhanced architecture validation.
    """
    try:
        state = await architecture_validator.validate(state)
        
        validation = state.get("architecture_validation", {})
        state["validation_score"] = validation.get("overall_score", 0)
        state["security_score"] = validation.get("security_score", state.get("security_score", 0))
        state["performance_score"] = validation.get("performance_score", state.get("performance_score", 0))
        
        logger.info(f"Validation complete (score: {state['validation_score']}/100)")
    
    except Exception as e:
        logger.warning(f"Architecture validation failed: {e}")
        state["validation_score"] = 50
        if "security_score" not in state:
            state["security_score"] = 50
        if "performance_score" not in state:
            state["performance_score"] = 50
    
    return state


async def generate_answer(state: CopilotState) -> CopilotState:
    """
    Generate final answer with guardrails, validation, and v4.0 correlation insights.
    """
    try:
        # Build prompt with v4.0 correlation data
        base_prompt = PromptBuilder.build_prompt(state)
        
        # Add correlation insights to prompt if available
        if state.get("correlation_level") != "none":
            correlation_context = "\n\n=== CORRELATION INSIGHTS (v4.0) ===\n"
            
            if state.get("doc_code_correlation"):
                correlation_context += f"\nDocumentation Coverage: {len(state['doc_code_correlation'])} links found"
                if state.get("undocumented_classes"):
                    correlation_context += f"\n⚠️ {len(state['undocumented_classes'])} classes lack documentation"
            
            if state.get("error_source_mapping"):
                correlation_context += f"\n\nError Tracking: {len(state['error_source_mapping'])} error sources identified"
                if state.get("classes_with_errors"):
                    correlation_context += f"\n🔥 {len(state['classes_with_errors'])} classes are error-prone"
            
            if state.get("schema_code_correlation"):
                correlation_context += f"\n\nDatabase Mapping: {len(state['schema_code_correlation'])} entity-table links"
                if state.get("unmapped_entities"):
                    correlation_context += f"\n⚠️ {len(state['unmapped_entities'])} unmapped entities found"
            
            if state.get("hardcoded_secrets"):
                correlation_context += f"\n\n🔴 SECURITY ALERT: {len(state['hardcoded_secrets'])} hardcoded secrets detected"
            
            base_prompt += correlation_context
        
        # Inject guardrails
        enhanced_prompt = inject_guardrails(
            base_prompt,
            intent=state.get("intent", "general"),
            environment="production"
        )
        
        # Generate response
        response = await generate_response(enhanced_prompt)
        
        answer_text = response.get("choices", [{}])[0].get("text", "")
        
        if not answer_text:
            answer_text = "I apologize, but I couldn't generate a response."
        
        # Validate response
        is_valid, parsed, issues = validate_response(
            answer_text,
            intent=state.get("intent", "general")
        )
        
        # Detect hallucinations
        hallucinations = detect_hallucinations(answer_text, {
            'service_graph': state.get("service_graph", {}),
            'java_context': state.get("java_context", []),
            'log_context': state.get("log_context", [])
        })
        
        # Adjust based on validation
        if not is_valid or hallucinations:
            logger.warning(f"Response validation issues: {len(issues)} issues, {len(hallucinations)} hallucinations")
        
        state["final_answer"] = answer_text
        
        # Reflect on answer
        state = await reflection_service.reflect_on_answer(state)
        state = await reflection_service.reward_plan(state)
        reflection_service.store_run(state)
        
        # Calculate confidence with v4.0 correlation factors
        confidence_factors = [
            1.0 if state.get("java_context") else 0.0,
            1.0 if state.get("graph_result") else 0.0,
            0.8 if state.get("log_context") else 0.0,
            0.8 if state.get("doc_context") else 0.0,
            0.8 if state.get("sql_context") else 0.0,
            0.8 if state.get("config_context") else 0.0,
            0.8 if state.get("gnn_embedding") else 0.0,
            state.get("plan_quality", 0.5),
            state.get("reflection", {}).get("quality_score", 0.5),
            1.0 if is_valid else 0.3,
            1.0 if not hallucinations else 0.5,
            # NEW v4.0: Correlation bonus
            0.2 if state.get("correlation_level") == "full" else 0.1 if state.get("correlation_level") == "partial" else 0.0,
        ]
        
        state["confidence_score"] = sum(confidence_factors) / len(confidence_factors)
        state["quality_score"] = state.get("reflection", {}).get("quality_score", 0.5)
        
        logger.info(f"Generated answer (confidence: {state['confidence_score']:.2f}, quality: {state['quality_score']:.2f}, correlation: {state.get('correlation_level', 'none')})")
    
    except Exception as e:
        logger.error(f"Answer generation failed: {e}")
        state["final_answer"] = f"I encountered an error: {str(e)}"
        state["confidence_score"] = 0.0
        state["quality_score"] = 0.0
    
    return state


# =========================================================
# WORKFLOW CONSTRUCTION
# =========================================================

def build_copilot() -> StateGraph:
    """
    Build the enhanced copilot workflow graph with v4.0 correlation.
    """
    workflow = StateGraph(CopilotState)
    
    # Add all nodes
    workflow.add_node("intent", detect_intent)
    workflow.add_node("graph", query_graph)
    workflow.add_node("vector", retrieve_vector_context)
    workflow.add_node("correlations", analyze_correlations)  # NEW v4.0
    workflow.add_node("log_analysis", analyze_logs)
    workflow.add_node("gnn", compute_gnn)
    workflow.add_node("rl_planner", run_rl_planner)
    workflow.add_node("agents", run_agents)
    workflow.add_node("validator", validate_architecture)
    workflow.add_node("answer", generate_answer)
    
    # Set entry point
    workflow.set_entry_point("intent")
    
    # Build workflow with NEW correlation step
    workflow.add_edge("intent", "graph")
    workflow.add_edge("graph", "vector")
    workflow.add_edge("vector", "correlations")  # NEW v4.0
    workflow.add_edge("correlations", "log_analysis")
    workflow.add_edge("log_analysis", "gnn")
    workflow.add_edge("gnn", "rl_planner")
    workflow.add_edge("rl_planner", "agents")
    workflow.add_edge("agents", "validator")
    workflow.add_edge("validator", "answer")
    workflow.add_edge("answer", END)
    
    return workflow.compile()


# Build copilot workflow
copilot = build_copilot()


# =========================================================
# PUBLIC API
# =========================================================

async def run_copilot(question: str, project: str = "default") -> str:
    """
    Run the copilot v4.0 with a user question.
    """
    start_time = datetime.now()
    logger.info(f"Running Copilot v4.0 for question: {question[:60]}...")
    
    try:
        result = await copilot.ainvoke({
            "question": question,
            "project": project,
            "timestamp": start_time.isoformat()
        })
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        answer = result.get("final_answer", "")
        quality = result.get("quality_score", 0)
        confidence = result.get("confidence_score", 0)
        parsers = result.get("parsers_used", [])
        correlation = result.get("correlation_level", "none")
        
        logger.info(f"Copilot completed in {execution_time:.2f}s (quality: {quality:.2f}, confidence: {confidence:.2f}, parsers: {parsers}, correlation: {correlation})")
        
        return answer
    
    except Exception as e:
        logger.error(f"Error running copilot: {e}", exc_info=True)
        return f"I encountered an error processing your question: {str(e)}"


async def run_copilot_detailed(question: str, project: str = "default") -> Dict[str, Any]:
    """
    Run copilot v4.0 and return detailed results with correlation data.
    """
    start_time = datetime.now()
    logger.info(f"Running detailed Copilot v4.0 for question: {question[:60]}...")
    
    try:
        result = await copilot.ainvoke({
            "question": question,
            "project": project,
            "timestamp": start_time.isoformat()
        })
        
        result["execution_time"] = (datetime.now() - start_time).total_seconds()
        
        return result
    
    except Exception as e:
        logger.error(f"Error running detailed copilot: {e}", exc_info=True)
        return {
            "question": question,
            "project": project,
            "final_answer": f"Error: {str(e)}",
            "error": str(e),
            "execution_time": (datetime.now() - start_time).total_seconds()
        }


# =========================================================
# CONVENIENCE FUNCTIONS - Enhanced with v4.0
# =========================================================

async def analyze_error_from_log(log_message: str, project: str = "default") -> Dict[str, Any]:
    """
    Specialized function to analyze errors from log messages.
    NEW v4.0: Includes error source correlation.
    """
    question = f"Analyze this error and find the root cause with source code correlation: {log_message}"
    return await run_copilot_detailed(question, project)


async def investigate_performance_issue(description: str, project: str = "default") -> Dict[str, Any]:
    """Specialized function for performance investigation."""
    question = f"Investigate this performance issue: {description}"
    return await run_copilot_detailed(question, project)


async def check_system_health(project: str = "default") -> Dict[str, Any]:
    """
    Run comprehensive system health check.
    NEW v4.0: Includes all correlation metrics.
    """
    question = "Perform a comprehensive system health check including code quality, errors, performance, documentation coverage, entity mappings, and security audit"
    return await run_copilot_detailed(question, project)


async def analyze_database_schema(project: str = "default") -> Dict[str, Any]:
    """
    Analyze database schema and migrations.
    NEW v4.0: Includes entity-table mapping validation.
    """
    question = "Analyze the database schema, migrations, and validate entity-table mappings. Identify unmapped entities and orphaned tables."
    return await run_copilot_detailed(question, project)


async def review_documentation(project: str = "default") -> Dict[str, Any]:
    """
    Review project documentation quality.
    NEW v4.0: Includes documentation coverage analysis.
    """
    question = "Review the project documentation quality, identify gaps, find undocumented classes and endpoints, and analyze documentation coverage"
    return await run_copilot_detailed(question, project)


async def audit_configuration(project: str = "default") -> Dict[str, Any]:
    """
    Audit configuration for security and best practices.
    NEW v4.0: Includes hardcoded secret detection and usage tracking.
    """
    question = "Audit the configuration files for security issues, detect hardcoded secrets, track secret usage across codebase, and identify best practice violations"
    return await run_copilot_detailed(question, project)


async def find_undocumented_code(project: str = "default") -> Dict[str, Any]:
    """
    NEW v4.0: Find all undocumented classes and endpoints.
    """
    question = "Find all undocumented classes and REST endpoints. Prioritize by complexity and importance."
    return await run_copilot_detailed(question, project)


async def trace_error_to_source(error_pattern: str, project: str = "default") -> Dict[str, Any]:
    """
    NEW v4.0: Trace error patterns to source code.
    """
    question = f"Trace this error pattern to its source code: {error_pattern}. Show which classes may throw this error."
    return await run_copilot_detailed(question, project)


async def validate_entity_mappings(project: str = "default") -> Dict[str, Any]:
    """
    NEW v4.0: Validate all JPA entity-table mappings.
    """
    question = "Validate all JPA entity-table mappings. Find unmapped entities and orphaned database tables."
    return await run_copilot_detailed(question, project)


async def scan_hardcoded_secrets(project: str = "default") -> Dict[str, Any]:
    """
    NEW v4.0: Scan for hardcoded secrets and track usage.
    """
    question = "Scan for all hardcoded secrets and credentials. Show which classes use each secret and identify security risks."
    return await run_copilot_detailed(question, project)