from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from dotenv import load_dotenv

load_dotenv()

# ──────────────────────────────────────────────────────────────────────────────
# LOGGING
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class MethodCall:
    """Represents a method call from one method to another."""
    caller_class: str
    caller_method: str
    callee_service: str      # Field name (e.g., "userRepository")
    callee_method: str       # Method name (e.g., "save")
    callee_type: str         # Field type (e.g., "UserRepository")
    line_number: int
    is_async: bool = False
    is_conditional: bool = False
    context: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'caller_class': self.caller_class,
            'caller_method': self.caller_method,
            'callee_service': self.callee_service,
            'callee_method': self.callee_method,
            'callee_type': self.callee_type,
            'line_number': self.line_number,
            'is_async': self.is_async,
            'is_conditional': self.is_conditional,
            'context': self.context,
        }
def _build_logger(name: str) -> logging.Logger:
    fmt = "%(asctime)s [%(levelname)s] %(name)s — %(message)s"
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(fmt, datefmt="%Y-%m-%dT%H:%M:%S"))
    log = logging.getLogger(name)
    log.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    log.addHandler(handler)
    log.propagate = False
    return log


logger = _build_logger("IngestionV5")

# ──────────────────────────────────────────────────────────────────────────────
# OPTIONAL DEPENDENCY IMPORTS — graceful degradation
# ──────────────────────────────────────────────────────────────────────────────

# ── Qdrant client (v4.3) ─────────────────────────────────────────────────────
try:
    from clients.qdrant_client import (      # noqa: F401
        UltimateQdrantClientV43,
        get_ultimate_qdrant_client,
    )
    QDRANT_AVAILABLE = True
    QDRANT_VERSION = "4.3"
except ImportError:
    try:
        from clients.qdrant_client import get_enhanced_qdrant_client as get_ultimate_qdrant_client  # noqa: F401
        QDRANT_AVAILABLE = True
        QDRANT_VERSION = "4.x"
    except ImportError:
        QDRANT_AVAILABLE = False
        QDRANT_VERSION = "unavailable"
        logger.warning("Qdrant client not found — vector-DB phase will be skipped.")

# ── Graph service (v4.3) ──────────────────────────────────────────────────────
_GRAPH_SYMBOLS: List[str] = [
    "ingest_java_class_with_integrations",
    "ingest_documentation_file",
    "ingest_log_analysis",
    "ingest_sql_file",
    "ingest_configuration_file",
    "run_all_correlations",
    "correlate_docs_with_code",
    "correlate_logs_with_code",
    "correlate_sql_with_code",
    "correlate_secrets_with_code",
    "delete_node_by_id",
    "update_node_properties",
    "get_database_stats",
    "get_undocumented_classes",
    "get_unmapped_entities",
    "get_all_secrets",
    "clear_database",
    "check_connection",
    "BatchProcessor",
]

GRAPH_AVAILABLE = False
GRAPH_VERSION = "unavailable"
_graph_mod: Optional[Any] = None

try:
    import clients.graph_service as _graph_mod  # type: ignore

    _missing = [s for s in _GRAPH_SYMBOLS if not hasattr(_graph_mod, s)]
    if _missing:
        logger.warning(
            "Graph service is missing symbols: %s — some graph features disabled.",
            _missing,
        )
    GRAPH_AVAILABLE = True
    GRAPH_VERSION = "4.3"
    logger.info("Graph service v4.3 loaded successfully.")
except ImportError:
    logger.warning("Graph service not found — graph-DB phase will be skipped.")

# ── Java parser ───────────────────────────────────────────────────────────────
try:
    from parsers.java_parser import (
        UnifiedJavaParser,
        ParserConfig as JavaParserConfig,
        print_analysis_report as print_java_report,
    )
    JAVA_PARSER_AVAILABLE = True
except ImportError:
    JAVA_PARSER_AVAILABLE = False
    logger.warning("Java parser not found.")

# ── Log parser ────────────────────────────────────────────────────────────────
try:
    from parsers.log_parser import (
        LogAnalyzer,
        print_analysis_report as print_log_report,
    )
    LOG_PARSER_AVAILABLE = True
except ImportError:
    LOG_PARSER_AVAILABLE = False
    logger.warning("Log parser not found.")

# ── Documentation parser ──────────────────────────────────────────────────────
try:
    from parsers.doc_parser import (
        DocumentationParser,
        DocParserConfig,
        analyze_documentation_coverage,
    )
    DOC_PARSER_AVAILABLE = True
except ImportError:
    DOC_PARSER_AVAILABLE = False
    logger.warning("Documentation parser not found.")

# ── SQL parser ────────────────────────────────────────────────────────────────
try:
    from parsers.sql_parser import SQLParser, SQLParserConfig
    SQL_PARSER_AVAILABLE = True
except ImportError:
    SQL_PARSER_AVAILABLE = False
    logger.warning("SQL parser not found.")

# ── Config parser (new in v5.0) ───────────────────────────────────────────────
try:
    from parsers.config_parser import ConfigParser, ConfigParserConfig
    CONFIG_PARSER_AVAILABLE = True
except ImportError:
    CONFIG_PARSER_AVAILABLE = False
    logger.warning("Config parser not found — configuration indexing will be skipped.")


# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class IngestionConfig:
    """
    Single source of truth for all runtime settings.
    Validated at startup via :meth:`validate`.
    """

    # ── Paths ─────────────────────────────────────────────────────────────────
    projects_dir: str = field(
        default_factory=lambda: os.getenv("PROJECTS_DIR", "projects")
    )
    export_dir: str = field(
        default_factory=lambda: os.getenv("EXPORT_DIR", "exports")
    )

    # ── Feature flags ─────────────────────────────────────────────────────────
    enable_vector_db: bool = field(
        default_factory=lambda: os.getenv("ENABLE_VECTOR_DB", "true").lower() == "true"
    )
    enable_graph_db: bool = field(
        default_factory=lambda: os.getenv("ENABLE_GRAPH_DB", "true").lower() == "true"
    )
    enable_correlation: bool = field(
        default_factory=lambda: os.getenv("ENABLE_CORRELATION", "true").lower() == "true"
    )
    enable_post_analysis: bool = field(
        default_factory=lambda: os.getenv("ENABLE_POST_ANALYSIS", "true").lower() == "true"
    )
    enable_export: bool = field(
        default_factory=lambda: os.getenv("ENABLE_EXPORT", "true").lower() == "true"
    )
    dry_run: bool = field(
        default_factory=lambda: os.getenv("DRY_RUN", "false").lower() == "true"
    )
    parallel_projects: bool = field(
        default_factory=lambda: os.getenv("PARALLEL_PROJECTS", "false").lower() == "true"
    )

    # ── Concurrency ───────────────────────────────────────────────────────────
    max_workers: int = field(
        default_factory=lambda: int(os.getenv("MAX_WORKERS", "4"))
    )

    # ── Limits ────────────────────────────────────────────────────────────────
    max_log_files: int = field(
        default_factory=lambda: int(os.getenv("MAX_LOG_FILES", "1000"))
    )
    max_doc_files: int = field(
        default_factory=lambda: int(os.getenv("MAX_DOC_FILES", "1000"))
    )
    max_sql_files: int = field(
        default_factory=lambda: int(os.getenv("MAX_SQL_FILES", "1000"))
    )
    max_config_files: int = field(
        default_factory=lambda: int(os.getenv("MAX_CONFIG_FILES", "1000"))
    )
    max_graph_classes: int = field(
        default_factory=lambda: int(os.getenv("MAX_GRAPH_CLASSES", "9999999"))
    )

    # ── Retry ─────────────────────────────────────────────────────────────────
    phase_retries: int = field(
        default_factory=lambda: int(os.getenv("PHASE_RETRIES", "3"))
    )
    retry_backoff_base: float = field(
        default_factory=lambda: float(os.getenv("RETRY_BACKOFF", "2.0"))
    )

    # ── Parser configs (built lazily) ─────────────────────────────────────────
    _java_config: Optional[Any] = field(default=None, init=False, repr=False)
    _doc_config: Optional[Any] = field(default=None, init=False, repr=False)
    _sql_config: Optional[Any] = field(default=None, init=False, repr=False)
    _config_parser_config: Optional[Any] = field(default=None, init=False, repr=False)

    @property
    def java_config(self) -> Any:
        if self._java_config is None and JAVA_PARSER_AVAILABLE:
            self._java_config = JavaParserConfig(
                include_full_code=True,
                extract_method_bodies=True,
                detect_code_smells=True,
                detect_design_patterns=True,
                analyze_security=True,
                analyze_performance=True,
                analyze_architecture=True,
                calculate_quality_metrics=True,
                detect_http_calls=True,
                detect_batch_operations=True,  # ✅ Keep only ONE
                detect_message_queues=True,
                verbose=False,
            )
        return self._java_config

    @property
    def doc_config(self) -> Any:
        if self._doc_config is None and DOC_PARSER_AVAILABLE:
            self._doc_config = DocParserConfig(
                include_full_content=False,
                max_file_size_mb=25.0,
                extract_code_blocks=True,
                extract_links=True,
                extract_images=True,
                parse_frontmatter=True,
                extract_metadata=True,
                pdf_extract_images=False,
                pdf_preserve_layout=True,
                docx_extract_comments=True,
                docx_extract_track_changes=False,
                verbose=False,
            )
        return self._doc_config

    @property
    def sql_config(self) -> Any:
        if self._sql_config is None and SQL_PARSER_AVAILABLE:
            self._sql_config = SQLParserConfig(
                include_full_content=False,
                max_file_size_mb=20.0,
                extract_queries=True,
                analyze_complexity=True,
                detect_anti_patterns=True,
                verbose=False,
            )
        return self._sql_config

    def validate(self) -> List[str]:
        """
        Validate configuration and return a list of error strings.
        An empty list means the config is valid.
        """
        errors: List[str] = []

        if self.enable_vector_db and not QDRANT_AVAILABLE:
            errors.append(
                "ENABLE_VECTOR_DB=true but Qdrant client could not be imported."
            )
        if self.enable_graph_db and not GRAPH_AVAILABLE:
            errors.append(
                "ENABLE_GRAPH_DB=true but Graph service could not be imported."
            )
        if self.max_workers < 1:
            errors.append("MAX_WORKERS must be >= 1.")
        if self.phase_retries < 0:
            errors.append("PHASE_RETRIES must be >= 0.")

        return errors

    def log_summary(self) -> None:
        banner = "=" * 72
        logger.info(banner)
        logger.info("INGESTION SERVICE v5.0 — CONFIGURATION")
        logger.info(banner)
        logger.info("  projects_dir     : %s", self.projects_dir)
        logger.info("  export_dir       : %s", self.export_dir)
        logger.info("  vector_db        : %s (Qdrant %s)", self.enable_vector_db, QDRANT_VERSION)
        logger.info("  graph_db         : %s (Graph %s)", self.enable_graph_db, GRAPH_VERSION)
        logger.info("  correlation      : %s", self.enable_correlation)
        logger.info("  post_analysis    : %s", self.enable_post_analysis)
        logger.info("  export           : %s", self.enable_export)
        logger.info("  dry_run          : %s", self.dry_run)
        logger.info("  parallel_projects: %s (workers=%d)", self.parallel_projects, self.max_workers)
        logger.info("  java_parser      : %s", JAVA_PARSER_AVAILABLE)
        logger.info("  log_parser       : %s", LOG_PARSER_AVAILABLE)
        logger.info("  doc_parser       : %s", DOC_PARSER_AVAILABLE)
        logger.info("  sql_parser       : %s", SQL_PARSER_AVAILABLE)
        logger.info("  config_parser    : %s", CONFIG_PARSER_AVAILABLE)
        logger.info(banner)  # ✅ Just end here


# ──────────────────────────────────────────────────────────────────────────────
# METRICS — typed result objects
# ──────────────────────────────────────────────────────────────────────────────


@dataclass
class PhaseResult:
    """Outcome of a single ingestion phase."""
    phase: str
    success: bool
    duration_s: float
    items_processed: int = 0
    errors: List[str] = field(default_factory=list)
    detail: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        status = "✅" if self.success else "❌"
        return (
            f"{status} [{self.phase}] "
            f"items={self.items_processed} "
            f"duration={self.duration_s:.2f}s "
            f"errors={len(self.errors)}"
        )


@dataclass
class ProjectIngestionResult:
    """Full ingestion result for one project."""
    project_name: str
    project_path: str
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    phases: List[PhaseResult] = field(default_factory=list)

    # ── Parse counters ────────────────────────────────────────────────────────
    java_files: int = 0
    java_classes: int = 0
    java_methods: int = 0
    java_endpoints: int = 0
    java_http_calls: int = 0
    java_batch_ops: int = 0
    java_method_calls: int = 0  
    java_batch_jobs: int = 0   
    method_call_details: List[Dict[str, Any]] = field(default_factory=list) 
    batch_job_details: List[Dict[str, Any]] = field(default_factory=list) 
    java_mq: int = 0
    java_code_smells: int = 0
    java_security_issues: int = 0
    java_design_patterns: int = 0

    log_files: int = 0
    log_errors: int = 0
    log_warnings: int = 0
    log_error_patterns: int = 0

    doc_files: int = 0
    doc_words: int = 0
    doc_pages: int = 0
    doc_code_blocks: int = 0
    doc_readme_count: int = 0
    doc_by_type: Dict[str, int] = field(default_factory=dict)

    sql_files: int = 0
    sql_tables: int = 0
    sql_procedures: int = 0
    sql_anti_patterns: int = 0

    config_files: int = 0
    config_secrets: int = 0
    config_hardcoded: int = 0

    # ── DB counters ───────────────────────────────────────────────────────────
    vector_indexed: int = 0
    graph_nodes: int = 0
    graph_relationships: int = 0

    # ── Correlation counters ──────────────────────────────────────────────────
    doc_code_links: int = 0
    log_code_links: int = 0
    sql_entity_links: int = 0
    secret_code_links: int = 0
    total_correlations: int = 0

    # ── Quality ───────────────────────────────────────────────────────────────
    quality_grade: Optional[str] = None
    maintainability_index: float = 0.0
    technical_debt_ratio: float = 0.0
    architecture_type: Optional[str] = None
    architecture_confidence: float = 0.0

    @property
    def total_errors(self) -> int:
        return sum(len(p.errors) for p in self.phases)

    @property
    def duration_s(self) -> float:
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()

    @property
    def success(self) -> bool:
        return all(p.success for p in self.phases)

    def phase_by_name(self, name: str) -> Optional[PhaseResult]:
        return next((p for p in self.phases if p.phase == name), None)

    def log_summary(self) -> None:
        sep = "=" * 72
        logger.info(sep)
        logger.info("PROJECT INGESTION SUMMARY v5.0: %s", self.project_name)
        logger.info(sep)
        logger.info("  duration      : %.2fs", self.duration_s)
        logger.info("  overall       : %s", "SUCCESS" if self.success else "PARTIAL/FAILED")

        logger.info("\n  ── JAVA ─────────────────────────────────────────────")
        logger.info("  files=%d  classes=%d  methods=%d  endpoints=%d",
                    self.java_files, self.java_classes, self.java_methods, self.java_endpoints)
        logger.info("  http_calls=%d  batch_ops=%d  mq=%d",
                    self.java_http_calls, self.java_batch_ops, self.java_mq)
        logger.info("  smells=%d  security=%d  patterns=%d",
                    self.java_code_smells, self.java_security_issues, self.java_design_patterns)

        if self.log_files:
            logger.info("\n  ── LOGS ─────────────────────────────────────────────")
            logger.info("  files=%d  errors=%d  warnings=%d  patterns=%d",
                        self.log_files, self.log_errors, self.log_warnings, self.log_error_patterns)

        if self.doc_files:
            logger.info("\n  ── DOCS ─────────────────────────────────────────────")
            logger.info("  files=%d  words=%d  pages=%d  code_blocks=%d  readme=%d",
                        self.doc_files, self.doc_words, self.doc_pages,
                        self.doc_code_blocks, self.doc_readme_count)
            logger.info("  by_type: %s", self.doc_by_type)

        if self.sql_files:
            logger.info("\n  ── SQL ──────────────────────────────────────────────")
            logger.info("  files=%d  tables=%d  procs=%d  anti_patterns=%d",
                        self.sql_files, self.sql_tables, self.sql_procedures, self.sql_anti_patterns)

        if self.config_files:
            logger.info("\n  ── CONFIG ───────────────────────────────────────────")
            logger.info("  files=%d  secrets=%d  hardcoded=%d",
                        self.config_files, self.config_secrets, self.config_hardcoded)

        logger.info("\n  ── DATABASES ────────────────────────────────────────")
        logger.info("  vector_indexed=%d  graph_nodes=%d  graph_rels=%d",
                    self.vector_indexed, self.graph_nodes, self.graph_relationships)

        logger.info("\n  ── CORRELATIONS ─────────────────────────────────────")
        logger.info("  doc↔code=%d  log↔code=%d  sql↔entity=%d  secret↔code=%d  total=%d",
                    self.doc_code_links, self.log_code_links,
                    self.sql_entity_links, self.secret_code_links, self.total_correlations)

        logger.info("\n  ── QUALITY ──────────────────────────────────────────")
        logger.info("  grade=%s  maintainability=%.1f  debt=%.1f%%  arch=%s (%.0f%%)",
                    self.quality_grade, self.maintainability_index,
                    self.technical_debt_ratio * 100,
                    self.architecture_type, self.architecture_confidence * 100)

        if self.total_errors:
            logger.warning("  ── ERRORS (%d) ──────────────────────────────────────", self.total_errors)
            for phase in self.phases:
                for err in phase.errors:
                    logger.warning("    [%s] %s", phase.phase, err)

        logger.info(sep)


@dataclass
class BatchIngestionResult:
    """Aggregated result across all projects."""
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    project_results: List[ProjectIngestionResult] = field(default_factory=list)

    @property
    def duration_s(self) -> float:
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()

    def total(self, attr: str) -> int:
        return sum(getattr(r, attr, 0) for r in self.project_results)

    def log_summary(self) -> None:
        sep = "=" * 72
        logger.info(sep)
        logger.info("BATCH INGESTION SUMMARY v5.0")
        logger.info(sep)
        logger.info("  projects processed : %d", len(self.project_results))
        logger.info("  total duration     : %.2fs", self.duration_s)
        logger.info("  java classes       : %d", self.total("java_classes"))
        logger.info("  java methods       : %d", self.total("java_methods"))
        logger.info("  log files          : %d", self.total("log_files"))
        logger.info("  doc files          : %d", self.total("doc_files"))
        logger.info("  sql files          : %d", self.total("sql_files"))
        logger.info("  vector indexed     : %d", self.total("vector_indexed"))
        logger.info("  graph nodes        : %d", self.total("graph_nodes"))
        logger.info("  total correlations : %d", self.total("total_correlations"))
        logger.info(sep)


# ──────────────────────────────────────────────────────────────────────────────
# UTILITIES
# ──────────────────────────────────────────────────────────────────────────────

def _with_retry(
    fn: Callable[[], Any],
    retries: int,
    backoff_base: float,
    label: str,
) -> Tuple[Any, Optional[str]]:
    """
    Execute *fn* up to *retries* times with exponential back-off.
    Returns ``(result, None)`` on success or ``(None, error_str)`` on failure.
    """
    last_err: Optional[str] = None
    for attempt in range(max(1, retries)):
        try:
            return fn(), None
        except Exception as exc:  # noqa: BLE001
            last_err = str(exc)
            if attempt < retries - 1:
                delay = backoff_base ** attempt
                logger.warning(
                    "[%s] attempt %d/%d failed — retrying in %.1fs: %s",
                    label, attempt + 1, retries, delay, exc,
                )
                time.sleep(delay)
            else:
                logger.error("[%s] all %d attempts failed: %s", label, retries, exc)
    return None, last_err


def _to_dict(obj: Any) -> Dict[str, Any]:
    """Convert object to dict with DEEP serialization"""
    
    # Already a dict
    if isinstance(obj, dict):
        return obj
    
    # Has to_dict method
    if hasattr(obj, "to_dict") and callable(getattr(obj, "to_dict")):
        try:
            result = obj.to_dict()
            if isinstance(result, dict):
                return result
        except Exception as e:
            logger.warning(f"to_dict() failed: {e}")
    
    # Dataclass or object with __dict__
    if hasattr(obj, "__dict__"):
        result = {}
        for key, value in obj.__dict__.items():
            # Skip private attrs
            if key.startswith('_'):
                continue
            
            # ✅ RECURSIVE: Handle lists of dataclasses
            if isinstance(value, list):
                result[key] = []
                for item in value:
                    if hasattr(item, 'to_dict'):
                        result[key].append(item.to_dict())
                    elif isinstance(item, dict):
                        result[key].append(item)
                    elif hasattr(item, '__dict__'):
                        result[key].append(_to_dict(item))  # ✅ Recursive
                    else:
                        result[key].append(item)
            
            # ✅ RECURSIVE: Handle nested dataclasses
            elif hasattr(value, 'to_dict'):
                result[key] = value.to_dict()
            elif hasattr(value, '__dict__'):
                result[key] = _to_dict(value)  # ✅ Recursive
            else:
                result[key] = value
        
        return result
    
    # Fallback
    return {}
def _ensure_dir(path: str) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


# ──────────────────────────────────────────────────────────────────────────────
# BACKEND HEALTH-CHECK GATE
# ──────────────────────────────────────────────────────────────────────────────

def _check_vector_db_health(vector_db: Any) -> bool:
    """Returns True if Qdrant is reachable and the collection is usable."""
    try:
        result: Dict[str, Any] = vector_db.health_check()
        if not result.get("healthy", False):
            failed = {k: v for k, v in result.get("checks", {}).items() if "FAIL" in str(v)}
            logger.error("Qdrant health check FAILED: %s", failed)
            return False
        return True
    except Exception as exc:
        logger.error("Qdrant health check raised: %s", exc)
        return False


def _check_graph_db_health() -> bool:
    """Returns True if Neo4j is reachable."""
    if _graph_mod is None:
        return False
    try:
        return bool(_graph_mod.check_connection())
    except Exception as exc:
        logger.error("Graph DB health check raised: %s", exc)
        return False


# ──────────────────────────────────────────────────────────────────────────────
# PHASE RUNNERS  (each returns a PhaseResult)
# ──────────────────────────────────────────────────────────────────────────────

# ── Phase 1: Parse ────────────────────────────────────────────────────────────

def _phase_parse(
    project_path: str,
    cfg: IngestionConfig,
    result: ProjectIngestionResult,
) -> Tuple[PhaseResult, Dict[str, Any]]:
    t0 = time.time()
    errors: List[str] = []
    parsed: Dict[str, Any] = {}

    # 1a — Java
    if JAVA_PARSER_AVAILABLE:
        try:
            java_parser = UnifiedJavaParser(cfg.java_config)
            java_analysis = java_parser.analyze_project(project_path)
            parsed["java"] = java_analysis

            stats = java_analysis.get("statistics", {})
            result.java_files = stats.get("files_processed", 0)

            classes = java_analysis.get("classes", [])
            result.java_classes = len(classes)
            for cls in classes:
                cd = _to_dict(cls)
                result.java_methods += len(cd.get("methods", []))
                result.java_endpoints += len(cd.get("endpoints", []))
                result.java_http_calls += len(cd.get("http_calls", []))
                result.java_batch_ops += len(cd.get("batch_operations", []))
                method_calls = cd.get('method_calls', [])
                result.java_method_calls += len(method_calls)
                batch_jobs = cd.get('batch_jobs', [])
                result.java_batch_jobs += len(batch_jobs)
                result.java_mq += len(cd.get("message_queues", []))

            result.java_code_smells = len(java_analysis.get("code_smells", []))
            result.java_security_issues = len(java_analysis.get("security_issues", []))
            result.java_design_patterns = len(java_analysis.get("design_patterns", []))

            quality = java_analysis.get("quality_metrics")
            if quality:
                result.quality_grade = getattr(quality, "overall_grade", None)
                result.maintainability_index = getattr(quality, "maintainability_index", 0.0)
                result.technical_debt_ratio = getattr(quality, "technical_debt_ratio", 0.0)

            arch = java_analysis.get("architecture")
            if arch:
                result.architecture_type = getattr(arch, "architecture_type", None)
                result.architecture_confidence = getattr(arch, "confidence", 0.0)

            logger.info("[Parse] Java: %d files, %d classes, %d methods",
                        result.java_files, result.java_classes, result.java_methods)
        except Exception as exc:
            errors.append(f"Java parse failed: {exc}")
            logger.error("[Parse] Java error: %s", exc, exc_info=True)

    # 1b — Logs
    if LOG_PARSER_AVAILABLE:
        try:
            log_analyzer = LogAnalyzer()
            log_files = list(Path(project_path).rglob("*.log"))[: cfg.max_log_files]
            log_analyses: List[Any] = []
            for lf in log_files:
                try:
                    la = log_analyzer.analyze_file(str(lf))
                    log_analyses.append(la)
                    result.log_files += 1
                    result.log_errors += getattr(la, "error_count", 0)
                    result.log_warnings += getattr(la, "warning_count", 0)
                    result.log_error_patterns += len(getattr(la, "error_patterns", []))
                except Exception as le:
                    errors.append(f"Log parse failed ({lf.name}): {le}")
            parsed["logs"] = log_analyses
            logger.info("[Parse] Logs: %d files, %d errors", result.log_files, result.log_errors)
        except Exception as exc:
            errors.append(f"Log parser init failed: {exc}")
            logger.error("[Parse] Log error: %s", exc)

    # 1c — Documentation
    if DOC_PARSER_AVAILABLE:
        try:
            doc_parser = DocumentationParser(cfg.doc_config)
            doc_files = doc_parser.parse_project(project_path)
            parsed["docs"] = doc_files[: cfg.max_doc_files]

            for doc in doc_files:
                result.doc_files += 1
                result.doc_words += getattr(doc, "word_count", 0)
                result.doc_pages += getattr(doc, "page_count", 0)
                result.doc_code_blocks += len(getattr(doc, "code_blocks", []))
                if getattr(doc, "is_readme", False):
                    result.doc_readme_count += 1

                dt = getattr(doc, "doc_type", None)
                type_val = dt.value if hasattr(dt, "value") else str(dt)
                result.doc_by_type[type_val] = result.doc_by_type.get(type_val, 0) + 1

            logger.info("[Parse] Docs: %d files, %d words", result.doc_files, result.doc_words)
        except Exception as exc:
            errors.append(f"Doc parse failed: {exc}")
            logger.error("[Parse] Doc error: %s", exc, exc_info=True)

    # 1d — SQL
    if SQL_PARSER_AVAILABLE:
        try:
            sql_parser = SQLParser(cfg.sql_config)
            sql_files = sql_parser.parse_project(project_path)
            parsed["sql"] = sql_files[: cfg.max_sql_files]

            for sf in sql_files:
                result.sql_files += 1
                result.sql_tables += len(getattr(sf, "tables", []))
                result.sql_procedures += len(getattr(sf, "procedures", []))
                result.sql_anti_patterns += len(getattr(sf, "anti_patterns", []))

            logger.info("[Parse] SQL: %d files, %d tables", result.sql_files, result.sql_tables)
        except Exception as exc:
            errors.append(f"SQL parse failed: {exc}")
            logger.error("[Parse] SQL error: %s", exc)

    # 1e — Configuration
    if CONFIG_PARSER_AVAILABLE:
        try:
            config_parser_inst = ConfigParser(ConfigParserConfig())
            config_files = config_parser_inst.parse_project(project_path)
            parsed["config"] = config_files[: cfg.max_config_files]

            for cf in config_files:
                result.config_files += 1
                secrets = getattr(cf, "secrets", [])
                result.config_secrets += len(secrets)
                result.config_hardcoded += sum(
                    1 for s in secrets
                    if (isinstance(s, dict) and s.get("is_hardcoded")) or
                       getattr(s, "is_hardcoded", False)
                )

            if result.config_hardcoded:
                logger.warning(
                    "[Parse] ⚠ %d hardcoded secrets found in %d config files!",
                    result.config_hardcoded, result.config_files,
                )
        except Exception as exc:
            errors.append(f"Config parse failed: {exc}")
            logger.error("[Parse] Config error: %s", exc)

    return PhaseResult(
        phase="parse",
        success=not errors,
        duration_s=time.time() - t0,
        items_processed=(
            result.java_classes + result.log_files +
            result.doc_files + result.sql_files + result.config_files
        ),
        errors=errors,
        detail={"parsed_keys": list(parsed.keys())},
    ), parsed  # type: ignore[return-value]  — caller expects (PhaseResult, parsed_dict)


# ── Phase 2: Vector DB ────────────────────────────────────────────────────────


def _phase_vector_db(
    vector_db: Any,
    project_name: str,
    parsed: Dict[str, Any],
    result: ProjectIngestionResult,
    cfg: IngestionConfig,
) -> PhaseResult:
    """Index parsed data into Qdrant vector database."""
    t0 = time.time()
    errors: List[str] = []
    indexed = 0

    # ✅ ADD: Null check
    if vector_db is None:
        logger.warning("[VectorDB] Client not initialized — skipping phase")
        return PhaseResult(
            phase="vector_db",
            success=False,
            duration_s=0.0,
            errors=["Vector DB client is None"],
        )

    # Health check
    if not _check_vector_db_health(vector_db):
        return PhaseResult(
            phase="vector_db",
            success=False,
            duration_s=time.time() - t0,
            errors=["Qdrant health check failed — phase aborted."],
        )

    # Ensure collection exists (idempotent)
    try:
        logger.info("[VectorDB] Ensuring collection exists...")
        vector_db.create_collection(recreate=False)
        logger.info("[VectorDB] ✅ Collection ready")
    except Exception as exc:
        error_msg = f"Collection create failed: {exc}"
        errors.append(error_msg)
        logger.error(f"[VectorDB] {error_msg}")
        return PhaseResult(
            phase="vector_db",
            success=False,
            duration_s=time.time() - t0,
            errors=errors,
        )

    # ✅ OPTIMIZATION: Collect all items to batch together
    all_items_to_index = []
    
    # 2a — Java classes
    java_analysis = parsed.get("java", {})
    java_classes = java_analysis.get("classes", [])
    if java_classes:
        for cls in java_classes:
            all_items_to_index.append({
                'type': 'java_class',
                'data': _to_dict(cls),
            })
    
    # 2b — Log analyses
    for la in parsed.get("logs", []):
        all_items_to_index.append({
            'type': 'log',
            'data': _to_dict(la),
        })
    
    # 2c — Documentation
    for doc in parsed.get("docs", []):
        all_items_to_index.append({
            'type': 'doc',
            'data': _to_dict(doc),
        })
    
    # 2d — SQL
    for sf in parsed.get("sql", []):
        try:
            sf_dict = _to_dict(sf)
            
            # ✅ Flatten tables (List[Dict] → List[str])
            if 'tables' in sf_dict and sf_dict['tables']:
                sf_dict['tables'] = [
                    t.get('name', str(t)) if isinstance(t, dict) else str(t)
                    for t in sf_dict['tables']
                ]
            
            # ✅ Flatten procedures
            if 'procedures' in sf_dict and sf_dict['procedures']:
                sf_dict['procedures'] = [
                    p.get('name', str(p)) if isinstance(p, dict) else str(p)
                    for p in sf_dict['procedures']
                ]
            
            # ✅ Flatten anti_patterns
            if 'anti_patterns' in sf_dict and sf_dict['anti_patterns']:
                sf_dict['anti_patterns'] = [
                    f"{ap.get('type', 'Unknown')}: {ap.get('description', '')}"
                    if isinstance(ap, dict) else str(ap)
                    for ap in sf_dict['anti_patterns']
                ]
            
            _, err = _with_retry(
                lambda: vector_db.add_sql_file(sf_dict, project_name),  # ✅ Use flattened
                retries=cfg.phase_retries,
                backoff_base=cfg.retry_backoff_base,
                label="VectorDB/SQL",
            )
            if err:
                errors.append(f"SQL index: {err}")
            else:
                indexed += 1
                
        except Exception as exc:
            errors.append(f"SQL processing error: {exc}")
            logger.error(f"[VectorDB] SQL error: {exc}", exc_info=True)

    
    # 2e — Configuration
    if hasattr(vector_db, "add_configuration_file"):
        for cf in parsed.get("config", []):
            all_items_to_index.append({
                'type': 'config',
                'data': _to_dict(cf),
            })
    
    # ✅ OPTIMIZATION: Batch index all at once
    if all_items_to_index:
        logger.info(f"[VectorDB] Batching {len(all_items_to_index)} items...")
        
        # Check if vector_db has a universal batch method
        if hasattr(vector_db, "add_items_batch"):
            # Use universal batch method (if exists)
            _, err = _with_retry(
                lambda: vector_db.add_items_batch(
                    all_items_to_index,
                    project=project_name,
                    show_progress=True,
                ),
                retries=cfg.phase_retries,
                backoff_base=cfg.retry_backoff_base,
                label="VectorDB/Batch",
            )
            if err:
                errors.append(f"Batch index: {err}")
            else:
                indexed = len(all_items_to_index)
        else:
            # Fall back to type-specific batching
            # Group by type
            by_type = {}
            for item in all_items_to_index:
                item_type = item['type']
                if item_type not in by_type:
                    by_type[item_type] = []
                by_type[item_type].append(item['data'])
            
            # Index each type as a batch
            for item_type, items in by_type.items():
                if item_type == 'java_class' and len(items) > 0:
                    _, err = _with_retry(
                        lambda: vector_db.add_java_classes_batch(
                            items,
                            project=project_name,
                            show_progress=True,
                        ),
                        retries=cfg.phase_retries,
                        backoff_base=cfg.retry_backoff_base,
                        label="VectorDB/Java",
                    )
                    if not err:
                        indexed += len(items)
                    else:
                        errors.append(f"Java batch: {err}")
                
                elif item_type == 'doc' and len(items) > 0:
                    # Batch docs if method exists
                    if hasattr(vector_db, 'add_documentation_batch'):
                        _, err = _with_retry(
                            lambda: vector_db.add_documentation_batch(
                                items, project=project_name
                            ),
                            retries=cfg.phase_retries,
                            backoff_base=cfg.retry_backoff_base,
                            label="VectorDB/Docs",
                        )
                        if not err:
                            indexed += len(items)
                        else:
                            errors.append(f"Docs batch: {err}")
                    else:
                        # Fall back to individual
                        for item in items:
                            _, err = _with_retry(
                                lambda i=item: vector_db.add_documentation_file(i, project_name),
                                retries=cfg.phase_retries,
                                backoff_base=cfg.retry_backoff_base,
                                label="VectorDB/Doc",
                            )
                            if not err:
                                indexed += 1
                
                # Similar for other types...
                elif item_type in ['log', 'sql', 'config']:
                    # Individual for now (can add batch methods later)
                    method_map = {
                        'log': 'add_log_analysis',
                        'sql': 'add_sql_file',
                        'config': 'add_configuration_file'
                    }
                    method_name = method_map.get(item_type)
                    if hasattr(vector_db, method_name):
                        for item in items:
                            _, err = _with_retry(
                                lambda i=item, m=method_name: getattr(vector_db, m)(i, project_name),
                                retries=cfg.phase_retries,
                                backoff_base=cfg.retry_backoff_base,
                                label=f"VectorDB/{item_type}",
                            )
                            if not err:
                                indexed += 1

    result.vector_indexed = indexed
    logger.info("[VectorDB] Indexed %d items for project '%s' in %.2fs", 
                indexed, project_name, time.time() - t0)

    return PhaseResult(
        phase="vector_db",
        success=len(errors) == 0,
        duration_s=time.time() - t0,
        items_processed=indexed,
        errors=errors,
    )



# ── Phase 3: Graph DB ─────────────────────────────────────────────────────────

def _phase_graph_db(
    project_name: str,
    parsed: Dict[str, Any],
    result: ProjectIngestionResult,
    cfg: IngestionConfig,
) -> PhaseResult:
    t0 = time.time()
    errors: List[str] = []
    nodes = 0

    if not _check_graph_db_health():
        return PhaseResult(
            phase="graph_db",
            success=False,
            duration_s=time.time() - t0,
            errors=["Graph DB health check failed — phase aborted."],
        )
    logger.info("[Graph] Creating Project node for '%s'...", project_name)
    
    if hasattr(_graph_mod, "ensure_all_projects_exist"):
        _graph_mod.ensure_all_projects_exist([project_name])
    else:
        # Fallback: Create manually
        try:
            from clients.graph_service import driver
            from datetime import datetime
            
            with driver.session() as session:
                session.run("""
                    MERGE (p:Project {id: $proj_id})
                    ON CREATE SET
                        p.name = $proj_name,
                        p.created_at = $created_at
                    ON MATCH SET
                        p.updated_at = $updated_at
                """, {
                    "proj_id": f"project::{project_name}",
                    "proj_name": project_name,
                    "created_at": datetime.now().isoformat(),
                    "updated_at": datetime.now().isoformat()
                })
            logger.info("[Graph] ✅ Project node created")
        except Exception as e:
            logger.error("[Graph] Failed to create Project node: %s", e)
    

    # ── Java classes ──────────────────────────────────────────────────────────
    if hasattr(_graph_mod, "ingest_java_class_with_integrations"):
        java_classes = parsed.get("java", {}).get("classes", [])
        java_classes = java_classes[: cfg.max_graph_classes]
        logger.info("[Graph] Ingesting %d Java classes to Neo4j...", len(java_classes))
        for cls in java_classes:
            cls_dict = _to_dict(cls)
            _, err = _with_retry(
                lambda c=cls_dict: _graph_mod.ingest_java_class_with_integrations(c, project_name),
                retries=cfg.phase_retries,
                backoff_base=cfg.retry_backoff_base,
                label="Graph/Java",
            )
            if err:
                errors.append(f"Java node: {err}")
            else:
                nodes += 1
        logger.info("[Graph] ✅ Ingested %d Java class nodes", nodes)

    # ── Documentation ─────────────────────────────────────────────────────────
    if hasattr(_graph_mod, "ingest_documentation_file"):
        doc_files = parsed.get("docs", [])
        logger.info("[Graph] Ingesting %d doc files to Neo4j...", len(doc_files))
        doc_nodes = 0
        for doc in doc_files:
            _, err = _with_retry(
                lambda d=doc: _graph_mod.ingest_documentation_file(d, project_name),
                retries=cfg.phase_retries,
                backoff_base=cfg.retry_backoff_base,
                label="Graph/Doc",
            )
            if err:
                errors.append(f"Doc node: {err}")
            else:
                nodes += 1
                doc_nodes += 1
        logger.info("[Graph] ✅ Ingested %d Documentation nodes", doc_nodes)

    # ── Log analysis ──────────────────────────────────────────────────────────
    if hasattr(_graph_mod, "ingest_log_analysis"):
        log_analyses = parsed.get("logs", [])
        logger.info("[Graph] Ingesting %d log analyses to Neo4j...", len(log_analyses))
        log_nodes = 0
        for la in log_analyses:
            _, err = _with_retry(
                lambda l=la: _graph_mod.ingest_log_analysis(l, project_name),
                retries=cfg.phase_retries,
                backoff_base=cfg.retry_backoff_base,
                label="Graph/Log",
            )
            if err:
                errors.append(f"Log node: {err}")
            else:
                nodes += 1
                log_nodes += 1
        logger.info("[Graph] ✅ Ingested %d log analyses (ErrorPattern nodes)", log_nodes)

    # ── SQL ───────────────────────────────────────────────────────────────────
    if hasattr(_graph_mod, "ingest_sql_file"):
        sql_files = parsed.get("sql", [])
        logger.info("[Graph] Ingesting %d SQL files to Neo4j...", len(sql_files))
        for sf in sql_files:
            sf_dict = _to_dict(sf)
            _, err = _with_retry(
                lambda s=sf_dict: _graph_mod.ingest_sql_file(s, project_name),
                retries=cfg.phase_retries,
                backoff_base=cfg.retry_backoff_base,
                label="Graph/SQL",
            )
            if err:
                errors.append(f"SQL node: {err}")
                logger.error("[Graph] Failed to ingest SQL file: %s", err)
            else:
                nodes += 1
                logger.info("[Graph] ✅ Ingested SQL file with %d tables",
                            len(sf_dict.get("tables", [])))

    # ── Config / Secrets ──────────────────────────────────────────────────────
    if hasattr(_graph_mod, "ingest_configuration_file"):
        config_files = parsed.get("config", [])
        logger.info("[Graph] Ingesting %d config files to Neo4j...", len(config_files))
        for cf in config_files:
            cf_dict = _to_dict(cf)
            _, err = _with_retry(
                lambda c=cf_dict: _graph_mod.ingest_configuration_file(c, project_name),
                retries=cfg.phase_retries,
                backoff_base=cfg.retry_backoff_base,
                label="Graph/Config",
            )
            if err:
                errors.append(f"Config node: {err}")
                logger.error("[Graph] Failed to ingest config file: %s", err)
            else:
                nodes += 1
                logger.info("[Graph] ✅ Ingested config file with %d secrets",
                            len(cf_dict.get("secrets", [])))

    result.graph_nodes = nodes
    from clients.graph_service import get_database_stats
    db_stats = get_database_stats()
    result.graph_relationships = db_stats.get("total_relationships", 0)

    logger.info("[Graph] Created %d nodes for project '%s'", nodes, project_name)

    return PhaseResult(
        phase="graph_db",
        success=len(errors) == 0,
        duration_s=time.time() - t0,
        items_processed=nodes,
        errors=errors,
    )


# ── Phase 4: Correlate ────────────────────────────────────────────────────────

def _run_graph_correlations(project_name: str) -> List[str]:
    """Run all Graph DB correlations; returns list of error strings."""
    errors: List[str] = []
    if _graph_mod is None:
        return errors
    try:
        _graph_mod.run_all_correlations(project_name)
    except Exception as exc:
        errors.append(f"Graph run_all_correlations: {exc}")
    return errors


def _phase_correlate(
    vector_db: Optional[Any],
    project_name: str,
    result: ProjectIngestionResult,
    cfg: IngestionConfig,
) -> PhaseResult:
    """
    ENTERPRISE correlation with dual-engine approach.
    Runs BOTH Qdrant and Neo4j correlations and aggregates results.
    """
    t0 = time.time()
    errors: List[str] = []
    
    # ✅ ADD: Wait for Neo4j transactions to settle
    if cfg.enable_graph_db and GRAPH_AVAILABLE:
        logger.info("[Correlate] Waiting for Neo4j transactions to commit...")
        time.sleep(2.0)  # 2 second settling time
        
        # Verify data is present
        try:
            from clients.graph_service import get_database_stats
            stats = get_database_stats()
            if stats.get('total_nodes', 0) == 0:
                logger.warning("[Correlate] No nodes in Neo4j yet - delaying...")
                time.sleep(5.0)  # Additional wait
        except Exception as e:
            logger.warning(f"[Correlate] Stats check failed: {e}")
    
    # Initialize counters
    qdrant_correlations = {
        'doc_code': 0,
        'log_code': 0,
        'sql_entity': 0,
        'secret_code': 0,
    }
    
    neo4j_correlations = {
        'doc_code': 0,
        'log_code': 0,
        'sql_entity': 0,
        'secret_code': 0,
    }

    # ── Vector DB correlations ─────────────────────────────────────────────
    if vector_db is not None and cfg.enable_vector_db:
        logger.info("[Correlate] Running Qdrant correlations for '%s'...", project_name)
        
        if hasattr(vector_db, "run_all_correlations"):
            # Try to get detailed results from run_all_correlations
            def _run_qdrant_correlations():
                return vector_db.run_all_correlations(project_name)
            
            qdrant_results, err = _with_retry(
                _run_qdrant_correlations,
                retries=cfg.phase_retries,
                backoff_base=cfg.retry_backoff_base,
                label="Correlate/Vector",
            )
            
            if err:
                errors.append(f"Vector correlate: {err}")
            elif qdrant_results and isinstance(qdrant_results, dict):
                # ✅ FIX: Convert None to 0 using or operator
                qdrant_correlations['doc_code'] = qdrant_results.get('doc_code') or 0
                qdrant_correlations['log_code'] = qdrant_results.get('log_code') or 0
                qdrant_correlations['sql_entity'] = qdrant_results.get('sql_entity') or 0
                qdrant_correlations['secret_code'] = qdrant_results.get('secret_code') or 0
                
                logger.info("[Correlate] Qdrant results: doc=%d, log=%d, sql=%d, secret=%d",
                           qdrant_correlations['doc_code'],
                           qdrant_correlations['log_code'],
                           qdrant_correlations['sql_entity'],
                           qdrant_correlations['secret_code'])
        else:
            # Fall back to individual correlation methods available in v4.x
            correlation_methods = [
                ("correlate_docs_with_code", "doc_code"),
                ("correlate_logs_with_code", "log_code"),
                ("correlate_sql_with_code", "sql_entity"),
                ("correlate_secrets_with_code", "secret_code"),
            ]
            
            for method_name, correlation_key in correlation_methods:
                if hasattr(vector_db, method_name):
                    def _run_method(m=method_name):
                        return getattr(vector_db, m)(project_name)
                    
                    count, err = _with_retry(
                        _run_method,
                        retries=cfg.phase_retries,
                        backoff_base=cfg.retry_backoff_base,
                        label=f"Correlate/Vector/{method_name}",
                    )
                    
                    if err:
                        errors.append(f"{method_name}: {err}")
                    elif count is not None and isinstance(count, int):
                        qdrant_correlations[correlation_key] = count
                        logger.debug(f"[Correlate] {method_name}: {count} links")

    # ── Graph DB correlations ──────────────────────────────────────────────
    if GRAPH_AVAILABLE and cfg.enable_graph_db and _graph_mod:
        logger.info("[Correlate] Running Neo4j correlations for '%s'...", project_name)
        
        try:
            # Call run_all_correlations (NOT async anymore after your fix)
            if hasattr(_graph_mod, "run_all_correlations"):
                graph_results = _graph_mod.run_all_correlations(project_name)
                
                if graph_results and isinstance(graph_results, dict):
                    # ✅ FIX: Convert None to 0 using or operator
                    neo4j_correlations['doc_code'] = graph_results.get('doc_code') or 0
                    neo4j_correlations['log_code'] = graph_results.get('log_code') or 0
                    neo4j_correlations['sql_entity'] = graph_results.get('sql_entity') or 0
                    neo4j_correlations['secret_code'] = graph_results.get('secret_code') or 0
                    
                    logger.info("[Correlate] Neo4j results: doc=%d, log=%d, sql=%d, secret=%d",
                               neo4j_correlations['doc_code'],
                               neo4j_correlations['log_code'],
                               neo4j_correlations['sql_entity'],
                               neo4j_correlations['secret_code'])
        except Exception as exc:
            errors.append(f"Graph correlations: {exc}")
            logger.error("[Correlate] Neo4j error: %s", exc)

    # ── AGGREGATE RESULTS (Best of Both Engines) ───────────────────────────
    # Use MAX of both engines to get the best coverage
    result.doc_code_links = max(qdrant_correlations['doc_code'], neo4j_correlations['doc_code'])
    result.log_code_links = max(qdrant_correlations['log_code'], neo4j_correlations['log_code'])
    result.sql_entity_links = max(qdrant_correlations['sql_entity'], neo4j_correlations['sql_entity'])
    result.secret_code_links = max(qdrant_correlations['secret_code'], neo4j_correlations['secret_code'])
    
    result.total_correlations = (
        result.doc_code_links +
        result.log_code_links +
        result.sql_entity_links +
        result.secret_code_links
    )
    
    # ── LOG DETAILED BREAKDOWN ──────────────────────────────────────────────
    logger.info("[Correlate] ═══════════════════════════════════════════════")
    logger.info("[Correlate] CORRELATION RESULTS for '%s'", project_name)
    logger.info("[Correlate] ═══════════════════════════════════════════════")
    logger.info("[Correlate] Doc↔Code:    Qdrant=%d, Neo4j=%d, Final=%d",
                qdrant_correlations['doc_code'],
                neo4j_correlations['doc_code'],
                result.doc_code_links)
    logger.info("[Correlate] Log↔Code:    Qdrant=%d, Neo4j=%d, Final=%d",
                qdrant_correlations['log_code'],
                neo4j_correlations['log_code'],
                result.log_code_links)
    logger.info("[Correlate] SQL↔Entity:  Qdrant=%d, Neo4j=%d, Final=%d",
                qdrant_correlations['sql_entity'],
                neo4j_correlations['sql_entity'],
                result.sql_entity_links)
    logger.info("[Correlate] Secret↔Code: Qdrant=%d, Neo4j=%d, Final=%d",
                qdrant_correlations['secret_code'],
                neo4j_correlations['secret_code'],
                result.secret_code_links)
    logger.info("[Correlate] ─────────────────────────────────────────────────")
    logger.info("[Correlate] TOTAL: %d correlations (Qdrant: %d, Neo4j: %d)",
                result.total_correlations,
                sum(qdrant_correlations.values()),
                sum(neo4j_correlations.values()))
    logger.info("[Correlate] ═══════════════════════════════════════════════")

    return PhaseResult(
        phase="correlate",
        success=len(errors) == 0,
        duration_s=time.time() - t0,
        items_processed=result.total_correlations,
        errors=errors,
        detail={
            'qdrant': qdrant_correlations,
            'neo4j': neo4j_correlations,
            'combined': {
                'doc_code': result.doc_code_links,
                'log_code': result.log_code_links,
                'sql_entity': result.sql_entity_links,
                'secret_code': result.secret_code_links,
                'total': result.total_correlations,
            }
        }
    )

# ── Phase 5: Post-analysis (Qdrant v4.3 advanced queries) ────────────────────

def _phase_post_analysis(
    vector_db: Any,
    project_name: str,
    export_dir: str,
) -> PhaseResult:
    """
    Leverage the NEW v4.3 search methods to produce actionable insights.
    Findings are written to the export directory as JSON.
    """
    t0 = time.time()
    errors: List[str] = []
    findings: Dict[str, Any] = {"project": project_name, "generated_at": datetime.now().isoformat()}

    _ensure_dir(export_dir)
    out_path = Path(export_dir) / f"{project_name}_post_analysis.json"

    method_map: Dict[str, Tuple[str, Dict[str, Any]]] = {
        "search_by_complexity": ("complex_classes", {"min_complexity": 10, "project": project_name}),
        "search_untested_code": ("untested_code", {"project": project_name, "min_coverage": 0.5}),
        "search_undocumented_classes": ("undocumented_classes", {"project": project_name}),
        "search_unmapped_entities": ("unmapped_entities", {"project": project_name}),
        "find_hardcoded_secrets": ("hardcoded_secrets", {"project": project_name}),
    }

    for method, (key, kwargs) in method_map.items():
        if hasattr(vector_db, method):
            try:
                raw = getattr(vector_db, method)(**kwargs)
                # Normalise: scroll returns (points, offset), others return lists
                if isinstance(raw, tuple):
                    items = raw[0]
                    findings[key] = [getattr(p, "payload", {}) for p in items]
                else:
                    findings[key] = raw if isinstance(raw, list) else []
                logger.info("[PostAnalysis] %s → %d results", key, len(findings[key]))
            except Exception as exc:
                errors.append(f"{method}: {exc}")
                findings[key] = []

    # Annotation search examples
    if hasattr(vector_db, "search_by_annotation"):
        for ann in ["@Transactional", "@Async", "@Secured", "@PreAuthorize"]:
            try:
                hits = vector_db.search_by_annotation(ann, project=project_name)
                findings.setdefault("annotations", {})[ann] = hits
            except Exception as exc:
                errors.append(f"search_by_annotation({ann}): {exc}")

    # Pattern search examples
    if hasattr(vector_db, "search_by_pattern"):
        for pattern in ["Singleton", "Factory", "Repository"]:
            try:
                hits = vector_db.search_by_pattern(pattern, project=project_name)
                findings.setdefault("design_patterns", {})[pattern] = [
                    {"id": str(pid), "name": pl.get("name"), "score": sc}
                    for pid, pl, sc in hits
                ]
            except Exception as exc:
                errors.append(f"search_by_pattern({pattern}): {exc}")

    try:
        with open(out_path, "w") as fh:
            json.dump(findings, fh, indent=2, default=str)
        logger.info("[PostAnalysis] Report written → %s", out_path)
    except Exception as exc:
        errors.append(f"Write report: {exc}")

    return PhaseResult(
        phase="post_analysis",
        success=len(errors) == 0,
        duration_s=time.time() - t0,
        items_processed=len(findings),
        errors=errors,
        detail={"report_path": str(out_path)},
    )


# ── Phase 6: Export ───────────────────────────────────────────────────────────

def _phase_export(
    vector_db: Any,
    project_name: str,
    export_dir: str,
    cfg: IngestionConfig,
) -> PhaseResult:
    t0 = time.time()
    errors: List[str] = []
    _ensure_dir(export_dir)
    items = 0

    if hasattr(vector_db, "export_to_json"):
        json_path = str(Path(export_dir) / f"{project_name}_export.json")
        _, err = _with_retry(
            lambda: vector_db.export_to_json(project_name, json_path),
            retries=cfg.phase_retries,
            backoff_base=cfg.retry_backoff_base,
            label="Export/JSON",
        )
        if err:
            errors.append(f"JSON export: {err}")
        else:
            items += 1
            logger.info("[Export] JSON → %s", json_path)

    if hasattr(vector_db, "export_to_csv"):
        csv_path = str(Path(export_dir) / f"{project_name}_metrics.csv")
        _, err = _with_retry(
            lambda: vector_db.export_to_csv(project_name, csv_path),
            retries=cfg.phase_retries,
            backoff_base=cfg.retry_backoff_base,
            label="Export/CSV",
        )
        if err:
            errors.append(f"CSV export: {err}")
        else:
            items += 1
            logger.info("[Export] CSV → %s", csv_path)

    return PhaseResult(
        phase="export",
        success=len(errors) == 0,
        duration_s=time.time() - t0,
        items_processed=items,
        errors=errors,
    )


# ──────────────────────────────────────────────────────────────────────────────
# PROJECT INGESTION ORCHESTRATOR
# ──────────────────────────────────────────────────────────────────────────────

def ingest_project(
    project_path: str,
    cfg: Optional[IngestionConfig] = None,
) -> ProjectIngestionResult:
    """
    End-to-end ingestion for a single project.

    Phases run sequentially; a phase failure never aborts later phases —
    the system degrades gracefully and records all errors in the result.

    Args:
        project_path: Absolute or relative path to the project root.
        cfg: Optional config override; uses module-level default if omitted.

    Returns:
        :class:`ProjectIngestionResult` with full metrics and phase outcomes.
    """
    cfg = cfg or _default_cfg
    project_path_obj = Path(project_path).resolve()
    project_name = project_path_obj.name

    result = ProjectIngestionResult(
        project_name=project_name,
        project_path=str(project_path_obj),
    )

    sep = "=" * 72
    logger.info(sep)
    logger.info("INGEST PROJECT v5.0: %s", project_name)
    logger.info("  path     : %s", project_path_obj)
    logger.info("  dry_run  : %s", cfg.dry_run)
    logger.info(sep)

    # ── Initialise backends ───────────────────────────────────────────────────
    vector_db: Optional[Any] = None
    if cfg.enable_vector_db and QDRANT_AVAILABLE:
        vector_db = get_ultimate_qdrant_client()

    # ── Phase 0: Pre-flight ───────────────────────────────────────────────────
    if not project_path_obj.exists():
        result.phases.append(PhaseResult(
            phase="preflight",
            success=False,
            duration_s=0.0,
            errors=[f"Project path does not exist: {project_path_obj}"],
        ))
        result.end_time = datetime.now()
        return result

    # ── Phase 1: Parse ────────────────────────────────────────────────────────
    phase_result, parsed = _phase_parse(str(project_path_obj), cfg, result)  # type: ignore[misc]
    result.phases.append(phase_result)

    if cfg.dry_run:
        logger.info("[DRY RUN] Stopping after parse phase.")
        result.end_time = datetime.now()
        result.log_summary()
        return result

    # ── Phase 2: Vector DB ────────────────────────────────────────────────────
    logger.info("[Pipeline] Vector DB phase: enable=%s, client=%s", 
                cfg.enable_vector_db, vector_db is not None)

    if cfg.enable_vector_db:
        if vector_db is None:
            logger.error("[VectorDB] ❌ Enabled but client is None — check Qdrant initialization")
            result.phases.append(PhaseResult(
                phase="vector_db",
                success=False,
                duration_s=0.0,
                errors=["Vector DB enabled but client failed to initialize"],
            ))
        else:
            logger.info("[VectorDB] Starting indexing for %s...", project_name)
            result.phases.append(
                _phase_vector_db(vector_db, project_name, parsed, result, cfg)
            )
    else:
        logger.info("[VectorDB] Skipped (disabled in config).")

    # ── Phase 3: Graph DB ─────────────────────────────────────────────────────
    if cfg.enable_graph_db and GRAPH_AVAILABLE:
        result.phases.append(
            _phase_graph_db(project_name, parsed, result, cfg)
        )
    else:
        logger.info("[Graph] Skipped (disabled or unavailable).")

    # ── Phase 4: Correlate ────────────────────────────────────────────────────
    if cfg.enable_correlation and (
        (cfg.enable_vector_db and vector_db is not None) or
        (cfg.enable_graph_db and GRAPH_AVAILABLE)
    ):
        result.phases.append(
            _phase_correlate(vector_db, project_name, result, cfg)
        )
    else:
        logger.info("[Correlate] Skipped.")

    # ── Phase 5: Post-analysis ────────────────────────────────────────────────
    if cfg.enable_post_analysis and vector_db is not None:
        result.phases.append(
            _phase_post_analysis(vector_db, project_name, cfg.export_dir)
        )
    else:
        logger.info("[PostAnalysis] Skipped.")

    # ── Phase 6: Export ───────────────────────────────────────────────────────
    if cfg.enable_export and vector_db is not None:
        result.phases.append(
            _phase_export(vector_db, project_name, cfg.export_dir, cfg)
        )
    else:
        logger.info("[Export] Skipped.")

    result.end_time = datetime.now()
    result.log_summary()
    return result


# ──────────────────────────────────────────────────────────────────────────────
# BATCH INGESTION
# ──────────────────────────────────────────────────────────────────────────────

def ingest_all_projects(
    cfg: Optional[IngestionConfig] = None,
) -> BatchIngestionResult:
    """
    Discover and ingest every subdirectory under ``cfg.projects_dir``.

    Supports optional parallel execution via ``cfg.parallel_projects``.

    Returns:
        :class:`BatchIngestionResult` with per-project results and totals.
    """
    cfg = cfg or _default_cfg
    batch = BatchIngestionResult()

    projects_path = Path(cfg.projects_dir)
    if not projects_path.exists():
        projects_path.mkdir(parents=True, exist_ok=True)
        logger.info("Created projects directory: %s", projects_path)

    projects = [str(p) for p in projects_path.iterdir() if p.is_dir()]
    logger.info("Discovered %d projects in %s", len(projects), projects_path)

    if not projects:
        logger.warning("No projects found — nothing to ingest.")
        batch.end_time = datetime.now()
        return batch

    # Ensure collection exists once before parallel runs
    if cfg.enable_vector_db and QDRANT_AVAILABLE and not cfg.dry_run:
        try:
            vdb = get_ultimate_qdrant_client()
            vdb.create_collection(recreate=False)
        except Exception as exc:
            logger.error("Failed to create Qdrant collection: %s", exc)

    def _safe_ingest(path: str) -> ProjectIngestionResult:
        try:
            return ingest_project(path, cfg)
        except Exception as exc:  # noqa: BLE001
            logger.error("Unexpected failure for %s: %s", path, exc, exc_info=True)
            r = ProjectIngestionResult(
                project_name=Path(path).name,
                project_path=path,
            )
            r.phases.append(PhaseResult(
                phase="all",
                success=False,
                duration_s=0.0,
                errors=[str(exc)],
            ))
            r.end_time = datetime.now()
            return r

    if cfg.parallel_projects and len(projects) > 1:
        logger.info("Parallel mode: %d workers", cfg.max_workers)
        with ThreadPoolExecutor(max_workers=cfg.max_workers) as executor:
            futures = {executor.submit(_safe_ingest, p): p for p in projects}
            for future in as_completed(futures):
                batch.project_results.append(future.result())
    else:
        for path in projects:
            batch.project_results.append(_safe_ingest(path))

    batch.end_time = datetime.now()
    batch.log_summary()
    return batch


# ──────────────────────────────────────────────────────────────────────────────
# RE-INGESTION (idempotent, delete-then-recreate)
# ──────────────────────────────────────────────────────────────────────────────

def reindex_project(
    project_path: str,
    cfg: Optional[IngestionConfig] = None,
) -> ProjectIngestionResult:
    """
    Completely re-ingest a project: delete stale data first, then run full pipeline.

    This is safe to call multiple times (idempotent).
    """
    cfg = cfg or _default_cfg
    project_name = Path(project_path).name
    logger.info("[Reindex] Deleting stale data for '%s'…", project_name)

    if cfg.enable_vector_db and QDRANT_AVAILABLE and not cfg.dry_run:
        try:
            vdb = get_ultimate_qdrant_client()
            vdb.delete_project(project_name)
        except Exception as exc:
            logger.warning("[Reindex] Qdrant delete failed (may be first run): %s", exc)

    if cfg.enable_graph_db and GRAPH_AVAILABLE and not cfg.dry_run:
        # Delete only nodes belonging to this project, not the whole DB
        if hasattr(_graph_mod, "delete_node_by_id"):
            logger.info("[Reindex] Graph: project-scoped delete not directly supported — "
                        "nodes will be merged/updated on re-ingest.")

    return ingest_project(project_path, cfg)


# ──────────────────────────────────────────────────────────────────────────────
# MODULE-LEVEL DEFAULTS
# ──────────────────────────────────────────────────────────────────────────────

_default_cfg = IngestionConfig()

# Validate at import time — fail loudly so misconfigured deployments surface early
_validation_errors = _default_cfg.validate()
if _validation_errors:
    for _ve in _validation_errors:
        logger.error("[Config] VALIDATION ERROR: %s", _ve)
    # Soft-fail: log but don't sys.exit so unit tests can import without full stack
else:
    _default_cfg.log_summary()


# ──────────────────────────────────────────────────────────────────────────────
# CLI ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────

def _cli() -> None:
    """
    Minimal CLI for operational use.

    Usage:
        python ingestion_service_v5.py ingest      <project_path>
        python ingestion_service_v5.py reindex     <project_path>
        python ingestion_service_v5.py ingest-all
        python ingestion_service_v5.py status
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Ultimate Ingestion Service v5.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command")

    p_ingest = sub.add_parser("ingest", help="Ingest a single project")
    p_ingest.add_argument("project_path", help="Path to project root")
    p_ingest.add_argument("--dry-run", action="store_true")

    p_reindex = sub.add_parser("reindex", help="Re-ingest a project (delete + recreate)")
    p_reindex.add_argument("project_path")
    p_reindex.add_argument("--dry-run", action="store_true")

    sub.add_parser("ingest-all", help="Ingest all projects in PROJECTS_DIR")

    sub.add_parser("status", help="Print backend health + stats")

    args = parser.parse_args()

    if args.command == "ingest":
        cfg = IngestionConfig()
        if args.dry_run:
            cfg.dry_run = True
        result = ingest_project(args.project_path, cfg)
        sys.exit(0 if result.success else 1)

    elif args.command == "reindex":
        cfg = IngestionConfig()
        if args.dry_run:
            cfg.dry_run = True
        result = reindex_project(args.project_path, cfg)
        sys.exit(0 if result.success else 1)

    elif args.command == "ingest-all":
        batch = ingest_all_projects()
        failed = sum(1 for r in batch.project_results if not r.success)
        sys.exit(1 if failed else 0)

    elif args.command == "status":
        logger.info("── Vector DB ──────────────────────────────────────────")
        if QDRANT_AVAILABLE:
            vdb = get_ultimate_qdrant_client()
            logger.info("Health  : %s", vdb.health_check())
            logger.info("Stats   : %s", vdb.get_stats())
            logger.info("Projects: %s", vdb.list_projects())
        else:
            logger.info("Qdrant NOT available")

        logger.info("── Graph DB ───────────────────────────────────────────")
        if GRAPH_AVAILABLE:
            logger.info("Connected: %s", _graph_mod.check_connection())
            logger.info("Stats    : %s", _graph_mod.get_database_stats())
        else:
            logger.info("Graph NOT available")

    else:
        parser.print_help()


if __name__ == "__main__":
    _cli()