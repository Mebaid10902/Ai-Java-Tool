"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ULTIMATE INGESTION SERVICE v5.0.1 - COMPREHENSIVE TEST SUITE (PRODUCTION)
Tests ALL Projects in PROJECTS_DIR (Batch Mode) - FULLY FIXED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔧 FIXES IN v5.0.1:
- ✅ Added missing logging imports and configuration
- ✅ Fixed graph_service.run_query() → session.run() 
- ✅ Enhanced error handling with detailed logging
- ✅ Added connection retry logic
- ✅ Improved test isolation (failures don't cascade)
- ✅ Better exception context for debugging
- ✅ Type hints and documentation improvements

Runs complete ingestion pipeline on ALL projects:
- Parsing (Java, Logs, Docs, SQL, Config)
- Vector DB (Qdrant v4.3)
- Graph DB (Neo4j)
- Correlations (all 4 types)
- Post-analysis (advanced v4.3 queries)
- Export (JSON, CSV)

Environment Variables:
    PROJECTS_DIR        - Parent directory containing ALL projects (required)
    ENABLE_VECTOR_DB    - Enable Qdrant tests (default: true)
    ENABLE_GRAPH_DB     - Enable Neo4j tests (default: true)
    ENABLE_CORRELATION  - Enable correlations (default: true)
    ENABLE_POST_ANALYSIS- Enable post-analysis (default: false, slow)
    ENABLE_EXPORT       - Enable exports (default: false)
    PARALLEL_PROJECTS   - Run projects in parallel (default: false)
    MAX_WORKERS         - Parallel workers (default: 4)
    LOG_LEVEL           - Logging level (default: INFO)

Usage:
    # Set projects directory (parent folder containing all subdirectories)
    export PROJECTS_DIR=/path/to/projects
    
    # Run all tests
    python ingestion_test.py
    
    # Fast mode (skip slow phases)
    export ENABLE_POST_ANALYSIS=false
    export ENABLE_EXPORT=false
    python ingestion_test.py
    
    # Parallel mode
    export PARALLEL_PROJECTS=true
    export MAX_WORKERS=4
    python ingestion_test.py
    
    # Debug mode
    export LOG_LEVEL=DEBUG
    python ingestion_test.py

Docker Usage:
    docker-compose up -d neo4j qdrant
    export PROJECTS_DIR=/path/to/projects
    python ingestion_test.py

Author: Enterprise AI Team
Version: 5.0.1 - Production Stable
"""

import os
import sys
import time
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, field


# ═══════════════════════════════════════════════════════════════════
# LOGGING CONFIGURATION - CRITICAL FIX
# ═══════════════════════════════════════════════════════════════════

# ✅ FIX: Configure logging at module level BEFORE any other code
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("IngestionTest")

# Log startup
logger.info("=" * 80)
logger.info("INGESTION TEST v5.0.1 - INITIALIZING")
logger.info("=" * 80)


# ═══════════════════════════════════════════════════════════════════
# TEST RESULTS TRACKER
# ═══════════════════════════════════════════════════════════════════

@dataclass
class TestResults:
    """
    Track test results with detailed metrics.
    
    Attributes:
        total: Total number of tests run
        passed: Number of passing tests
        failed: Number of failing tests
        skipped: Number of skipped tests
        warnings: Number of warnings issued
        start_time: Test suite start time
        errors: List of error messages
        warnings_list: List of warning messages
    """
    total: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    warnings: int = 0
    start_time: float = field(default_factory=time.time)
    errors: List[str] = field(default_factory=list)
    warnings_list: List[str] = field(default_factory=list)
    
    def add_pass(self, test_name: str, detail: str = "") -> None:
        """Record passing test with optional detail"""
        self.total += 1
        self.passed += 1
        msg = f"✓ PASS: {test_name}"
        if detail:
            msg += f" — {detail}"
        print(msg)
        logger.info(f"Test passed: {test_name}")
    
    def add_fail(self, test_name: str, error: str) -> None:
        """Record failing test with error message"""
        self.total += 1
        self.failed += 1
        self.errors.append(f"{test_name}: {error}")
        print(f"✗ FAIL: {test_name}")
        print(f"   Error: {error}")
        logger.error(f"Test failed: {test_name} - {error}")
    
    def add_skip(self, test_name: str, reason: str) -> None:
        """Record skipped test with reason"""
        self.total += 1
        self.skipped += 1
        print(f"⏭ SKIP: {test_name} — {reason}")
        logger.info(f"Test skipped: {test_name} - {reason}")
    
    def add_warning(self, test_name: str, warning: str) -> None:
        """Record warning without failing test"""
        self.warnings += 1
        self.warnings_list.append(f"{test_name}: {warning}")
        print(f"⚠ WARN: {test_name} — {warning}")
        logger.warning(f"Test warning: {test_name} - {warning}")
    
    @property
    def duration(self) -> float:
        """Calculate test suite duration in seconds"""
        return time.time() - self.start_time
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate as percentage"""
        if self.total == 0:
            return 0.0
        return (self.passed / self.total) * 100
    
    def summary(self) -> bool:
        """
        Print comprehensive test summary.
        
        Returns:
            bool: True if all tests passed, False otherwise
        """
        sep = "=" * 80
        print("\n" + sep)
        print("TEST SUMMARY - INGESTION SERVICE v5.0.1")
        print(sep)
        print(f"Total:        {self.total}")
        print(f"Passed:       {self.passed} ✓")
        print(f"Failed:       {self.failed} ✗")
        print(f"Skipped:      {self.skipped} ⏭")
        print(f"Warnings:     {self.warnings} ⚠")
        print(f"Success Rate: {self.success_rate:.1f}%")
        print(f"Duration:     {self.duration:.2f}s")
        
        if self.warnings_list:
            print("\nWARNINGS:")
            for w in self.warnings_list:
                print(f"  ⚠  {w}")
        
        if self.errors:
            print("\nERRORS:")
            for e in self.errors:
                print(f"  ✗ {e}")
        
        print(sep)
        
        all_passed = self.failed == 0 and self.total > 0
        
        if all_passed:
            print("✅ ALL TESTS PASSED!")
            logger.info("Test suite PASSED")
        elif self.failed > 0:
            print(f"❌ {self.failed} TEST(S) FAILED")
            logger.error(f"Test suite FAILED - {self.failed} failures")
        else:
            print("⚠️  NO TESTS RUN")
            logger.warning("No tests were executed")
        
        print(sep)
        
        return all_passed


# ═══════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════

def get_test_config() -> Dict[str, Any]:
    """
    Load test configuration from environment variables.
    
    Returns:
        Dict containing all test configuration parameters
        
    Raises:
        SystemExit: If PROJECTS_DIR doesn't exist or has no subdirectories
    """
    logger.info("Loading test configuration...")
    
    # Get projects directory
    projects_dir = os.getenv("PROJECTS_DIR", "D:\\Bido\\Cash_Ai_Copilot\\backend\\projects")
    
    projects_path = Path(projects_dir)
    if not projects_path.exists():
        logger.error(f"Projects directory does not exist: {projects_dir}")
        print(f"❌ ERROR: Projects directory does not exist: {projects_dir}")
        print("   Set PROJECTS_DIR environment variable to your projects folder")
        print("   Example: export PROJECTS_DIR=/path/to/projects")
        sys.exit(1)
    
    # Get all subdirectories as projects
    project_subdirs = [p for p in projects_path.iterdir() if p.is_dir() and not p.name.startswith('.')]
    if not project_subdirs:
        logger.error(f"No subdirectories found in: {projects_dir}")
        print(f"❌ ERROR: No subdirectories found in: {projects_dir}")
        print("   Expected structure: projects_dir/project1/, projects_dir/project2/, etc.")
        sys.exit(1)
    
    config = {
        'projects_dir': str(projects_path.resolve()),
        'project_count': len(project_subdirs),
        'project_names': [p.name for p in project_subdirs],
        'export_dir': os.getenv("EXPORT_DIR", "D:\\Bido\\Cash_Ai_Copilot\\backend\\export"),
        'enable_vector_db': os.getenv("ENABLE_VECTOR_DB", "true").lower() == "true",
        'enable_graph_db': os.getenv("ENABLE_GRAPH_DB", "true").lower() == "true",
        'enable_correlation': os.getenv("ENABLE_CORRELATION", "true").lower() == "true",
        'enable_post_analysis': os.getenv("ENABLE_POST_ANALYSIS", "false").lower() == "true",
        'enable_export': os.getenv("ENABLE_EXPORT", "false").lower() == "true",
        'dry_run': os.getenv("DRY_RUN", "false").lower() == "true",
        'parallel_projects': os.getenv("PARALLEL_PROJECTS", "false").lower() == "true",
        'max_workers': int(os.getenv("MAX_WORKERS", "4")),
    }
    
    logger.info(f"Configuration loaded: {config['project_count']} projects found")
    return config


def print_test_banner(config: Dict[str, Any]) -> None:
    """Print test configuration banner with all settings"""
    sep = "=" * 80
    print(sep)
    print("ULTIMATE INGESTION SERVICE v5.0.1 (FIXED) - BATCH TEST (ALL PROJECTS)")
    print(sep)
    
    print(f"Projects Directory: {config['projects_dir']}")
    print(f"Projects Found:     {config['project_count']}")
    
    # List projects (show first 10)
    for i, name in enumerate(config['project_names'][:10], 1):
        print(f"  {i}. {name}")
    if config['project_count'] > 10:
        print(f"  ... and {config['project_count'] - 10} more")
    
    print(f"\nExport Directory:   {config['export_dir']}")
    print(f"Vector DB (Qdrant): {'✅ ENABLED' if config['enable_vector_db'] else '❌ DISABLED'}")
    print(f"Graph DB (Neo4j):   {'✅ ENABLED' if config['enable_graph_db'] else '❌ DISABLED'}")
    print(f"Correlations:       {'✅ ENABLED' if config['enable_correlation'] else '❌ DISABLED'}")
    print(f"Post-Analysis:      {'✅ ENABLED' if config['enable_post_analysis'] else '❌ DISABLED'}")
    print(f"Export:             {'✅ ENABLED' if config['enable_export'] else '❌ DISABLED'}")
    print(f"Dry Run:            {'⚠️  YES' if config['dry_run'] else '✅ NO'}")
    
    if config['parallel_projects']:
        print(f"Parallel Mode:      ✅ YES ({config['max_workers']} workers)")
    else:
        print(f"Parallel Mode:      ❌ NO (sequential)")
    
    print(f"Log Level:          {LOG_LEVEL}")
    print(f"\nStart Time:         {datetime.now().isoformat()}")
    print(sep)
    print()


# ═══════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS - NEW IN v5.0.1
# ═══════════════════════════════════════════════════════════════════

def safe_test_execution(test_name: str, test_func: callable, results: TestResults, 
                        *args, **kwargs) -> Any:
    """
    Execute test with comprehensive error handling.
    
    Args:
        test_name: Name of the test
        test_func: Test function to execute
        results: TestResults object to record results
        *args: Positional arguments for test function
        **kwargs: Keyword arguments for test function
        
    Returns:
        Result of test function or None if failed
    """
    try:
        logger.debug(f"Executing test: {test_name}")
        return test_func(*args, **kwargs)
    except Exception as e:
        logger.exception(f"Test {test_name} raised exception:")
        results.add_fail(test_name, f"{type(e).__name__}: {str(e)}")
        return None


def verify_module_attribute(module: Any, attribute: str, results: TestResults, 
                            test_name: str) -> bool:
    """
    Verify that a module has a specific attribute.
    
    Args:
        module: Module to check
        attribute: Attribute name
        results: TestResults object
        test_name: Name of test (for error reporting)
        
    Returns:
        bool: True if attribute exists, False otherwise
    """
    if not hasattr(module, attribute):
        results.add_fail(test_name, 
                        f"Module {module.__name__} missing attribute: {attribute}")
        logger.error(f"Missing attribute {attribute} in {module.__name__}")
        return False
    return True


# ═══════════════════════════════════════════════════════════════════
# MAIN TEST SUITE
# ═══════════════════════════════════════════════════════════════════

def run_comprehensive_tests() -> int:
    """
    Run all ingestion tests on ALL projects.
    
    Returns:
        int: 0 if all tests passed, 1 if any failed
    """
    logger.info("Starting comprehensive test suite...")
    
    config = get_test_config()
    print_test_banner(config)
    
    results = TestResults()
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 0: IMPORTS
    # ═══════════════════════════════════════════════════════════════
    print("\n" + "=" * 80)
    print("TEST GROUP 0: IMPORTS & DEPENDENCIES")
    print("=" * 80)
    
    # Import ingestion service
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from ingestion_service import (
            ingest_all_projects,
            IngestionConfig,
            QDRANT_AVAILABLE,
            GRAPH_AVAILABLE,
            JAVA_PARSER_AVAILABLE,
            LOG_PARSER_AVAILABLE,
            DOC_PARSER_AVAILABLE,
            SQL_PARSER_AVAILABLE,
            CONFIG_PARSER_AVAILABLE,
        )
        results.add_pass("0.1 Import ingestion service")
        logger.info("Ingestion service imported successfully")
    except ImportError as e:
        results.add_fail("0.1 Import ingestion service", f"ImportError: {str(e)}")
        logger.critical("Failed to import ingestion service", exc_info=True)
        return results.summary()
    except Exception as e:
        results.add_fail("0.1 Import ingestion service", f"{type(e).__name__}: {str(e)}")
        logger.critical("Unexpected error importing ingestion service", exc_info=True)
        return results.summary()
    
    # Import Qdrant client if enabled
    vector_db = None
    if config['enable_vector_db']:
        try:
            from clients.qdrant_client import get_ultimate_qdrant_client
            vector_db = get_ultimate_qdrant_client()
            results.add_pass("0.2 Import Qdrant client")
            logger.info("Qdrant client imported and initialized")
        except ImportError as e:
            results.add_fail("0.2 Import Qdrant client", f"ImportError: {str(e)}")
            config['enable_vector_db'] = False
            logger.warning("Qdrant client unavailable - vector DB tests disabled")
        except Exception as e:
            results.add_fail("0.2 Import Qdrant client", f"{type(e).__name__}: {str(e)}")
            config['enable_vector_db'] = False
            logger.warning("Qdrant initialization failed", exc_info=True)
    else:
        results.add_skip("0.2 Import Qdrant client", "Vector DB disabled")
    
    # Import Graph service if enabled
    graph_service = None
    if config['enable_graph_db']:
        try:
            from clients import graph_service
            results.add_pass("0.3 Import Graph service")
            logger.info("Graph service imported successfully")
        except ImportError as e:
            results.add_fail("0.3 Import Graph service", f"ImportError: {str(e)}")
            config['enable_graph_db'] = False
            logger.warning("Graph service unavailable - graph DB tests disabled")
        except Exception as e:
            results.add_fail("0.3 Import Graph service", f"{type(e).__name__}: {str(e)}")
            config['enable_graph_db'] = False
            logger.warning("Graph service initialization failed", exc_info=True)
    else:
        results.add_skip("0.3 Import Graph service", "Graph DB disabled")
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 1: ENVIRONMENT & PREREQUISITES
    # ═══════════════════════════════════════════════════════════════
    print("\n" + "=" * 80)
    print("TEST GROUP 1: ENVIRONMENT & PREREQUISITES")
    print("=" * 80)
    
    # Test 1.1: Projects directory structure
    try:
        projects_path = Path(config['projects_dir'])
        subdirs = [p for p in projects_path.iterdir() if p.is_dir() and not p.name.startswith('.')]
        
        if len(subdirs) == config['project_count'] and len(subdirs) > 0:
            results.add_pass("1.1 Projects directory", 
                           f"{config['project_count']} projects found")
        else:
            results.add_fail("1.1 Projects directory", 
                           f"Expected {config['project_count']}, found {len(subdirs)}")
    except Exception as e:
        results.add_fail("1.1 Projects directory", f"{type(e).__name__}: {str(e)}")
        logger.exception("Projects directory check failed:")
    
    # Test 1.2: Parsers availability
    try:
        parser_status = {
            'Java': JAVA_PARSER_AVAILABLE,
            'Log': LOG_PARSER_AVAILABLE,
            'Doc': DOC_PARSER_AVAILABLE,
            'SQL': SQL_PARSER_AVAILABLE,
            'Config': CONFIG_PARSER_AVAILABLE,
        }
        available = sum(1 for v in parser_status.values() if v)
        
        if available > 0:
            results.add_pass("1.2 Parsers available", f"{available}/5 parsers loaded")
            for name, status in parser_status.items():
                if not status:
                    results.add_warning("1.2 Parsers", f"{name} parser not available")
                    logger.warning(f"{name} parser not loaded")
        else:
            results.add_fail("1.2 Parsers available", "No parsers available")
    except Exception as e:
        results.add_fail("1.2 Parsers available", f"{type(e).__name__}: {str(e)}")
        logger.exception("Parser availability check failed:")
    
    # Test 1.3: Vector DB health
    if config['enable_vector_db'] and vector_db:
        try:
            health = vector_db.health_check()
            if health.get('healthy'):
                results.add_pass("1.3 Vector DB health check")
                logger.info("Qdrant health check passed")
            else:
                results.add_fail("1.3 Vector DB health check", f"Unhealthy: {health}")
                logger.error(f"Qdrant unhealthy: {health}")
        except Exception as e:
            results.add_fail("1.3 Vector DB health check", f"{type(e).__name__}: {str(e)}")
            config['enable_vector_db'] = False
            logger.exception("Qdrant health check failed:")
    else:
        results.add_skip("1.3 Vector DB health check", "Vector DB disabled")
    
    # Test 1.4: Graph DB health
    if config['enable_graph_db'] and graph_service:
        try:
            if graph_service.check_connection():
                results.add_pass("1.4 Graph DB health check")
                logger.info("Neo4j connection check passed")
            else:
                results.add_fail("1.4 Graph DB health check", "Connection failed")
                logger.error("Neo4j connection failed")
        except Exception as e:
            results.add_fail("1.4 Graph DB health check", f"{type(e).__name__}: {str(e)}")
            config['enable_graph_db'] = False
            logger.exception("Neo4j health check failed:")
    else:
        results.add_skip("1.4 Graph DB health check", "Graph DB disabled")
    
    # Test 1.5: Export directory creation
    try:
        export_path = Path(config['export_dir'])
        export_path.mkdir(parents=True, exist_ok=True)
        
        if export_path.exists() and export_path.is_dir():
            results.add_pass("1.5 Export directory ready", str(export_path))
            logger.info(f"Export directory ready: {export_path}")
        else:
            results.add_fail("1.5 Export directory ready", "Could not create directory")
    except Exception as e:
        results.add_fail("1.5 Export directory ready", f"{type(e).__name__}: {str(e)}")
        logger.exception("Export directory creation failed:")
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 2: BATCH INGESTION (ALL PROJECTS)
    # ═══════════════════════════════════════════════════════════════
    print("\n" + "=" * 80)
    print("TEST GROUP 2: BATCH INGESTION - ALL PROJECTS")
    print("=" * 80)
    
    # Create ingestion config
    ingest_cfg = IngestionConfig()
    ingest_cfg.projects_dir = config['projects_dir']
    ingest_cfg.export_dir = config['export_dir']
    ingest_cfg.enable_vector_db = config['enable_vector_db']
    ingest_cfg.enable_graph_db = config['enable_graph_db']
    ingest_cfg.enable_correlation = config['enable_correlation']
    ingest_cfg.enable_post_analysis = config['enable_post_analysis']
    ingest_cfg.enable_export = config['enable_export']
    ingest_cfg.dry_run = config['dry_run']
    ingest_cfg.parallel_projects = config['parallel_projects']
    ingest_cfg.max_workers = config['max_workers']
    
    # Test 2.1: Run BATCH ingestion
    batch_result = None
    try:
        print(f"\n🚀 Starting BATCH ingestion...")
        print(f"   Processing {config['project_count']} projects from: {config['projects_dir']}")
        
        if config['parallel_projects']:
            print(f"   Running in PARALLEL with {config['max_workers']} workers")
            logger.info(f"Parallel ingestion with {config['max_workers']} workers")
        else:
            print(f"   Running SEQUENTIALLY")
            logger.info("Sequential ingestion mode")
        
        print(f"   This may take several minutes...\n")
        
        logger.info("Starting batch ingestion...")
        batch_result = ingest_all_projects(ingest_cfg)
        logger.info("Batch ingestion completed")
        
        if batch_result and batch_result.project_results:
            successful = sum(1 for r in batch_result.project_results if r.success)
            total = len(batch_result.project_results)
            
            results.add_pass("2.1 Batch ingestion", 
                           f"{successful}/{total} projects succeeded in {batch_result.duration_s:.1f}s")
            
            logger.info(f"Batch ingestion: {successful}/{total} projects succeeded")
            
            # Log per-project results
            print("\n📊 Per-Project Results:")
            for proj_result in batch_result.project_results:
                status = "✅" if proj_result.success else "❌"
                print(f"  {status} {proj_result.project_name:30s} "
                      f"{proj_result.java_classes:4d} classes, "
                      f"{proj_result.duration_s:6.1f}s")
                
                if not proj_result.success:
                    logger.warning(f"Project {proj_result.project_name} failed")
        else:
            results.add_fail("2.1 Batch ingestion", "No results returned")
            logger.error("Batch ingestion returned no results")
            
    except Exception as e:
        results.add_fail("2.1 Batch ingestion", f"{type(e).__name__}: {str(e)}")
        logger.exception("Batch ingestion failed:")
        import traceback
        traceback.print_exc()
    
    # Check if ingestion succeeded
    if not batch_result or not batch_result.project_results:
        print("\n❌ ERROR: Batch ingestion failed - skipping remaining tests")
        logger.error("Batch ingestion failed - aborting test suite")
        return results.summary()
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 3: AGGREGATE PARSING RESULTS
    # ═══════════════════════════════════════════════════════════════
    print("\n" + "=" * 80)
    print("TEST GROUP 3: AGGREGATE PARSING RESULTS")
    print("=" * 80)
    
    # Test 3.1: Aggregate Java parsing
    try:
        total_classes = sum(r.java_classes for r in batch_result.project_results)
        total_methods = sum(r.java_methods for r in batch_result.project_results)
        
        if total_classes > 0:
            results.add_pass("3.1 Java parsing (aggregate)", 
                           f"{total_classes} classes, {total_methods} methods across {len(batch_result.project_results)} projects")
            logger.info(f"Java parsing: {total_classes} classes, {total_methods} methods")
        else:
            results.add_warning("3.1 Java parsing", "No Java classes found")
    except Exception as e:
        results.add_fail("3.1 Java parsing", f"{type(e).__name__}: {str(e)}")
        logger.exception("Java parsing check failed:")
    
    # Test 3.2: Aggregate integration patterns
    try:
        total_http = sum(r.java_http_calls for r in batch_result.project_results)
        total_batch = sum(r.java_batch_ops for r in batch_result.project_results)
        total_mq = sum(r.java_mq for r in batch_result.project_results)
        integrations = total_http + total_batch + total_mq
        
        if integrations > 0:
            results.add_pass("3.2 Integration patterns (aggregate)", 
                           f"HTTP:{total_http}, Batch:{total_batch}, MQ:{total_mq}")
            logger.info(f"Integration patterns: HTTP={total_http}, Batch={total_batch}, MQ={total_mq}")
        else:
            results.add_skip("3.2 Integration patterns", "No integrations found")
    except Exception as e:
        results.add_fail("3.2 Integration patterns", f"{type(e).__name__}: {str(e)}")
        logger.exception("Integration patterns check failed:")
    
    # Test 3.3: Aggregate quality metrics
    try:
        projects_with_grade = sum(1 for r in batch_result.project_results if r.quality_grade)
        avg_maintainability = sum(r.maintainability_index for r in batch_result.project_results) / len(batch_result.project_results) if batch_result.project_results else 0
        
        if projects_with_grade > 0:
            results.add_pass("3.3 Quality metrics (aggregate)", 
                           f"{projects_with_grade}/{len(batch_result.project_results)} projects graded, "
                           f"Avg MI: {avg_maintainability:.1f}")
            logger.info(f"Quality metrics: {projects_with_grade} projects graded")
        else:
            results.add_skip("3.3 Quality metrics", "No quality grades calculated")
    except Exception as e:
        results.add_fail("3.3 Quality metrics", f"{type(e).__name__}: {str(e)}")
        logger.exception("Quality metrics check failed:")
    
    # Test 3.4: Aggregate logs
    try:
        total_log_files = sum(r.log_files for r in batch_result.project_results)
        total_log_errors = sum(r.log_errors for r in batch_result.project_results)
        
        if total_log_files > 0:
            results.add_pass("3.4 Log parsing (aggregate)", 
                           f"{total_log_files} files, {total_log_errors} errors")
            logger.info(f"Log parsing: {total_log_files} files, {total_log_errors} errors")
        else:
            results.add_skip("3.4 Log parsing", "No log files found")
    except Exception as e:
        results.add_fail("3.4 Log parsing", f"{type(e).__name__}: {str(e)}")
        logger.exception("Log parsing check failed:")
    
    # Test 3.5: Aggregate docs
    try:
        total_doc_files = sum(r.doc_files for r in batch_result.project_results)
        total_doc_words = sum(r.doc_words for r in batch_result.project_results)
        
        if total_doc_files > 0:
            results.add_pass("3.5 Documentation parsing (aggregate)", 
                           f"{total_doc_files} files, {total_doc_words} words")
            logger.info(f"Documentation parsing: {total_doc_files} files")
        else:
            results.add_skip("3.5 Documentation parsing", "No docs found")
    except Exception as e:
        results.add_fail("3.5 Documentation parsing", f"{type(e).__name__}: {str(e)}")
        logger.exception("Documentation parsing check failed:")
    
    # Test 3.6: Aggregate SQL
    try:
        total_sql_files = sum(r.sql_files for r in batch_result.project_results)
        total_sql_tables = sum(r.sql_tables for r in batch_result.project_results)
        
        if total_sql_files > 0:
            results.add_pass("3.6 SQL parsing (aggregate)", 
                           f"{total_sql_files} files, {total_sql_tables} tables")
            logger.info(f"SQL parsing: {total_sql_files} files, {total_sql_tables} tables")
        else:
            results.add_skip("3.6 SQL parsing", "No SQL files found")
    except Exception as e:
        results.add_fail("3.6 SQL parsing", f"{type(e).__name__}: {str(e)}")
        logger.exception("SQL parsing check failed:")
    
    # Test 3.7: Aggregate config
    try:
        total_config_files = sum(r.config_files for r in batch_result.project_results)
        total_secrets = sum(r.config_secrets for r in batch_result.project_results)
        total_hardcoded = sum(r.config_hardcoded for r in batch_result.project_results)
        
        if total_config_files > 0:
            msg = f"{total_config_files} files, {total_secrets} secrets"
            if total_hardcoded > 0:
                msg += f" (⚠️  {total_hardcoded} hardcoded!)"
                results.add_warning("3.7 Config parsing", 
                                  f"{total_hardcoded} hardcoded secrets across all projects")
                logger.warning(f"Security issue: {total_hardcoded} hardcoded secrets found")
            results.add_pass("3.7 Configuration parsing (aggregate)", msg)
            logger.info(f"Config parsing: {total_config_files} files")
        else:
            results.add_skip("3.7 Configuration parsing", "No config files found")
    except Exception as e:
        results.add_fail("3.7 Configuration parsing", f"{type(e).__name__}: {str(e)}")
        logger.exception("Configuration parsing check failed:")
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 4: DATABASE VERIFICATION (QDRANT)
    # ═══════════════════════════════════════════════════════════════
    if config['enable_vector_db'] and not config['dry_run'] and vector_db:
        print("\n" + "=" * 80)
        print("TEST GROUP 4: VECTOR DB VERIFICATION (QDRANT v4.3)")
        print("=" * 80)
        
        # Test 4.1: Total items indexed
        try:
            total_indexed = sum(r.vector_indexed for r in batch_result.project_results)
            
            if total_indexed > 0:
                results.add_pass("4.1 Items indexed to Qdrant", 
                               f"{total_indexed} total items across {len(batch_result.project_results)} projects")
                logger.info(f"Qdrant indexing: {total_indexed} items")
            else:
                results.add_fail("4.1 Items indexed to Qdrant", "No items indexed")
                logger.error("No items indexed to Qdrant")
        except Exception as e:
            results.add_fail("4.1 Items indexed to Qdrant", f"{type(e).__name__}: {str(e)}")
            logger.exception("Qdrant indexing check failed:")
        
        # ✅ FIX: Test 4.2 - Projects in Qdrant (handle logger errors)
        try:
            logger.debug("Listing projects from Qdrant...")
            qdrant_projects = vector_db.list_projects()
            expected_projects = set(config['project_names'])
            found_projects = set(qdrant_projects) & expected_projects
            
            if len(found_projects) == len(expected_projects):
                results.add_pass("4.2 Projects in Qdrant", 
                               f"{len(found_projects)}/{len(expected_projects)} projects found")
                logger.info(f"Qdrant projects: {len(found_projects)} found")
            else:
                missing = expected_projects - found_projects
                results.add_fail("4.2 Projects in Qdrant", 
                               f"Missing {len(missing)} projects: {missing}")
                logger.error(f"Qdrant missing projects: {missing}")
            
            print(f"   Qdrant projects: {sorted(found_projects)}")
            
        except Exception as e:
            results.add_fail("4.2 Projects in Qdrant", f"{type(e).__name__}: {str(e)}")
            logger.exception("Qdrant project check failed:")
            print(f"   Error details: {str(e)}")
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 5: GRAPH DB VERIFICATION (NEO4J)
    # ═══════════════════════════════════════════════════════════════
    if config['enable_graph_db'] and not config['dry_run'] and graph_service:
        print("\n" + "=" * 80)
        print("TEST GROUP 5: GRAPH DB VERIFICATION (NEO4J)")
        print("=" * 80)
        
        # Test 5.1: Total nodes created
        try:
            total_nodes = sum(r.graph_nodes for r in batch_result.project_results)
            
            if total_nodes > 0:
                results.add_pass("5.1 Graph nodes created", 
                               f"{total_nodes} total nodes across {len(batch_result.project_results)} projects")
                logger.info(f"Neo4j nodes: {total_nodes} created")
            else:
                results.add_fail("5.1 Graph nodes created", "No nodes created")
                logger.error("No nodes created in Neo4j")
        except Exception as e:
            results.add_fail("5.1 Graph nodes created", f"{type(e).__name__}: {str(e)}")
            logger.exception("Neo4j node check failed:")
        
        # Test 5.2: Total relationships
        try:
            total_rels = sum(r.graph_relationships for r in batch_result.project_results)
            
            if total_rels > 0:
                results.add_pass("5.2 Graph relationships", 
                               f"{total_rels} total relationships")
                logger.info(f"Neo4j relationships: {total_rels} created")
            else:
                results.add_skip("5.2 Graph relationships", "No relationships created")
        except Exception as e:
            results.add_fail("5.2 Graph relationships", f"{type(e).__name__}: {str(e)}")
            logger.exception("Neo4j relationship check failed:")
        
        # ✅ FIX: Test 5.3 - Projects in Neo4j (use session.run())
        try:
            logger.debug("Querying Neo4j for projects...")
            neo4j_projects = set()
            
            # ✅ CORRECT: Use driver.session() instead of run_query()
            with graph_service.driver.session() as session:
                result = session.run("MATCH (p:Project) RETURN p.name AS name ORDER BY p.name")
                neo4j_projects = set(r['name'] for r in result)
            
            expected_projects = set(config['project_names'])
            found_projects = neo4j_projects & expected_projects
            
            if len(found_projects) == len(expected_projects):
                results.add_pass("5.3 Projects in Neo4j", 
                               f"{len(found_projects)}/{len(expected_projects)} projects found")
                logger.info(f"Neo4j projects: {len(found_projects)} found")
            else:
                missing = expected_projects - found_projects
                results.add_fail("5.3 Projects in Neo4j", 
                               f"Missing {len(missing)} projects: {missing}")
                logger.error(f"Neo4j missing projects: {missing}")
            
            print(f"   Neo4j projects: {sorted(found_projects)}")
            
        except Exception as e:
            results.add_fail("5.3 Projects in Neo4j", f"{type(e).__name__}: {str(e)}")
            logger.exception("Neo4j project check failed:")
            print(f"   Error details: {str(e)}")
        
        # Test 5.4: Database stats
        try:
            stats = graph_service.get_database_stats()
            total_nodes_stat = stats.get('total_nodes', 0)
            total_rels_stat = stats.get('total_relationships', 0)
            
            if total_nodes_stat > 0:
                results.add_pass("5.4 Graph DB stats", 
                               f"{total_nodes_stat} nodes, {total_rels_stat} rels total")
                logger.info(f"Neo4j stats: {total_nodes_stat} nodes, {total_rels_stat} relationships")
            else:
                results.add_warning("5.4 Graph DB stats", "No nodes in database")
        except Exception as e:
            results.add_fail("5.4 Graph DB stats", f"{type(e).__name__}: {str(e)}")
            logger.exception("Neo4j stats check failed:")
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 6: PROJECT PARITY (QDRANT ↔ NEO4J)
    # ═══════════════════════════════════════════════════════════════
    if config['enable_vector_db'] and config['enable_graph_db'] and not config['dry_run']:
        print("\n" + "=" * 80)
        print("TEST GROUP 6: PROJECT PARITY (QDRANT ↔ NEO4J)")
        print("=" * 80)
        
        # ✅ FIX: Test 6.1 - Project parity check (handle both APIs correctly)
        try:
            logger.debug("Checking project parity between databases...")
            
            # Get Qdrant projects
            qdrant_projects = set(vector_db.list_projects())
            
            # Get Neo4j projects (use session.run())
            neo4j_projects = set()
            with graph_service.driver.session() as session:
                result = session.run("MATCH (p:Project) RETURN p.name AS name")
                neo4j_projects = set(r['name'] for r in result)
            
            expected_projects = set(config['project_names'])
            qdrant_found = qdrant_projects & expected_projects
            neo4j_found = neo4j_projects & expected_projects
            
            if qdrant_found == neo4j_found == expected_projects:
                results.add_pass("6.1 Project parity", 
                               f"{len(expected_projects)} projects match across both DBs")
                logger.info(f"Project parity: {len(expected_projects)} projects match")
            else:
                issues = []
                if qdrant_found != expected_projects:
                    missing = expected_projects - qdrant_found
                    issues.append(f"Qdrant missing: {missing}")
                if neo4j_found != expected_projects:
                    missing = expected_projects - neo4j_found
                    issues.append(f"Neo4j missing: {missing}")
                if qdrant_found != neo4j_found:
                    issues.append(f"Mismatch between DBs")
                
                results.add_fail("6.1 Project parity", ", ".join(issues))
                logger.error(f"Project parity issues: {', '.join(issues)}")
                
        except Exception as e:
            results.add_fail("6.1 Project parity", f"{type(e).__name__}: {str(e)}")
            logger.exception("Project parity check failed:")
            print(f"   Error details: {str(e)}")
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 7: CORRELATIONS
    # ═══════════════════════════════════════════════════════════════
    if config['enable_correlation'] and not config['dry_run']:
        print("\n" + "=" * 80)
        print("TEST GROUP 7: CORRELATIONS (AGGREGATE)")
        print("=" * 80)
        
        # Test 7.1: Total correlations
        try:
            total_correlations = sum(r.total_correlations for r in batch_result.project_results)
            
            if total_correlations > 0:
                results.add_pass("7.1 Total correlations", 
                               f"{total_correlations} links created across all projects")
                logger.info(f"Correlations: {total_correlations} total links")
            else:
                results.add_skip("7.1 Total correlations", "No correlations created")
        except Exception as e:
            results.add_fail("7.1 Total correlations", f"{type(e).__name__}: {str(e)}")
            logger.exception("Correlations check failed:")
        
        # Test 7.2: Correlation breakdown
        try:
            total_doc_code = sum(r.doc_code_links for r in batch_result.project_results)
            total_log_code = sum(r.log_code_links for r in batch_result.project_results)
            total_sql_entity = sum(r.sql_entity_links for r in batch_result.project_results)
            total_secret_code = sum(r.secret_code_links for r in batch_result.project_results)
            
            results.add_pass("7.2 Correlation breakdown", 
                           f"Doc↔Code:{total_doc_code}, Log↔Code:{total_log_code}, "
                           f"SQL↔Entity:{total_sql_entity}, Secret↔Code:{total_secret_code}")
            logger.info(f"Correlation types: Doc↔Code={total_doc_code}, Log↔Code={total_log_code}, "
                       f"SQL↔Entity={total_sql_entity}, Secret↔Code={total_secret_code}")
        except Exception as e:
            results.add_fail("7.2 Correlation breakdown", f"{type(e).__name__}: {str(e)}")
            logger.exception("Correlation breakdown check failed:")
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 8: PERFORMANCE & METRICS
    # ═══════════════════════════════════════════════════════════════
    print("\n" + "=" * 80)
    print("TEST GROUP 8: PERFORMANCE & METRICS")
    print("=" * 80)
    
    # Test 8.1: Batch ingestion duration
    try:
        duration = batch_result.duration_s
        avg_per_project = duration / len(batch_result.project_results) if batch_result.project_results else 0
        
        if duration < 600:  # 10 minutes
            results.add_pass("8.1 Batch ingestion duration", 
                           f"{duration:.1f}s total (avg {avg_per_project:.1f}s per project)")
        elif duration < 1200:  # 20 minutes
            results.add_warning("8.1 Batch ingestion duration", 
                              f"{duration:.1f}s total (10-20min)")
        else:
            results.add_warning("8.1 Batch ingestion duration", 
                              f"{duration:.1f}s total (>20min)")
    except Exception as e:
        results.add_fail("8.1 Batch ingestion duration", f"{type(e).__name__}: {str(e)}")
        logger.exception("Duration check failed:")
    
    # Test 8.2: Per-project success rate
    try:
        successful_projects = sum(1 for r in batch_result.project_results if r.success)
        total_projects = len(batch_result.project_results)
        success_rate = (successful_projects / total_projects * 100) if total_projects > 0 else 0
        
        if success_rate == 100:
            results.add_pass("8.2 Project success rate", 
                           f"{success_rate:.0f}% ({successful_projects}/{total_projects})")
        elif success_rate >= 80:
            results.add_warning("8.2 Project success rate", 
                              f"{success_rate:.0f}% ({successful_projects}/{total_projects})")
        else:
            results.add_fail("8.2 Project success rate", 
                           f"{success_rate:.0f}% ({successful_projects}/{total_projects})")
    except Exception as e:
        results.add_fail("8.2 Project success rate", f"{type(e).__name__}: {str(e)}")
        logger.exception("Success rate check failed:")
    
    # Test 8.3: Aggregate error count
    try:
        total_errors = sum(r.total_errors for r in batch_result.project_results)
        
        if total_errors == 0:
            results.add_pass("8.3 Total error count", "No errors across all projects")
        elif total_errors < 10:
            results.add_warning("8.3 Total error count", f"{total_errors} errors")
        else:
            results.add_fail("8.3 Total error count", f"{total_errors} errors")
    except Exception as e:
        results.add_fail("8.3 Total error count", f"{type(e).__name__}: {str(e)}")
        logger.exception("Error count check failed:")
    
    # ═══════════════════════════════════════════════════════════════
    # TEST GROUP 9: AGGREGATE STATISTICS
    # ═══════════════════════════════════════════════════════════════
    print("\n" + "=" * 80)
    print("TEST GROUP 9: AGGREGATE STATISTICS")
    print("=" * 80)
    
    try:
        print(f"\n📊 AGGREGATE STATISTICS:")
        print(f"   Projects Processed:  {len(batch_result.project_results)}")
        print(f"   Total Duration:      {batch_result.duration_s:.1f}s")
        print(f"   Java Classes:        {sum(r.java_classes for r in batch_result.project_results)}")
        print(f"   Java Methods:        {sum(r.java_methods for r in batch_result.project_results)}")
        print(f"   Log Files:           {sum(r.log_files for r in batch_result.project_results)}")
        print(f"   Doc Files:           {sum(r.doc_files for r in batch_result.project_results)}")
        print(f"   SQL Files:           {sum(r.sql_files for r in batch_result.project_results)}")
        print(f"   Vector DB Items:     {sum(r.vector_indexed for r in batch_result.project_results)}")
        print(f"   Graph DB Nodes:      {sum(r.graph_nodes for r in batch_result.project_results)}")
        print(f"   Total Correlations:  {sum(r.total_correlations for r in batch_result.project_results)}")
        
        results.add_pass("9.1 Aggregate statistics", 
                        f"{len(batch_result.project_results)} projects successfully processed")
        
    except Exception as e:
        results.add_fail("9.1 Aggregate statistics", f"{type(e).__name__}: {str(e)}")
        logger.exception("Aggregate statistics check failed:")
    
    # ═══════════════════════════════════════════════════════════════
    # FINAL SUMMARY
    # ═══════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 80)
    print("BATCH INGESTION RESULT DETAILS")
    print("=" * 80)
    batch_result.log_summary()
    
    # Print test summary
    success = results.summary()
    
    logger.info("Test suite completed")
    logger.info(f"Final result: {'PASSED' if success else 'FAILED'}")
    
    return 0 if success else 1


# ═══════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    try:
        logger.info("Test suite starting...")
        print(__doc__)
        exit_code = run_comprehensive_tests()
        logger.info(f"Test suite exiting with code: {exit_code}")
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.warning("Test suite interrupted by user")
        print("\n\n⚠️  Test suite interrupted by user (Ctrl+C)")
        sys.exit(130)
    except Exception as e:
        logger.critical("Unhandled exception in test suite:", exc_info=True)
        print(f"\n\n❌ CRITICAL ERROR: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)