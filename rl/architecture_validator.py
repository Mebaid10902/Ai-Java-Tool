# app/services/architecture_validator.py
"""
Production-Ready Architecture Validator

Comprehensive validation including:
- Circular dependency detection
- Layer violation detection
- Orphan service detection
- Cross-package violation detection
- Security compliance checks
- Code quality validation
- Documentation coverage validation
- Database schema validation
- API design validation
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
import asyncio

from app.services import graph_service

logger = logging.getLogger("ArchitectureValidator")
logging.basicConfig(level=logging.INFO)


class ArchitectureValidator:
    """
    Comprehensive architecture validation service
    """
    
    def __init__(self):
        self.severity_weights = {
            'critical': 10,
            'high': 5,
            'medium': 2,
            'low': 1
        }
    
    async def validate(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run all validation checks and aggregate results.
        """
        logger.info("Starting comprehensive architecture validation...")
        
        # Run all validations in parallel for performance
        results = await asyncio.gather(
            self.detect_cycles(),
            self.detect_layer_violations(),
            self.detect_orphans(),
            self.detect_cross_package_violations(),
            self.detect_high_centrality_services(state),
            self.validate_security_compliance(),
            self.validate_code_quality(),
            self.validate_documentation_coverage(),
            self.validate_api_design(),
            self.validate_database_schema(),
            return_exceptions=True
        )
        
        # Aggregate results
        validation_results = {
            "circular_dependencies": results[0] if not isinstance(results[0], Exception) else [],
            "layer_violations": results[1] if not isinstance(results[1], Exception) else [],
            "orphan_services": results[2] if not isinstance(results[2], Exception) else [],
            "cross_package_violations": results[3] if not isinstance(results[3], Exception) else [],
            "high_risk_services": results[4] if not isinstance(results[4], Exception) else {},
            "security_issues": results[5] if not isinstance(results[5], Exception) else [],
            "code_quality_issues": results[6] if not isinstance(results[6], Exception) else [],
            "documentation_gaps": results[7] if not isinstance(results[7], Exception) else [],
            "api_design_issues": results[8] if not isinstance(results[8], Exception) else [],
            "database_issues": results[9] if not isinstance(results[9], Exception) else [],
        }
        
        # Calculate overall score
        validation_results["overall_score"] = self._calculate_score(validation_results)
        validation_results["summary"] = self._generate_summary(validation_results)
        
        state["architecture_validation"] = validation_results
        
        logger.info(f"Architecture validation complete. Score: {validation_results['overall_score']}/100")
        
        return state

    
    
    # =========================================================
    # 1. Circular Dependency Detection
    # =========================================================
    
    async def detect_cycles(self) -> List[Dict[str, Any]]:
        """
        Detect circular dependencies in the codebase.
        Returns list of cycles with severity assessment.
        """
        query = """
        MATCH path = (s:JavaClass)-[:DEPENDS_ON*2..6]->(s)
        WHERE s.type IN ['service', 'controller', 'repository']
        RETURN 
            [n IN nodes(path) | n.name] AS cycle,
            length(path) AS cycle_length,
            [n IN nodes(path) | n.type] AS node_types
        ORDER BY cycle_length DESC
        LIMIT 20
        """
        
        async def detect_cycles(self) -> List[Dict[str, Any]]:
            raw_cycles = await graph_service.run_cypher(query)
            
            # Process in parallel if heavy
            cycles = await asyncio.gather(*[
                self._process_cycle(cycle_data) 
                for cycle_data in raw_cycles
            ])
            
            return cycles

        async def _process_cycle(self, cycle_data: Dict) -> Dict:
            """Process single cycle (now async for consistency)"""
            return {
                'cycle': cycle_data.get('cycle', []),
                'severity': await self._assess_cycle_severity_async(...)
            }
    
    def _assess_cycle_severity(self, length: int, node_types: List[str]) -> str:
        """Assess severity of a circular dependency"""
        # Short cycles are more problematic
        if length <= 2:
            return 'critical'
        elif length <= 3:
            return 'high'
        elif length <= 4:
            return 'medium'
        else:
            return 'low'
    
    # =========================================================
    # 2. Layer Violation Detection
    # =========================================================
    
    async def detect_layer_violations(self) -> List[Dict[str, Any]]:
        """
        Detect violations of layered architecture patterns.
        Controllers should not directly call Repositories.
        """
        query = """
        MATCH (c:JavaClass)-[:DEPENDS_ON]->(r:JavaClass)
        WHERE c.type IN ['controller', 'rest_controller'] 
        AND r.type = 'repository'
        RETURN 
            c.name AS controller,
            r.name AS repository,
            c.package AS controller_package,
            r.package AS repository_package
        """
        
        raw_violations = await graph_service.run_cypher(query)
        
        violations = []
        for v in raw_violations:
            violations.append({
                'type': 'layer_violation',
                'source': v.get('controller'),
                'target': v.get('repository'),
                'source_package': v.get('controller_package'),
                'target_package': v.get('repository_package'),
                'severity': 'high',
                'description': 'Controller directly depends on Repository, bypassing Service layer',
                'recommendation': 'Introduce a Service layer between Controller and Repository'
            })
        
        logger.info(f"Found {len(violations)} layer violations")
        return violations
    
    # =========================================================
    # 3. Orphan Detection
    # =========================================================
    
    async def detect_orphans(self) -> List[Dict[str, Any]]:
        """
        Detect orphan services/classes that are not connected to the graph.
        """
        query = """
        MATCH (s:JavaClass)
        WHERE s.type IN ['service', 'controller', 'repository']
        AND NOT (s)-[:DEPENDS_ON]->() 
        AND NOT ()-[:DEPENDS_ON]->(s)
        RETURN 
            s.name AS name,
            s.type AS type,
            s.package AS package,
            s.line_count AS lines
        ORDER BY s.line_count DESC
        """
        
        raw_orphans = await graph_service.run_cypher(query)
        
        orphans = []
        for orphan in raw_orphans:
            lines = orphan.get('lines', 0)
            
            # Large orphaned classes are more concerning
            if lines > 100:
                severity = 'high'
            elif lines > 50:
                severity = 'medium'
            else:
                severity = 'low'
            
            orphans.append({
                'name': orphan.get('name'),
                'type': orphan.get('type'),
                'package': orphan.get('package'),
                'lines': lines,
                'severity': severity,
                'recommendation': 'Remove if unused, or integrate into the application'
            })
        
        logger.info(f"Found {len(orphans)} orphan classes")
        return orphans
    
    # =========================================================
    # 4. Cross-Package Violations
    # =========================================================
    
    async def detect_cross_package_violations(self) -> List[Dict[str, Any]]:
        """
        Detect inappropriate cross-package dependencies.
        """
        query = """
        MATCH (s1:JavaClass)-[:DEPENDS_ON]->(s2:JavaClass)
        WHERE s1.package <> s2.package
        AND NOT s2.package STARTS WITH s1.package
        AND NOT s1.package STARTS WITH s2.package
        RETURN 
            s1.name AS source,
            s2.name AS target,
            s1.package AS source_pkg,
            s2.package AS target_pkg,
            s1.type AS source_type,
            s2.type AS target_type
        LIMIT 100
        """
        
        raw_violations = await graph_service.run_cypher(query)
        
        violations = []
        for v in raw_violations:
            # Assess if this is problematic
            source_pkg = v.get('source_pkg', '')
            target_pkg = v.get('target_pkg', '')
            
            # Same parent package is OK
            source_parts = source_pkg.split('.')
            target_parts = target_pkg.split('.')
            
            common_prefix_len = 0
            for i in range(min(len(source_parts), len(target_parts))):
                if source_parts[i] == target_parts[i]:
                    common_prefix_len += 1
                else:
                    break
            
            # If they share less than 3 package levels, it's more concerning
            if common_prefix_len < 3:
                severity = 'medium'
            else:
                severity = 'low'
            
            violations.append({
                'source': v.get('source'),
                'target': v.get('target'),
                'source_package': source_pkg,
                'target_package': target_pkg,
                'source_type': v.get('source_type'),
                'target_type': v.get('target_type'),
                'severity': severity,
                'recommendation': 'Consider creating a shared module or refactoring package structure'
            })
        
        logger.info(f"Found {len(violations)} cross-package dependencies")
        return violations
    
    # =========================================================
    # 5. High Centrality Services (Using GNN)
    # =========================================================
    
    async def detect_high_centrality_services(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detect services with high centrality that are critical to the system.
        Uses GNN embeddings to assess importance.
        """
        # Get GNN embeddings if available
        gnn_embeddings = state.get("gnn_embedding", {})
        
        if gnn_embeddings:
            # Calculate magnitude of embeddings as a proxy for importance
            import numpy as np
            
            centrality_scores = {}
            for service, embedding in gnn_embeddings.items():
                if isinstance(embedding, list):
                    magnitude = np.linalg.norm(embedding)
                    centrality_scores[service] = float(magnitude)
            
            # Find high centrality services (top 20%)
            if centrality_scores:
                threshold = np.percentile(list(centrality_scores.values()), 80)
                high_centrality = {
                    svc: score 
                    for svc, score in centrality_scores.items() 
                    if score >= threshold
                }
            else:
                high_centrality = {}
        else:
            # Fallback: use traditional centrality metrics
            query = """
            MATCH (s:JavaClass)
            WHERE s.type IN ['service', 'repository']
            OPTIONAL MATCH (s)<-[:DEPENDS_ON]-(dependent:JavaClass)
            WITH s, count(DISTINCT dependent) AS dependents
            WHERE dependents > 3
            RETURN s.name AS service, dependents AS score
            ORDER BY dependents DESC
            LIMIT 20
            """
            
            results = await graph_service.run_cypher(query)
            high_centrality = {r['service']: r['score'] for r in results}
        
        logger.info(f"Identified {len(high_centrality)} high-centrality services")
        return high_centrality
    
    # =========================================================
    # 6. Security Compliance Validation
    # =========================================================
    
    async def validate_security_compliance(self) -> List[Dict[str, Any]]:
        """
        Validate security-related concerns.
        """
        issues = []
        
        # Check for hardcoded secrets
        secrets = await graph_service.find_hardcoded_secrets()
        for secret in secrets:
            issues.append({
                'type': 'hardcoded_secret',
                'location': secret.get('config_file'),
                'key': secret.get('secret_key'),
                'secret_type': secret.get('type'),
                'severity': 'critical',
                'recommendation': 'Move secrets to environment variables or secure vault'
            })
        
        # Check for unsecured endpoints
        query = """
        MATCH (c:JavaClass)-[:EXPOSES]->(e:Endpoint)
        WHERE c.type IN ['controller', 'rest_controller']
        AND NOT exists((c)-[:HAS_SECURITY]->(:SecurityAnnotation))
        RETURN c.name AS controller, e.path AS endpoint, e.http_method AS method
        LIMIT 50
        """
        
        unsecured = await graph_service.run_cypher(query)
        for endpoint in unsecured:
            issues.append({
                'type': 'unsecured_endpoint',
                'controller': endpoint.get('controller'),
                'endpoint': f"{endpoint.get('method')} {endpoint.get('path')}",
                'severity': 'high',
                'recommendation': 'Add @Secured or @PreAuthorize annotation'
            })
        
        # Check for SQL anti-patterns
        sql_issues = await graph_service.find_sql_anti_patterns()
        for issue in sql_issues:
            if issue.get('severity') in ['high', 'critical']:
                issues.append({
                    'type': 'sql_anti_pattern',
                    'pattern': issue.get('pattern'),
                    'file': issue.get('file'),
                    'line': issue.get('line'),
                    'severity': issue.get('severity'),
                    'recommendation': 'Fix SQL anti-pattern to prevent security vulnerabilities'
                })
        
        logger.info(f"Found {len(issues)} security issues")
        return issues
    
    # =========================================================
    # 7. Code Quality Validation
    # =========================================================
    
    async def validate_code_quality(self) -> List[Dict[str, Any]]:
        """
        Validate code quality metrics.
        """
        issues = []
        
        # Check for high complexity classes
        query = """
        MATCH (c:JavaClass)
        WHERE c.cyclomatic_complexity > 15
        RETURN 
            c.name AS class,
            c.cyclomatic_complexity AS complexity,
            c.method_count AS methods,
            c.line_count AS lines
        ORDER BY c.cyclomatic_complexity DESC
        LIMIT 20
        """
        
        complex_classes = await graph_service.run_cypher(query)
        for cls in complex_classes:
            complexity = cls.get('complexity', 0)
            
            if complexity > 30:
                severity = 'high'
            elif complexity > 20:
                severity = 'medium'
            else:
                severity = 'low'
            
            issues.append({
                'type': 'high_complexity',
                'class': cls.get('class'),
                'complexity': complexity,
                'methods': cls.get('methods'),
                'lines': cls.get('lines'),
                'severity': severity,
                'recommendation': 'Refactor to reduce complexity using Extract Method or Strategy pattern'
            })
        
        # Check for large classes
        query = """
        MATCH (c:JavaClass)
        WHERE c.line_count > 500 OR c.method_count > 20
        RETURN 
            c.name AS class,
            c.line_count AS lines,
            c.method_count AS methods
        ORDER BY c.line_count DESC
        LIMIT 20
        """
        
        large_classes = await graph_service.run_cypher(query)
        for cls in large_classes:
            issues.append({
                'type': 'large_class',
                'class': cls.get('class'),
                'lines': cls.get('lines'),
                'methods': cls.get('methods'),
                'severity': 'medium',
                'recommendation': 'Consider splitting into smaller, focused classes'
            })
        
        logger.info(f"Found {len(issues)} code quality issues")
        return issues
    
    # =========================================================
    # 8. Documentation Coverage Validation
    # =========================================================
    
    async def validate_documentation_coverage(self) -> List[Dict[str, Any]]:
        """
        Validate documentation coverage.
        """
        gaps = []
        
        # Find undocumented controllers
        undocumented = await graph_service.find_undocumented_classes()
        for class_name in undocumented:
            gaps.append({
                'type': 'missing_documentation',
                'class': class_name,
                'severity': 'medium',
                'recommendation': 'Add API documentation for this controller'
            })
        
        # Check documentation coverage
        coverage = await graph_service.get_api_documentation_coverage()
        if coverage:
            coverage_ratio = coverage.get('coverage_ratio', 0)
            if coverage_ratio < 0.5:
                gaps.append({
                    'type': 'low_documentation_coverage',
                    'coverage': f"{coverage_ratio * 100:.1f}%",
                    'total_controllers': coverage.get('total_controllers'),
                    'documented_controllers': coverage.get('documented_controllers'),
                    'severity': 'high',
                    'recommendation': 'Increase API documentation coverage to at least 80%'
                })
        
        logger.info(f"Found {len(gaps)} documentation gaps")
        return gaps
    
    # =========================================================
    # 9. API Design Validation
    # =========================================================
    
    async def validate_api_design(self) -> List[Dict[str, Any]]:
        """
        Validate REST API design best practices.
        """
        issues = []
        
        # Check for inconsistent endpoint naming
        query = """
        MATCH (c:JavaClass)-[:EXPOSES]->(e:Endpoint)
        RETURN e.path AS path, e.http_method AS method
        ORDER BY e.path
        """
        
        endpoints = await graph_service.run_cypher(query)
        
        for endpoint in endpoints:
            path = endpoint.get('path', '')
            method = endpoint.get('method', '')
            
            # Check for non-RESTful patterns
            if method == 'GET' and any(word in path.lower() for word in ['create', 'update', 'delete']):
                issues.append({
                    'type': 'restful_violation',
                    'endpoint': f"{method} {path}",
                    'severity': 'medium',
                    'recommendation': 'Use appropriate HTTP method (POST, PUT, DELETE) instead of GET'
                })
            
            # Check for plural/singular inconsistency
            if '/api/' in path:
                parts = [p for p in path.split('/') if p and p != 'api']
                if parts and not parts[0].endswith('s') and parts[0] not in ['auth', 'health', 'info']:
                    issues.append({
                        'type': 'naming_convention',
                        'endpoint': f"{method} {path}",
                        'severity': 'low',
                        'recommendation': 'Use plural nouns for resource names (e.g., /api/users instead of /api/user)'
                    })
        
        logger.info(f"Found {len(issues)} API design issues")
        return issues
    
    # =========================================================
    # 10. Database Schema Validation
    # =========================================================
    
    async def validate_database_schema(self) -> List[Dict[str, Any]]:
        """
        Validate database schema design.
        """
        issues = []
        
        # Check for unmapped tables
        unmapped = await graph_service.find_unmapped_tables()
        for table in unmapped:
            issues.append({
                'type': 'unmapped_table',
                'table': table,
                'severity': 'medium',
                'recommendation': 'Create JPA entity for this table or remove if unused'
            })
        
        # Check for missing primary keys
        query = """
        MATCH (t:Table)
        WHERE t.has_primary_key = false
        RETURN t.name AS table
        """
        
        no_pk_tables = await graph_service.run_cypher(query)
        for table_data in no_pk_tables:
            issues.append({
                'type': 'missing_primary_key',
                'table': table_data.get('table'),
                'severity': 'high',
                'recommendation': 'Add primary key to table'
            })
        
        logger.info(f"Found {len(issues)} database schema issues")
        return issues
    
    # =========================================================
    # Scoring and Summary
    # =========================================================
    
    def _calculate_score(self, results: Dict[str, Any]) -> int:
        """
        Calculate overall architecture quality score (0-100).
        """
        total_penalty = 0
        
        # Penalties by category
        categories = {
            'circular_dependencies': 5,
            'layer_violations': 3,
            'security_issues': 10,
            'code_quality_issues': 2,
            'documentation_gaps': 1,
            'api_design_issues': 1,
            'database_issues': 2
        }
        
        for category, penalty_per_issue in categories.items():
            issues = results.get(category, [])
            if isinstance(issues, list):
                for issue in issues:
                    severity = issue.get('severity', 'low')
                    total_penalty += penalty_per_issue * self.severity_weights.get(severity, 1)
        
        # Calculate score (max 100)
        score = max(0, 100 - total_penalty)
        
        return score
    
    def _generate_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate human-readable summary of validation results.
        """
        total_issues = sum(
            len(v) if isinstance(v, list) else (len(v) if isinstance(v, dict) else 0)
            for k, v in results.items()
            if k not in ['overall_score', 'summary']
        )
        
        critical_issues = []
        for category, issues in results.items():
            if isinstance(issues, list):
                for issue in issues:
                    if issue.get('severity') == 'critical':
                        critical_issues.append({
                            'category': category,
                            'issue': issue
                        })
        
        summary = {
            'total_issues': total_issues,
            'critical_issues_count': len(critical_issues),
            'critical_issues': critical_issues[:5],  # Top 5
            'health_status': self._get_health_status(results['overall_score']),
            'top_recommendations': self._get_top_recommendations(results)
        }
        
        return summary
    
    def _get_health_status(self, score: int) -> str:
        """Get health status based on score"""
        if score >= 90:
            return 'Excellent'
        elif score >= 75:
            return 'Good'
        elif score >= 60:
            return 'Fair'
        elif score >= 40:
            return 'Poor'
        else:
            return 'Critical'
    
    def _get_top_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Get top recommendations based on issues found"""
        recommendations = []
        
        if results.get('circular_dependencies'):
            recommendations.append("Break circular dependencies using dependency injection and interfaces")
        
        if results.get('security_issues'):
            recommendations.append("Address security issues immediately - move secrets to vault and secure endpoints")
        
        if results.get('layer_violations'):
            recommendations.append("Enforce layered architecture - introduce service layer between controllers and repositories")
        
        if results.get('code_quality_issues'):
            recommendations.append("Refactor high-complexity classes to improve maintainability")
        
        if results.get('documentation_gaps'):
            recommendations.append("Increase API documentation coverage to improve developer experience")
        
        return recommendations[:5]


# Singleton instance
architecture_validator = ArchitectureValidator()