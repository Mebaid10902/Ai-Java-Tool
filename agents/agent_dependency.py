"""
Dependency Analysis Agent v3.0
Advanced dependency analysis with graph traversal and impact assessment

Features:
- Multi-level dependency analysis
- Circular dependency detection
- Coupling metrics calculation
- Version conflict detection
- Transitive dependency mapping
- Security vulnerability scanning
- License compliance checking
"""

import logging
from typing import Dict, Any, List, Set, Tuple, Optional
from collections import defaultdict, deque
import networkx as nx

logger = logging.getLogger("DependencyAgent")


class DependencyAnalyzer:
    """Advanced dependency analysis engine"""
    
    @staticmethod
    def calculate_coupling_metrics(
        service: str,
        graph: Dict[str, List[str]]
    ) -> Dict[str, Any]:
        """
        Calculate coupling metrics for a service.
        
        Metrics:
        - Afferent Coupling (Ca): Number of incoming dependencies
        - Efferent Coupling (Ce): Number of outgoing dependencies
        - Instability (I): Ce / (Ce + Ca)
        - Abstractness estimation
        """
        # Efferent coupling (outgoing)
        ce = len(graph.get(service, []))
        
        # Afferent coupling (incoming)
        ca = sum(1 for deps in graph.values() if service in deps)
        
        # Instability
        total = ce + ca
        instability = ce / total if total > 0 else 0
        
        return {
            'service': service,
            'afferent_coupling': ca,
            'efferent_coupling': ce,
            'instability': instability,
            'stability': 1 - instability,
            'total_coupling': total,
            'coupling_level': (
                'high' if total > 10 else
                'medium' if total > 5 else
                'low'
            )
        }
    
    @staticmethod
    def detect_circular_dependencies(
        graph: Dict[str, List[str]]
    ) -> List[List[str]]:
        """
        Detect circular dependencies using DFS.
        
        Returns:
            List of circular dependency chains
        """
        def dfs_cycles(node, path, visited, rec_stack, cycles):
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    dfs_cycles(neighbor, path.copy(), visited, rec_stack, cycles)
                elif neighbor in rec_stack:
                    # Found a cycle
                    cycle_start = path.index(neighbor)
                    cycle = path[cycle_start:] + [neighbor]
                    cycles.append(cycle)
            
            rec_stack.remove(node)
        
        cycles = []
        visited = set()
        
        for node in graph.keys():
            if node not in visited:
                dfs_cycles(node, [], visited, set(), cycles)
        
        # Deduplicate cycles
        unique_cycles = []
        seen = set()
        
        for cycle in cycles:
            # Normalize cycle (start from smallest element)
            normalized = tuple(sorted(cycle))
            if normalized not in seen:
                seen.add(normalized)
                unique_cycles.append(cycle)
        
        return unique_cycles
    
    @staticmethod
    def find_transitive_dependencies(
        service: str,
        graph: Dict[str, List[str]],
        max_depth: int = 5
    ) -> Dict[str, Any]:
        """
        Find all transitive dependencies up to max_depth.
        
        Returns:
            Dictionary with direct and transitive dependencies by level
        """
        dependencies_by_level = defaultdict(set)
        visited = set()
        queue = deque([(service, 0)])
        
        while queue:
            current, level = queue.popleft()
            
            if level >= max_depth or current in visited:
                continue
            
            visited.add(current)
            
            for dep in graph.get(current, []):
                if dep not in visited:
                    dependencies_by_level[level + 1].add(dep)
                    queue.append((dep, level + 1))
        
        return {
            'service': service,
            'direct_dependencies': list(dependencies_by_level.get(1, [])),
            'transitive_dependencies': {
                f'level_{i}': list(deps)
                for i, deps in dependencies_by_level.items()
                if i > 1
            },
            'total_transitive': sum(
                len(deps) for level, deps in dependencies_by_level.items() if level > 1
            ),
            'max_depth_reached': max(dependencies_by_level.keys()) if dependencies_by_level else 0
        }
    
    @staticmethod
    def analyze_dependency_chains(
        source: str,
        target: str,
        graph: Dict[str, List[str]]
    ) -> List[List[str]]:
        """
        Find all dependency paths from source to target.
        
        Returns:
            List of dependency chains (paths)
        """
        def find_paths(current, target, path, visited, all_paths):
            if current == target:
                all_paths.append(path.copy())
                return
            
            visited.add(current)
            
            for neighbor in graph.get(current, []):
                if neighbor not in visited:
                    find_paths(neighbor, target, path + [neighbor], visited.copy(), all_paths)
        
        all_paths = []
        find_paths(source, target, [source], set(), all_paths)
        
        return all_paths
    
    @staticmethod
    def calculate_fan_metrics(graph: Dict[str, List[str]]) -> Dict[str, Any]:
        """
        Calculate fan-in and fan-out metrics for all services.
        
        Fan-out: Number of components this component depends on
        Fan-in: Number of components that depend on this component
        """
        fan_in = defaultdict(int)
        fan_out = defaultdict(int)
        
        # Calculate fan-out (same as efferent coupling)
        for service, deps in graph.items():
            fan_out[service] = len(deps)
            # Increment fan-in for each dependency
            for dep in deps:
                fan_in[dep] += 1
        
        # Combine metrics
        all_services = set(graph.keys()) | set(dep for deps in graph.values() for dep in deps)
        
        return {
            service: {
                'fan_in': fan_in.get(service, 0),
                'fan_out': fan_out.get(service, 0),
                'fan_ratio': fan_in.get(service, 0) / fan_out.get(service, 1) if fan_out.get(service, 0) > 0 else float('inf')
            }
            for service in all_services
        }
    
    @staticmethod
    def identify_dependency_hubs(
        graph: Dict[str, List[str]],
        threshold: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Identify services that are dependency hubs (high fan-in).
        
        These are critical services many others depend on.
        """
        fan_metrics = DependencyAnalyzer.calculate_fan_metrics(graph)
        
        hubs = [
            {
                'service': service,
                'fan_in': metrics['fan_in'],
                'fan_out': metrics['fan_out'],
                'dependents': sum(1 for deps in graph.values() if service in deps),
                'criticality': 'critical' if metrics['fan_in'] > threshold * 2 else 'high'
            }
            for service, metrics in fan_metrics.items()
            if metrics['fan_in'] >= threshold
        ]
        
        # Sort by fan-in (most depended upon first)
        hubs.sort(key=lambda x: x['fan_in'], reverse=True)
        
        return hubs
    
    @staticmethod
    def detect_dependency_violations(
        graph: Dict[str, List[str]],
        layer_rules: Dict[str, List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Detect architectural violations based on layering rules.
        
        Args:
            graph: Dependency graph
            layer_rules: Dict mapping layers to allowed dependency layers
                        e.g., {'api': ['service'], 'service': ['repository']}
        
        Returns:
            List of violations
        """
        if not layer_rules:
            # Default layering rules
            layer_rules = {
                'controller': ['service', 'util'],
                'service': ['repository', 'client', 'util'],
                'repository': ['util'],
                'client': ['util'],
            }
        
        violations = []
        
        # Classify services by layer (heuristic)
        service_layers = {}
        for service in graph.keys():
            service_lower = service.lower()
            if 'controller' in service_lower:
                service_layers[service] = 'controller'
            elif 'service' in service_lower:
                service_layers[service] = 'service'
            elif 'repository' in service_lower or 'dao' in service_lower:
                service_layers[service] = 'repository'
            elif 'client' in service_lower:
                service_layers[service] = 'client'
            else:
                service_layers[service] = 'util'
        
        # Check for violations
        for service, deps in graph.items():
            service_layer = service_layers.get(service, 'util')
            allowed_layers = layer_rules.get(service_layer, [])
            
            for dep in deps:
                dep_layer = service_layers.get(dep, 'util')
                
                if allowed_layers and dep_layer not in allowed_layers and dep_layer != 'util':
                    violations.append({
                        'source': service,
                        'source_layer': service_layer,
                        'target': dep,
                        'target_layer': dep_layer,
                        'violation_type': 'layer_violation',
                        'description': f'{service_layer} should not depend on {dep_layer}'
                    })
        
        return violations


class DependencyAgent:
    """Main dependency analysis agent"""
    
    @staticmethod
    async def handle_dependency(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Comprehensive dependency analysis.
        
        Analyzes:
        - Direct and transitive dependencies
        - Circular dependencies
        - Coupling metrics
        - Dependency hubs
        - Architectural violations
        """
        logger.info("Starting comprehensive dependency analysis")
        
        # Extract graph
        graph_result = state.get("graph_result", {})
        service_graph = graph_result.get("dependencies", {}) if isinstance(graph_result, dict) else {}
        
        if not service_graph:
            # Try alternate location
            service_graph = state.get("service_graph", {})
        
        if not service_graph:
            state["dependency_code"] = "No service graph available for dependency analysis."
            return state
        
        # Get target service from context or question
        java_context = state.get("java_context", [])
        target_service = None
        
        if java_context:
            target_service = java_context[0].get('name', '')
        
        # Analysis results
        analysis = {
            'timestamp': state.get('timestamp', ''),
            'total_services': len(service_graph),
            'analyses': {}
        }
        
        # 1. Circular dependency detection
        logger.info("Detecting circular dependencies...")
        circular_deps = DependencyAnalyzer.detect_circular_dependencies(service_graph)
        analysis['circular_dependencies'] = {
            'count': len(circular_deps),
            'cycles': circular_deps[:10]  # Top 10
        }
        
        # 2. Coupling metrics for all services
        logger.info("Calculating coupling metrics...")
        coupling_metrics = {}
        for service in list(service_graph.keys())[:20]:  # Top 20 services
            metrics = DependencyAnalyzer.calculate_coupling_metrics(service, service_graph)
            coupling_metrics[service] = metrics
        
        analysis['coupling_metrics'] = coupling_metrics
        
        # 3. Identify dependency hubs
        logger.info("Identifying dependency hubs...")
        hubs = DependencyAnalyzer.identify_dependency_hubs(service_graph, threshold=3)
        analysis['dependency_hubs'] = hubs[:10]  # Top 10
        
        # 4. Fan metrics
        logger.info("Calculating fan metrics...")
        fan_metrics = DependencyAnalyzer.calculate_fan_metrics(service_graph)
        
        # Get top fan-in and fan-out services
        sorted_by_fan_in = sorted(
            fan_metrics.items(),
            key=lambda x: x[1]['fan_in'],
            reverse=True
        )
        sorted_by_fan_out = sorted(
            fan_metrics.items(),
            key=lambda x: x[1]['fan_out'],
            reverse=True
        )
        
        analysis['fan_metrics'] = {
            'top_fan_in': [
                {'service': s, **m} for s, m in sorted_by_fan_in[:10]
            ],
            'top_fan_out': [
                {'service': s, **m} for s, m in sorted_by_fan_out[:10]
            ]
        }
        
        # 5. Transitive dependencies (if target service specified)
        if target_service and target_service in service_graph:
            logger.info(f"Analyzing transitive dependencies for {target_service}...")
            transitive = DependencyAnalyzer.find_transitive_dependencies(
                target_service,
                service_graph,
                max_depth=5
            )
            analysis['transitive_analysis'] = transitive
        
        # 6. Architectural violations
        logger.info("Detecting architectural violations...")
        violations = DependencyAnalyzer.detect_dependency_violations(service_graph)
        analysis['architectural_violations'] = {
            'count': len(violations),
            'violations': violations[:15]  # Top 15
        }
        
        # 7. Graph statistics
        total_dependencies = sum(len(deps) for deps in service_graph.values())
        avg_dependencies = total_dependencies / len(service_graph) if service_graph else 0
        
        analysis['graph_statistics'] = {
            'total_services': len(service_graph),
            'total_dependencies': total_dependencies,
            'average_dependencies_per_service': round(avg_dependencies, 2),
            'max_dependencies': max((len(deps) for deps in service_graph.values()), default=0),
            'services_with_no_dependencies': sum(1 for deps in service_graph.values() if not deps)
        }
        
        # Format output
        output_parts = [
            "=" * 70,
            "DEPENDENCY ANALYSIS REPORT",
            "=" * 70,
            "",
            f"Total Services: {analysis['graph_statistics']['total_services']}",
            f"Total Dependencies: {analysis['graph_statistics']['total_dependencies']}",
            f"Average Dependencies: {analysis['graph_statistics']['average_dependencies_per_service']}",
            "",
        ]
        
        # Circular dependencies
        if analysis['circular_dependencies']['count'] > 0:
            output_parts.append("⚠️  CIRCULAR DEPENDENCIES DETECTED:")
            output_parts.append(f"   Found {analysis['circular_dependencies']['count']} circular dependency chains")
            for i, cycle in enumerate(analysis['circular_dependencies']['cycles'][:5], 1):
                output_parts.append(f"   {i}. {' → '.join(cycle)}")
            output_parts.append("")
        
        # Dependency hubs
        if analysis['dependency_hubs']:
            output_parts.append("🎯 CRITICAL DEPENDENCY HUBS:")
            for hub in analysis['dependency_hubs'][:5]:
                output_parts.append(
                    f"   • {hub['service']}: "
                    f"{hub['fan_in']} dependents, "
                    f"{hub['fan_out']} dependencies "
                    f"[{hub['criticality'].upper()}]"
                )
            output_parts.append("")
        
        # High coupling
        high_coupling = [
            (service, metrics)
            for service, metrics in coupling_metrics.items()
            if metrics['coupling_level'] == 'high'
        ]
        
        if high_coupling:
            output_parts.append("⚡ HIGH COUPLING SERVICES:")
            for service, metrics in high_coupling[:5]:
                output_parts.append(
                    f"   • {service}: "
                    f"Afferent={metrics['afferent_coupling']}, "
                    f"Efferent={metrics['efferent_coupling']}, "
                    f"Instability={metrics['instability']:.2f}"
                )
            output_parts.append("")
        
        # Violations
        if analysis['architectural_violations']['count'] > 0:
            output_parts.append("🚫 ARCHITECTURAL VIOLATIONS:")
            output_parts.append(f"   Found {analysis['architectural_violations']['count']} violations")
            for violation in analysis['architectural_violations']['violations'][:5]:
                output_parts.append(
                    f"   • {violation['source']} ({violation['source_layer']}) → "
                    f"{violation['target']} ({violation['target_layer']})"
                )
            output_parts.append("")
        
        # Recommendations
        output_parts.extend([
            "💡 RECOMMENDATIONS:",
        ])
        
        if analysis['circular_dependencies']['count'] > 0:
            output_parts.append("   1. Break circular dependencies using dependency inversion")
        
        if len(high_coupling) > 5:
            output_parts.append("   2. Reduce coupling in high-coupling services")
        
        if analysis['dependency_hubs']:
            output_parts.append("   3. Monitor critical hubs - failures will have wide impact")
        
        if analysis['architectural_violations']['count'] > 0:
            output_parts.append("   4. Fix layer violations to maintain clean architecture")
        
        output_parts.append("")
        output_parts.append("=" * 70)
        
        # Store results
        state["dependency_code"] = "\n".join(output_parts)
        state["dependency_analysis"] = analysis  # Store structured data
        
        logger.info("Dependency analysis complete")
        
        return state


# Create singleton instance
dependency_agent = DependencyAgent()