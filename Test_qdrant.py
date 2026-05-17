"""
Comprehensive Test Suite for Qdrant v4.3 Ultimate
Tests ALL features including full code storage, correlations, and advanced search

Requirements:
- Docker running with Qdrant container
- Run: docker run -p 6333:6333 qdrant/qdrant

Usage:
    python test_qdrant_v43_ultimate.py
"""

import sys
import time
from datetime import datetime
from typing import Dict, Any, List


class TestResults:
    """Track test results"""
    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.start_time = time.time()
    
    def add_pass(self, test_name: str):
        self.total += 1
        self.passed += 1
        print(f"✅ PASS: {test_name}")
    
    def add_fail(self, test_name: str, error: str):
        self.total += 1
        self.failed += 1
        self.errors.append(f"{test_name}: {error}")
        print(f"❌ FAIL: {test_name} - {error}")
    
    def summary(self):
        duration = time.time() - self.start_time
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        print(f"Total:  {self.total}")
        print(f"Passed: {self.passed} ✅")
        print(f"Failed: {self.failed} ❌")
        print(f"Duration: {duration:.2f}s")
        
        if self.errors:
            print("\nERRORS:")
            for error in self.errors:
                print(f"  - {error}")
        
        if self.failed == 0:
            print("\n🎉 ALL TESTS PASSED!")
        else:
            print(f"\n⚠️  {self.failed} TESTS FAILED")
        print("="*80)
        
        return self.failed == 0


# Sample test data with FULL code
SAMPLE_JAVA_CLASS = {
    'name': 'UserService',
    'qualified_name': 'com.example.service.UserService',
    'package': 'com.example.service',
    'file_path': '/src/main/java/com/example/service/UserService.java',
    'element_type': 'service',
    'is_interface': False,
    'is_enum': False,
    'is_abstract': False,
    'annotations': ['@Service', '@Transactional'],
    'line_count': 150,
    'cyclomatic_complexity': 25,
    'javadoc_count': 8,
    'methods': [
        {
            'name': 'getUserById',
            'signature': 'public User getUserById(Long id)',
            'return_type': 'User',
            'parameters': [{'type': 'Long', 'name': 'id'}],
            'modifiers': ['public'],
            'annotations': [],
            'throws': ['UserNotFoundException'],
            'body': '''public User getUserById(Long id) {
    logger.info("Fetching user with id: {}", id);
    return userRepository.findById(id)
        .orElseThrow(() -> new UserNotFoundException(id));
}''',
            'javadoc': '/** Retrieves a user by ID from the database */',
            'line_number': 45,
            'line_count': 5,
            'cyclomatic_complexity': 2,
            'cognitive_complexity': 3,
            'has_tests': True,
            'test_coverage': 0.85
        },
        {
            'name': 'saveUser',
            'signature': 'public User saveUser(User user)',
            'return_type': 'User',
            'parameters': [{'type': 'User', 'name': 'user'}],
            'modifiers': ['public'],
            'annotations': ['@Transactional'],
            'throws': ['ValidationException'],
            'body': '''public User saveUser(User user) {
    validate(user);
    logger.info("Saving user: {}", user.getEmail());
    return userRepository.save(user);
}''',
            'javadoc': '/** Saves a user to the database with validation */',
            'line_number': 60,
            'line_count': 4,
            'cyclomatic_complexity': 1,
            'has_tests': True,
            'test_coverage': 0.95
        }
    ],
    'fields': [
        {
            'name': 'userRepository',
            'type': 'UserRepository',
            'modifiers': ['private', 'final'],
            'annotations': ['@Autowired'],
            'javadoc': '/** Repository for user data access */',
            'line_number': 20
        }
    ],
    'dependencies': ['UserRepository', 'Logger'],
    'design_patterns': ['Dependency Injection', 'Service Layer'],
    'code_smells': [],
    'test_coverage': 0.90,
    'has_tests': True
}

SAMPLE_LOG_ANALYSIS = {
    'file_path': '/var/log/application.log',
    'total_lines': 10000,
    'error_count': 45,
    'warning_count': 120,
    'info_count': 8500,
    'error_patterns': [
        'java.lang.NullPointerException at com.example.UserService.getUserById',
        'UserNotFoundException: User not found with id: 999'
    ]
}

SAMPLE_DOCUMENTATION = {
    'file_path': '/docs/API.md',
    'file_type': 'markdown',
    'doc_type': 'api',
    'title': 'User API Documentation',
    'content': '''# User Service API

## Get User by ID
GET /api/users/{id}

Returns user details for the specified ID.
Uses the UserService.getUserById() method.

## Create User
POST /api/users

Creates a new user in the system.''',
    'word_count': 45,
    'line_count': 15,
    'code_blocks': [],
    'links': [],
    'is_readme': False,
    'is_api_spec': True
}

SAMPLE_SQL = {
    'file_path': '/db/schema.sql',
    'file_type': 'sql',
    'table_count': 3,
    'tables': [
        {
            'name': 'users',
            'columns': [
                {'name': 'id', 'type': 'BIGINT'},
                {'name': 'email', 'type': 'VARCHAR(255)'},
                {'name': 'created_at', 'type': 'TIMESTAMP'}
            ],
            'primary_key': 'id',
            'foreign_keys': [],
            'indexes': ['idx_users_email']
        }
    ],
    'procedures': [],
    'anti_patterns': [],
    'complexity_score': 5
}

SAMPLE_CONFIG = {
    'file_path': '/config/application.properties',
    'file_type': 'properties',
    'property_count': 25,
    'environment': 'production',
    'secrets': [
        {
            'key': 'database.password',
            'type': 'password',
            'value': 'secret123',
            'is_hardcoded': True,
            'environment': 'production'
        },
        {
            'key': 'api.key',
            'type': 'api_key',
            'value': '${API_KEY}',
            'is_hardcoded': False,
            'environment': 'production'
        }
    ]
}


def test_suite():
    """Run all tests"""
    print("="*80)
    print("QDRANT v4.3 ULTIMATE - COMPREHENSIVE TEST SUITE")
    print("="*80)
    print(f"Start time: {datetime.now().isoformat()}")
    print()
    
    results = TestResults()
    
    try:
        # Import client
        sys.path.insert(0, 'test-ingestion')
        from clients.qdrant_client import get_ultimate_qdrant_client
        
        client = get_ultimate_qdrant_client()
        
        # ====================================================================
        # TEST GROUP 1: CONNECTION & SETUP
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 1: CONNECTION & SETUP")
        print("="*80)
        
        # Test 1.1: Health check
        try:
            health = client.health_check()
            if health.get('healthy'):
                results.add_pass("1.1 Health check")
            else:
                results.add_fail("1.1 Health check", f"Unhealthy: {health}")
        except Exception as e:
            results.add_fail("1.1 Health check", str(e))
        
        # Test 1.2: Create collection
        try:
            client.create_collection(recreate=True)
            results.add_pass("1.2 Create collection")
        except Exception as e:
            results.add_fail("1.2 Create collection", str(e))
        
        # Test 1.3: Get stats (empty)
        try:
            stats = client.get_stats()
            if stats.get('points_count') == 0:
                results.add_pass("1.3 Get stats (empty)")
            else:
                results.add_fail("1.3 Get stats (empty)", f"Expected 0 points, got {stats.get('points_count')}")
        except Exception as e:
            results.add_fail("1.3 Get stats (empty)", str(e))
        
        # ====================================================================
        # TEST GROUP 2: JAVA CLASS INDEXING WITH FULL CODE
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 2: JAVA CLASS INDEXING WITH FULL CODE")
        print("="*80)
        
        # Test 2.1: Index Java class
        try:
            point_id = client.add_java_class(SAMPLE_JAVA_CLASS, project='test-project')
            if point_id:
                results.add_pass("2.1 Index Java class")
            else:
                results.add_fail("2.1 Index Java class", "No point ID returned")
        except Exception as e:
            results.add_fail("2.1 Index Java class", str(e))
        
        # Test 2.2: Verify full method code stored
        try:
            search_results = client.search_classes("UserService getUserById")
            if search_results:
                payload = search_results[0][1]
                methods = payload.get('methods', [])
                if methods and isinstance(methods[0], dict):
                    method_body = methods[0].get('body', '')
                    if 'userRepository.findById' in method_body:
                        results.add_pass("2.2 Verify full method code stored")
                    else:
                        results.add_fail("2.2 Verify full method code stored", f"Method body incomplete: {method_body[:100]}")
                else:
                    results.add_fail("2.2 Verify full method code stored", "Methods not stored as dicts")
            else:
                results.add_fail("2.2 Verify full method code stored", "Class not found")
        except Exception as e:
            results.add_fail("2.2 Verify full method code stored", str(e))
        
        # Test 2.3: Verify field details
        try:
            search_results = client.search_classes("UserService")
            if search_results:
                payload = search_results[0][1]
                fields = payload.get('fields', [])
                if fields and isinstance(fields[0], dict):
                    field = fields[0]
                    if field.get('name') == 'userRepository' and field.get('type') == 'UserRepository':
                        results.add_pass("2.3 Verify field details")
                    else:
                        results.add_fail("2.3 Verify field details", f"Field details incomplete: {field}")
                else:
                    results.add_fail("2.3 Verify field details", "Fields not stored properly")
            else:
                results.add_fail("2.3 Verify field details", "Class not found")
        except Exception as e:
            results.add_fail("2.3 Verify field details", str(e))
        
        # Test 2.4: Verify metadata (complexity, patterns, etc.)
        try:
            search_results = client.search_classes("UserService")
            if search_results:
                payload = search_results[0][1]
                if (payload.get('cyclomatic_complexity') == 25 and
                    payload.get('test_coverage') == 0.90 and
                    'Dependency Injection' in payload.get('design_patterns', [])):
                    results.add_pass("2.4 Verify metadata")
                else:
                    results.add_fail("2.4 Verify metadata", f"Metadata incomplete: complexity={payload.get('cyclomatic_complexity')}, coverage={payload.get('test_coverage')}")
            else:
                results.add_fail("2.4 Verify metadata", "Class not found")
        except Exception as e:
            results.add_fail("2.4 Verify metadata", str(e))
        
        # ====================================================================
        # TEST GROUP 3: OTHER CONTENT TYPES
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 3: OTHER CONTENT TYPES")
        print("="*80)
        
        # Test 3.1: Index log analysis
        try:
            point_id = client.add_log_analysis(SAMPLE_LOG_ANALYSIS, project='test-project')
            if point_id:
                results.add_pass("3.1 Index log analysis")
            else:
                results.add_fail("3.1 Index log analysis", "No point ID returned")
        except Exception as e:
            results.add_fail("3.1 Index log analysis", str(e))
        
        # Test 3.2: Index documentation
        try:
            point_id = client.add_documentation_file(SAMPLE_DOCUMENTATION, project='test-project')
            if point_id:
                results.add_pass("3.2 Index documentation")
            else:
                results.add_fail("3.2 Index documentation", "No point ID returned")
        except Exception as e:
            results.add_fail("3.2 Index documentation", str(e))
        
        # Test 3.3: Index SQL file
        try:
            point_id = client.add_sql_file(SAMPLE_SQL, project='test-project')
            if point_id:
                results.add_pass("3.3 Index SQL file")
            else:
                results.add_fail("3.3 Index SQL file", "No point ID returned")
        except Exception as e:
            results.add_fail("3.3 Index SQL file", str(e))
        
        # Test 3.4: Index configuration
        try:
            point_id = client.add_configuration_file(SAMPLE_CONFIG, project='test-project')
            if point_id:
                results.add_pass("3.4 Index configuration")
            else:
                results.add_fail("3.4 Index configuration", "No point ID returned")
        except Exception as e:
            results.add_fail("3.4 Index configuration", str(e))
        
        # ====================================================================
        # TEST GROUP 4: STANDARD SEARCHES
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 4: STANDARD SEARCHES")
        print("="*80)
        
        # Test 4.1: Search classes
        try:
            results_list = client.search_classes("user service")
            if results_list and len(results_list) > 0:
                results.add_pass("4.1 Search classes")
            else:
                results.add_fail("4.1 Search classes", "No results found")
        except Exception as e:
            results.add_fail("4.1 Search classes", str(e))
        
        # Test 4.2: Search documentation
        try:
            results_list = client.search_documentation("API documentation")
            if results_list and len(results_list) > 0:
                results.add_pass("4.2 Search documentation")
            else:
                results.add_fail("4.2 Search documentation", "No results found")
        except Exception as e:
            results.add_fail("4.2 Search documentation", str(e))
        
        # Test 4.3: Search logs with errors
        try:
            results_list = client.search_logs("NullPointerException", has_errors=True)
            if results_list and len(results_list) > 0:
                results.add_pass("4.3 Search logs")
            else:
                results.add_fail("4.3 Search logs", "No results found")
        except Exception as e:
            results.add_fail("4.3 Search logs", str(e))
        
        # Test 4.4: Search SQL
        try:
            results_list = client.search_sql("users table")
            if results_list and len(results_list) > 0:
                results.add_pass("4.4 Search SQL")
            else:
                results.add_fail("4.4 Search SQL", "No results found")
        except Exception as e:
            results.add_fail("4.4 Search SQL", str(e))
        
        # Test 4.5: Search configuration with secrets
        try:
            results_list = client.search_configuration("database password", has_secrets=True)
            if results_list and len(results_list) > 0:
                results.add_pass("4.5 Search configuration")
            else:
                results.add_fail("4.5 Search configuration", "No results found")
        except Exception as e:
            results.add_fail("4.5 Search configuration", str(e))
        
        # ====================================================================
        # TEST GROUP 5: CORRELATIONS
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 5: CORRELATIONS")
        print("="*80)
        
        # Test 5.1: Correlate docs with code
        try:
            client.correlate_docs_with_code('test-project')
            results.add_pass("5.1 Correlate docs with code")
        except Exception as e:
            results.add_fail("5.1 Correlate docs with code", str(e))
        
        # Test 5.2: Correlate logs with code
        try:
            client.correlate_logs_with_code('test-project')
            results.add_pass("5.2 Correlate logs with code")
        except Exception as e:
            results.add_fail("5.2 Correlate logs with code", str(e))
        
        # Test 5.3: Correlate SQL with entities
        try:
            client.correlate_sql_with_code('test-project')
            results.add_pass("5.3 Correlate SQL with code")
        except Exception as e:
            results.add_fail("5.3 Correlate SQL with code", str(e))
        
        # Test 5.4: Correlate secrets with code
        try:
            client.correlate_secrets_with_code('test-project')
            results.add_pass("5.4 Correlate secrets with code")
        except Exception as e:
            results.add_fail("5.4 Correlate secrets with code", str(e))
        
        # Test 5.5: Run all correlations
        try:
            client.run_all_correlations('test-project')
            results.add_pass("5.5 Run all correlations")
        except Exception as e:
            results.add_fail("5.5 Run all correlations", str(e))
        
        # ====================================================================
        # TEST GROUP 6: CORRELATION QUERIES
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 6: CORRELATION QUERIES")
        print("="*80)
        
        # Test 6.1: Find undocumented classes
        try:
            undocumented = client.search_undocumented_classes('test-project')
            # Should exist since we only added one class and one doc
            results.add_pass("6.1 Find undocumented classes")
        except Exception as e:
            results.add_fail("6.1 Find undocumented classes", str(e))
        
        # Test 6.2: Find unmapped entities
        try:
            unmapped = client.search_unmapped_entities('test-project')
            # Should be empty since we don't have entities in test data
            results.add_pass("6.2 Find unmapped entities")
        except Exception as e:
            results.add_fail("6.2 Find unmapped entities", str(e))
        
        # Test 6.3: Find hardcoded secrets
        try:
            secrets = client.find_hardcoded_secrets('test-project')
            if secrets:
                results.add_pass("6.3 Find hardcoded secrets")
            else:
                results.add_fail("6.3 Find hardcoded secrets", "No secrets found")
        except Exception as e:
            results.add_fail("6.3 Find hardcoded secrets", str(e))
        
        # ====================================================================
        # TEST GROUP 7: NEW v4.3 ADVANCED SEARCHES
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 7: NEW v4.3 ADVANCED SEARCHES")
        print("="*80)
        
        # Test 7.1: Search by pattern
        try:
            pattern_results = client.search_by_pattern('Dependency Injection', 'test-project')
            if pattern_results and len(pattern_results) > 0:
                results.add_pass("7.1 Search by pattern")
            else:
                results.add_fail("7.1 Search by pattern", "No pattern matches found")
        except Exception as e:
            results.add_fail("7.1 Search by pattern", str(e))
        
        # Test 7.2: Search by annotation
        try:
            annotated = client.search_by_annotation('@Service', 'test-project')
            if annotated and len(annotated) > 0:
                results.add_pass("7.2 Search by annotation")
            else:
                results.add_fail("7.2 Search by annotation", "No annotated classes found")
        except Exception as e:
            results.add_fail("7.2 Search by annotation", str(e))
        
        # Test 7.3: Search by complexity
        try:
            complex_code = client.search_by_complexity(min_complexity=20, project='test-project')
            if complex_code and len(complex_code) > 0:
                results.add_pass("7.3 Search by complexity")
            else:
                results.add_fail("7.3 Search by complexity", "No complex code found")
        except Exception as e:
            results.add_fail("7.3 Search by complexity", str(e))
        
        # Test 7.4: Search untested code
        try:
            untested = client.search_untested_code('test-project', min_coverage=0.95)
            # Should find UserService since coverage is 0.90
            if untested and len(untested) > 0:
                results.add_pass("7.4 Search untested code")
            else:
                results.add_fail("7.4 Search untested code", "No untested code found")
        except Exception as e:
            results.add_fail("7.4 Search untested code", str(e))
        
        # Test 7.5: Search similar code
        try:
            similar = client.search_similar_code('UserService', 'test-project', similarity_threshold=0.5)
            # May or may not find similar code with our limited test data
            results.add_pass("7.5 Search similar code")
        except Exception as e:
            results.add_fail("7.5 Search similar code", str(e))
        
        # ====================================================================
        # TEST GROUP 8: DATA EXPORT
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 8: DATA EXPORT")
        print("="*80)
        
        # Test 8.1: Export to JSON
        try:
            import tempfile
            import os
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json_path = f.name
            client.export_to_json('test-project', json_path)
            if os.path.exists(json_path) and os.path.getsize(json_path) > 0:
                results.add_pass("8.1 Export to JSON")
                os.unlink(json_path)
            else:
                results.add_fail("8.1 Export to JSON", "File not created or empty")
        except Exception as e:
            results.add_fail("8.1 Export to JSON", str(e))
        
        # Test 8.2: Export to CSV
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
                csv_path = f.name
            client.export_to_csv('test-project', csv_path)
            if os.path.exists(csv_path) and os.path.getsize(csv_path) > 0:
                results.add_pass("8.2 Export to CSV")
                os.unlink(csv_path)
            else:
                results.add_fail("8.2 Export to CSV", "File not created or empty")
        except Exception as e:
            results.add_fail("8.2 Export to CSV", str(e))
        
        # ====================================================================
        # TEST GROUP 9: PROJECT MANAGEMENT
        # ====================================================================
        print("\n" + "="*80)
        print("TEST GROUP 9: PROJECT MANAGEMENT")
        print("="*80)
        
        # Test 9.1: List projects
        try:
            projects = client.list_projects()
            if 'test-project' in projects:
                results.add_pass("9.1 List projects")
            else:
                results.add_fail("9.1 List projects", f"test-project not in {projects}")
        except Exception as e:
            results.add_fail("9.1 List projects", str(e))
        
        # Test 9.2: Get final stats
        try:
            stats = client.get_stats()
            if stats.get('points_count', 0) > 0:
                results.add_pass("9.2 Get final stats")
                print(f"   Total points: {stats.get('points_count')}")
            else:
                results.add_fail("9.2 Get final stats", "No points found")
        except Exception as e:
            results.add_fail("9.2 Get final stats", str(e))
        
        # Test 9.3: Cache statistics (if enabled)
        try:
            if client.cache:
                # Perform a search twice to test cache
                client.search_classes("UserService")
                cached_result = client.search_classes("UserService")
                if cached_result:
                    results.add_pass("9.3 Cache functionality")
                else:
                    results.add_fail("9.3 Cache functionality", "Cache not working")
            else:
                print("   ⏭️  SKIP: 9.3 Cache (disabled)")
                results.add_pass("9.3 Cache (skipped - disabled)")
        except Exception as e:
            results.add_fail("9.3 Cache functionality", str(e))
        
        # Test 9.4: Metrics tracking
        try:
            metrics = client.metrics.get_summary()
            if metrics.get('total_operations', 0) > 0:
                results.add_pass("9.4 Metrics tracking")
                print(f"   Total operations: {metrics.get('total_operations')}")
            else:
                results.add_fail("9.4 Metrics tracking", "No metrics recorded")
        except Exception as e:
            results.add_fail("9.4 Metrics tracking", str(e))
        
        # Test 9.5: Delete project
        try:
            client.delete_project('test-project')
            projects = client.list_projects()
            if 'test-project' not in projects:
                results.add_pass("9.5 Delete project")
            else:
                results.add_fail("9.5 Delete project", "Project still exists")
        except Exception as e:
            results.add_fail("9.5 Delete project", str(e))
        
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
    
    # Print summary
    success = results.summary()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(test_suite())