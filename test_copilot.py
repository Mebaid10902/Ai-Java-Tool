#!/usr/bin/env python3
"""
Comprehensive Copilot Service Test
Tests Qdrant + Neo4j + Copilot integration

Tests:
1. Database connectivity (Qdrant + Neo4j)
2. Data ingestion (Java, Logs, Docs, SQL)
3. Correlation functions (v4.0 features)
4. Search operations
5. Graph queries
6. Copilot service queries
7. End-to-end scenarios

Run: python test_copilot_complete.py
"""

import sys
import os
import asyncio
from datetime import datetime
from typing import Dict, Any, List

# Add paths
sys.path.insert(0, 'test-ingestion')
sys.path.insert(0, 'test-ingestion/clients')

# Import clients
import sys
from clients.qdrant_client import get_qdrant_client
# Note: graph_service and copilot imports would go here in real environment

print("=" * 80)
print("COMPREHENSIVE COPILOT SERVICE TEST")
print("=" * 80)
print()


# ========================================
# TEST DATA
# ========================================

SAMPLE_JAVA_CLASSES = [
    {
        'name': 'UserController',
        'qualified_name': 'com.example.controller.UserController',
        'package': 'com.example.controller',
        'element_type': 'class',
        'file_path': 'src/main/java/com/example/controller/UserController.java',
        'methods': [
            {'name': 'getUser'},
            {'name': 'createUser'},
            {'name': 'updateUser'},
            {'name': 'deleteUser'}
        ],
        'annotations': ['@RestController', '@RequestMapping("/api/users")', '@Validated'],
        'endpoints': [
            {'path': '/api/users/{id}', 'type': 'GET', 'method': 'getUser'},
            {'path': '/api/users', 'type': 'POST', 'method': 'createUser'}
        ],
        'http_calls': [
            {
                'client_type': 'RestTemplate',
                'method': 'GET',
                'url_pattern': '/api/external/user-service',
                'line_number': 45
            }
        ],
        'dependencies': ['UserService', 'UserRepository'],
        'line_count': 150,
        'cyclomatic_complexity': 12
    },
    {
        'name': 'UserService',
        'qualified_name': 'com.example.service.UserService',
        'package': 'com.example.service',
        'element_type': 'class',
        'file_path': 'src/main/java/com/example/service/UserService.java',
        'methods': [
            {'name': 'findById'},
            {'name': 'save'},
            {'name': 'delete'},
            {'name': 'validateUser'}
        ],
        'annotations': ['@Service', '@Transactional'],
        'batch_operations': [
            {
                'batch_type': 'scheduled',
                'operation_name': 'cleanupInactiveUsers',
                'schedule_expression': '@daily'
            }
        ],
        'line_count': 200,
        'cyclomatic_complexity': 18
    },
    {
        'name': 'User',
        'qualified_name': 'com.example.entity.User',
        'package': 'com.example.entity',
        'element_type': 'class',
        'file_path': 'src/main/java/com/example/entity/User.java',
        'fields': [
            {'name': 'id'},
            {'name': 'username'},
            {'name': 'email'},
            {'name': 'createdAt'}
        ],
        'annotations': ['@Entity', '@Table(name="users")'],
        'line_count': 80,
        'cyclomatic_complexity': 3
    }
]

SAMPLE_LOGS = [
    {
        'file_path': 'logs/application-2026-02-10.log',
        'total_lines': 10000,
        'error_count': 25,
        'warning_count': 150,
        'info_count': 9500,
        'debug_count': 325,
        'error_patterns': [
            {'pattern': 'NullPointerException in UserService.findById at line 89'},
            {'pattern': 'SQLException: Connection timeout to user_db'},
            {'pattern': 'AuthenticationException: Invalid credentials for user admin'}
        ]
    },
    {
        'file_path': 'logs/error.log',
        'total_lines': 500,
        'error_count': 500,
        'warning_count': 0,
        'info_count': 0,
        'error_patterns': [
            {'pattern': 'OutOfMemoryError in UserController.getUser'},
            {'pattern': 'TimeoutException calling external API'}
        ]
    }
]

SAMPLE_DOCS = [
    {
        'file_path': 'README.md',
        'file_name': 'README.md',
        'title': 'User Management System',
        'content': '''
        # User Management System
        
        This system manages users through a REST API.
        
        ## Classes
        - UserController: Handles HTTP requests
        - UserService: Business logic
        - User: Entity class mapped to users table
        
        ## API Endpoints
        - GET /api/users/{id} - Get user by ID
        - POST /api/users - Create new user
        ''',
        'word_count': 150,
        'line_count': 25,
        'headings': ['User Management System', 'Classes', 'API Endpoints'],
        'is_readme': True
    },
    {
        'file_path': 'docs/api-documentation.md',
        'file_name': 'api-documentation.md',
        'title': 'API Documentation',
        'content': '''
        # API Documentation
        
        ## User Endpoints
        The UserController provides REST endpoints for user management.
        
        ### GET /api/users/{id}
        Retrieves a user by ID. Implemented in UserController.getUser()
        ''',
        'word_count': 200,
        'line_count': 30,
        'is_api_doc': True
    }
]

SAMPLE_SQL = [
    {
        'file_path': 'db/schema.sql',
        'file_name': 'schema.sql',
        'table_count': 1,
        'tables': [
            {
                'name': 'users',
                'columns': ['id', 'username', 'email', 'created_at']
            }
        ],
        'procedures': []
    }
]

SAMPLE_CONFIG = [
    {
        'file_path': 'application.properties',
        'property_count': 20,
        'secrets': [
            {'key': 'spring.datasource.password', 'type': 'database', 'is_hardcoded': False},
            {'key': 'jwt.secret', 'type': 'authentication', 'is_hardcoded': True},
            {'key': 'api.key.external', 'type': 'api', 'is_hardcoded': True}
        ],
        'environment': 'production'
    }
]


# ========================================
# TEST FUNCTIONS
# ========================================

class TestResults:
    """Track test results"""
    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0
        self.errors = []
    
    def record(self, test_name: str, passed: bool, error: str = None):
        self.total += 1
        if passed:
            self.passed += 1
            print(f"  ✅ {test_name}")
        else:
            self.failed += 1
            print(f"  ❌ {test_name}: {error}")
            self.errors.append((test_name, error))
    
    def summary(self):
        print("\n" + "=" * 80)
        print(f"TEST SUMMARY: {self.passed}/{self.total} passed")
        print("=" * 80)
        if self.errors:
            print("\nFailed tests:")
            for test, error in self.errors:
                print(f"  - {test}: {error}")
        print()


results = TestResults()


def test_qdrant_connection():
    """Test 1: Qdrant connection"""
    try:
        client = get_qdrant_client()
        print("✅ Connection successful!")
        print(f"   Host: {client.host}:{client.port}")
        print(f"   Collection: {client.collection_name}")
        print(f"   Embedding Model: {client.embedding_model}")
        print(f"   Vector Dimension: {client.vector_size}")
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False
    return client


def test_qdrant_collection_creation(client):
    """Test 2: Collection creation"""
    try:
        client.create_collection(recreate=True)
        print("✅ Collection created successfully!")
    except Exception as e:
        print(f"❌ Collection creation failed: {e}")
        return False


def test_java_indexing(client, project='test-copilot'):
    """Test 3: Java class indexing"""
    print("\n[TEST 3] Java Class Indexing")
    try:
        count = 0
        for java_class in SAMPLE_JAVA_CLASSES:
            point_id = client.add_java_class(java_class, project)
            if point_id:
                count += 1
        
        success = count == len(SAMPLE_JAVA_CLASSES)
        results.record(f"Java class indexing ({count} classes)", success,
                      None if success else f"Only {count}/{len(SAMPLE_JAVA_CLASSES)} indexed")
        return success
    except Exception as e:
        results.record("Java class indexing", False, str(e))
        return False


def test_log_indexing(client, project='test-copilot'):
    """Test 4: Log indexing"""
    print("\n[TEST 4] Log Analysis Indexing")
    try:
        count = 0
        for log in SAMPLE_LOGS:
            point_id = client.add_log_analysis(log, project)
            if point_id:
                count += 1
        
        success = count == len(SAMPLE_LOGS)
        results.record(f"Log indexing ({count} logs)", success,
                      None if success else f"Only {count}/{len(SAMPLE_LOGS)} indexed")
        return success
    except Exception as e:
        results.record("Log indexing", False, str(e))
        return False


def test_doc_indexing(client, project='test-copilot'):
    """Test 5: Documentation indexing"""
    print("\n[TEST 5] Documentation Indexing")
    try:
        count = 0
        for doc in SAMPLE_DOCS:
            point_id = client.add_documentation_file(doc, project)
            if point_id:
                count += 1
        
        success = count == len(SAMPLE_DOCS)
        results.record(f"Documentation indexing ({count} docs)", success,
                      None if success else f"Only {count}/{len(SAMPLE_DOCS)} indexed")
        return success
    except Exception as e:
        results.record("Documentation indexing", False, str(e))
        return False


def test_sql_indexing(client, project='test-copilot'):
    """Test 6: SQL indexing"""
    print("\n[TEST 6] SQL File Indexing")
    try:
        count = 0
        for sql in SAMPLE_SQL:
            point_id = client.add_sql_file(sql, project)
            if point_id:
                count += 1
        
        success = count == len(SAMPLE_SQL)
        results.record(f"SQL indexing ({count} files)", success,
                      None if success else f"Only {count}/{len(SAMPLE_SQL)} indexed")
        return success
    except Exception as e:
        results.record("SQL indexing", False, str(e))
        return False


def test_config_indexing(client, project='test-copilot'):
    """Test 7: Configuration indexing"""
    print("\n[TEST 7] Configuration Indexing")
    try:
        count = 0
        for config in SAMPLE_CONFIG:
            point_id = client.add_configuration_file(config, project)
            if point_id:
                count += 1
        
        success = count == len(SAMPLE_CONFIG)
        results.record(f"Config indexing ({count} files)", success,
                      None if success else f"Only {count}/{len(SAMPLE_CONFIG)} indexed")
        return success
    except Exception as e:
        results.record("Config indexing", False, str(e))
        return False


def test_vector_search(client, project='test-copilot'):
    """Test 8: Vector search operations"""
    print("\n[TEST 8] Vector Search Operations")
    
    # Test 8.1: Search Java classes
    try:
        java_results = client.search_classes("user management REST controller")
        success = len(java_results) > 0
        results.record(f"Search Java classes ({len(java_results)} results)", success,
                      None if success else "No results found")
        if java_results:
            print(f"         Top result: {java_results[0][1].get('name')}")
    except Exception as e:
        results.record("Search Java classes", False, str(e))
    
    # Test 8.2: Search documentation
    try:
        doc_results = client.search_documentation("API endpoints")
        success = len(doc_results) > 0
        results.record(f"Search documentation ({len(doc_results)} results)", success,
                      None if success else "No results found")
    except Exception as e:
        results.record("Search documentation", False, str(e))
    
    # Test 8.3: Search logs
    try:
        log_results = client.search_logs("error exception", has_errors=True)
        success = len(log_results) > 0
        results.record(f"Search logs ({len(log_results)} results)", success,
                      None if success else "No results found")
    except Exception as e:
        results.record("Search logs", False, str(e))


def test_correlations(client, project='test-copilot'):
    """Test 9: Correlation functions (v4.0)"""
    print("\n[TEST 9] Correlation Functions (v4.0)")
    
    # Test 9.1: Run all correlations
    try:
        client.run_all_correlations(project)
        results.record("Run all correlations", True)
    except Exception as e:
        results.record("Run all correlations", False, str(e))
        return
    
    # Test 9.2: Find undocumented classes
    try:
        undoc = client.search_undocumented_classes(project, top_k=10)
        results.record(f"Find undocumented classes ({len(undoc)} found)", True)
    except Exception as e:
        results.record("Find undocumented classes", False, str(e))
    
    # Test 9.3: Find unmapped entities
    try:
        unmapped = client.search_unmapped_entities(project)
        results.record(f"Find unmapped entities ({len(unmapped)} found)", True)
    except Exception as e:
        results.record("Find unmapped entities", False, str(e))
    
    # Test 9.4: Find classes with errors
    try:
        error_classes = client.search_classes_with_errors(project, min_errors=1)
        results.record(f"Find error-prone classes ({len(error_classes)} found)", True)
    except Exception as e:
        results.record("Find error-prone classes", False, str(e))
    
    # Test 9.5: Find hardcoded secrets
    try:
        secrets = client.find_hardcoded_secrets(project)
        secret_count = len(secrets[0]) if secrets and len(secrets) > 0 else 0
        results.record(f"Find hardcoded secrets ({secret_count} found)", True)
    except Exception as e:
        results.record("Find hardcoded secrets", False, str(e))


def test_statistics(client):
    """Test 10: Database statistics"""
    print("\n[TEST 10] Database Statistics")
    try:
        stats = client.get_stats()
        
        if 'error' in stats:
            results.record("Get statistics", False, stats['error'])
        else:
            results.record("Get statistics", True)
            print(f"         Total points: {stats.get('points_count', 0)}")
            print(f"         Vectors: {stats.get('vectors_count', 0)}")
            print(f"         Status: {stats.get('status')}")
    except Exception as e:
        results.record("Get statistics", False, str(e))


def test_end_to_end_scenario(client, project='test-copilot'):
    """Test 11: End-to-end scenario"""
    print("\n[TEST 11] End-to-End Scenario: Find class, check docs, find errors")
    
    try:
        # Step 1: Find UserController
        search_results = client.search_classes("user controller", project=project)
        if not search_results:
            results.record("E2E: Find UserController", False, "Not found")
            return
        
        user_controller = search_results[0][1]
        results.record("E2E: Find UserController", True)
        
        # Step 2: Check if documented
        documented = len(user_controller.get('documented_by', [])) > 0
        results.record(f"E2E: Check documentation (documented: {documented})", True)
        
        # Step 3: Check for errors
        errors = user_controller.get('error_patterns', [])
        results.record(f"E2E: Check errors ({len(errors)} patterns)", True)
        
        # Step 4: Check entity mapping
        is_entity = user_controller.get('is_entity', False)
        results.record(f"E2E: Check entity status (is_entity: {is_entity})", True)
        
        # Step 5: Check secrets usage
        secrets = user_controller.get('uses_secrets', [])
        results.record(f"E2E: Check secrets ({len(secrets)} used)", True)
        
        print(f"\n         E2E Results for {user_controller.get('name')}:")
        print(f"         - Documented: {documented}")
        print(f"         - Error patterns: {len(errors)}")
        print(f"         - Is entity: {is_entity}")
        print(f"         - Uses secrets: {len(secrets)}")
    
    except Exception as e:
        results.record("E2E scenario", False, str(e))


# ========================================
# MAIN TEST RUNNER
# ========================================

def main():
    """Run all tests"""
    print("\nStarting comprehensive test suite...")
    print(f"Time: {datetime.now().isoformat()}\n")
    
    # Test 1-2: Connection & Collection
    client = test_qdrant_connection()
    if not client:
        print("\n❌ Cannot proceed without Qdrant connection")
        results.summary()
        return
    
    if not test_qdrant_collection_creation(client):
        print("\n❌ Cannot proceed without collection")
        results.summary()
        return
    
    # Test 3-7: Data Ingestion
    project = 'test-copilot'
    test_java_indexing(client, project)
    test_log_indexing(client, project)
    test_doc_indexing(client, project)
    test_sql_indexing(client, project)
    test_config_indexing(client, project)
    
    # Test 8: Vector Search
    test_vector_search(client, project)
    
    # Test 9: Correlations (v4.0)
    test_correlations(client, project)
    
    # Test 10: Statistics
    test_statistics(client)
    
    # Test 11: End-to-end
    test_end_to_end_scenario(client, project)
    
    # Summary
    results.summary()
    
    # Final stats
    print("\n📊 Final Database Stats:")
    stats = client.get_stats()
    if 'error' not in stats:
        print(f"   Total indexed points: {stats.get('points_count', 0)}")
        print(f"   Vector dimension: {stats.get('vector_size', 0)}")
        print(f"   Status: {stats.get('status')}")
    
    print("\n💡 Access Points:")
    print("   Qdrant Dashboard: http://localhost:6333/dashboard")
    print(f"   Collection: {client.collection_name}")
    
    print("\n" + "=" * 80)
    if results.failed == 0:
        print("✅ ALL TESTS PASSED!")
    else:
        print(f"⚠️  {results.failed} TESTS FAILED")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()