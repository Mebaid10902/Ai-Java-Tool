"""
Enterprise Hallucination Detection System v3.0
Advanced detection of AI hallucinations and fabricated information

Features:
- Multi-pattern hallucination detection
- Context-aware validation
- Confidence scoring
- Entity verification
- Cross-reference checking
- Statistical anomaly detection
"""

import re
import logging
from typing import Dict, Any, List, Set, Tuple, Optional
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import json

logger = logging.getLogger("HallucinationDetector")


class HallucinationType:
    """Classification of hallucination types"""
    INVENTED_SERVICE = "invented_service"
    INVENTED_CLASS = "invented_class"
    INVENTED_METHOD = "invented_method"
    INVENTED_METRIC = "invented_metric"
    INVENTED_LOG = "invented_log"
    FABRICATED_RELATIONSHIP = "fabricated_relationship"
    INCORRECT_DEPENDENCY = "incorrect_dependency"
    FALSE_INTEGRATION = "false_integration"
    UNSUPPORTED_CLAIM = "unsupported_claim"
    STATISTICAL_ANOMALY = "statistical_anomaly"


class ConfidenceLevel:
    """Confidence levels for detections"""
    CERTAIN = 1.0  # 100% certain it's a hallucination
    HIGH = 0.8     # Very likely hallucination
    MEDIUM = 0.6   # Probably hallucination
    LOW = 0.4      # Possibly hallucination
    UNCERTAIN = 0.2  # Uncertain


class HallucinationDetector:
    """
    Advanced hallucination detection for enterprise AI systems.
    Validates LLM outputs against provided context.
    """
    
    # Common service naming patterns
    SERVICE_PATTERNS = [
        r'\b[A-Z][a-zA-Z0-9]*Service\b',
        r'\b[A-Z][a-zA-Z0-9]*Controller\b',
        r'\b[A-Z][a-zA-Z0-9]*Repository\b',
        r'\b[A-Z][a-zA-Z0-9]*Manager\b',
        r'\b[A-Z][a-zA-Z0-9]*Handler\b',
        r'\b[A-Z][a-zA-Z0-9]*Provider\b',
        r'\b[A-Z][a-zA-Z0-9]*Client\b',
    ]
    
    # Common method patterns
    METHOD_PATTERNS = [
        r'\b(?:get|set|find|create|update|delete|save|process|handle)[A-Z][a-zA-Z0-9]*\(',
        r'\b[a-z][a-zA-Z0-9]*\(\)',
    ]
    
    # Metric patterns
    METRIC_PATTERNS = [
        r'\b\d+(?:\.\d+)?\s*(?:ms|sec|seconds?|min|minutes?)\b',
        r'\b\d+(?:\.\d+)?\s*(?:%|percent)\b',
        r'\b\d+(?:\.\d+)?\s*(?:MB|GB|KB|bytes?)\b',
        r'\b\d+(?:\.\d+)?\s*(?:QPS|TPS|RPS)\b',
    ]
    
    @staticmethod
    def detect_hallucinations(
        response_text: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Comprehensive hallucination detection.
        
        Args:
            response_text: LLM response to analyze
            context: Full context including services, classes, logs, etc.
        
        Returns:
            List of detected hallucinations with confidence scores
        """
        hallucinations = []
        
        # Extract context elements
        graph_services = HallucinationDetector._extract_services(context)
        java_classes = HallucinationDetector._extract_classes(context)
        java_methods = HallucinationDetector._extract_methods(context)
        log_entries = HallucinationDetector._extract_log_entries(context)
        dependencies = HallucinationDetector._extract_dependencies(context)
        
        # Detect invented services
        hallucinations.extend(
            HallucinationDetector.detect_unknown_services(
                response_text, graph_services
            )
        )
        
        # Detect invented classes
        hallucinations.extend(
            HallucinationDetector.detect_unknown_classes(
                response_text, java_classes
            )
        )
        
        # Detect invented methods
        hallucinations.extend(
            HallucinationDetector.detect_unknown_methods(
                response_text, java_methods, java_classes
            )
        )
        
        # Detect fabricated dependencies
        hallucinations.extend(
            HallucinationDetector.detect_fabricated_dependencies(
                response_text, dependencies
            )
        )
        
        # Detect unsupported metrics
        hallucinations.extend(
            HallucinationDetector.detect_unsupported_metrics(
                response_text, context
            )
        )
        
        # Detect fabricated log references
        hallucinations.extend(
            HallucinationDetector.detect_fabricated_logs(
                response_text, log_entries
            )
        )
        
        # Detect unsupported claims
        hallucinations.extend(
            HallucinationDetector.detect_unsupported_claims(
                response_text, context
            )
        )
        
        # Sort by confidence (highest first)
        hallucinations.sort(key=lambda x: x['confidence'], reverse=True)
        
        logger.info(f"Detected {len(hallucinations)} potential hallucinations")
        
        return hallucinations
    
    @staticmethod
    def detect_unknown_services(
        response_text: str,
        graph_services: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Detect service names in response not present in service graph.
        
        Args:
            response_text: LLM response
            graph_services: List of known services from graph
        
        Returns:
            List of hallucination detections
        """
        hallucinations = []
        graph_services_set = set(graph_services)
        
        # Extract all service-like names from response (use list comprehension)
        detected_services = set()
        for pattern_str in HallucinationDetector.SERVICE_PATTERNS:
            pattern = re.compile(pattern_str)
            matches = pattern.findall(response_text)
            detected_services.update(matches)
        
        # Find services not in graph
        for service in detected_services:
            if service not in graph_services_set:
                # Check if it's a close match (typo)
                close_matches = HallucinationDetector._find_close_matches(
                    service, graph_services, threshold=0.85
                )
                
                confidence = ConfidenceLevel.HIGH
                if close_matches:
                    confidence = ConfidenceLevel.MEDIUM
                
                hallucinations.append({
                    'type': HallucinationType.INVENTED_SERVICE,
                    'entity': service,
                    'confidence': confidence,
                    'description': f"Service '{service}' not found in service graph",
                    'context_snippet': HallucinationDetector._extract_snippet(
                        response_text, service
                    ),
                    'suggestions': close_matches,
                    'severity': 'HIGH' if confidence >= ConfidenceLevel.HIGH else 'MEDIUM'
                })
        
        return hallucinations
    
    @staticmethod
    def detect_unknown_classes(
        response_text: str,
        java_classes: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Detect class names in response not present in Java context.
        
        Args:
            response_text: LLM response
            java_classes: List of known Java classes
        
        Returns:
            List of hallucination detections
        """
        hallucinations = []
        java_classes_set = set(java_classes)
        
        # Extract class-like names (PascalCase)
        class_pattern = r'\b[A-Z][a-zA-Z0-9]*(?:Controller|Service|Repository|Manager|Handler|Provider|Client|Entity|DTO|Model|Exception|Config|Util|Helper)\b'
        detected_classes = set(re.findall(class_pattern, response_text))
        
        for class_name in detected_classes:
            if class_name not in java_classes_set:
                close_matches = HallucinationDetector._find_close_matches(
                    class_name, java_classes, threshold=0.85
                )
                
                confidence = ConfidenceLevel.HIGH if not close_matches else ConfidenceLevel.MEDIUM
                
                hallucinations.append({
                    'type': HallucinationType.INVENTED_CLASS,
                    'entity': class_name,
                    'confidence': confidence,
                    'description': f"Class '{class_name}' not found in Java context",
                    'context_snippet': HallucinationDetector._extract_snippet(
                        response_text, class_name
                    ),
                    'suggestions': close_matches,
                    'severity': 'MEDIUM'
                })
        
        return hallucinations
    
    @staticmethod
    def detect_unknown_methods(
        response_text: str,
        java_methods: List[str],
        java_classes: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Detect method names in response not present in Java context.
        
        Args:
            response_text: LLM response
            java_methods: List of known methods
            java_classes: List of known classes for context
        
        Returns:
            List of hallucination detections
        """
        hallucinations = []
        java_methods_set = set(java_methods)
        
        # Extract method calls (compile patterns for performance)
        detected_methods = set()
        for pattern_str in HallucinationDetector.METHOD_PATTERNS:
            pattern = re.compile(pattern_str)
            matches = pattern.findall(response_text)
            # Clean up matches (remove parentheses)
            detected_methods.update([m.replace('()', '').replace('(', '') for m in matches])
        
        for method in detected_methods:
            if method and method not in java_methods_set:
                # Lower confidence if it's a common method name
                common_methods = {'toString', 'equals', 'hashCode', 'getId', 'setId', 
                                'getName', 'setName', 'getValue', 'setValue'}
                
                if method in common_methods:
                    confidence = ConfidenceLevel.LOW
                else:
                    confidence = ConfidenceLevel.MEDIUM
                
                hallucinations.append({
                    'type': HallucinationType.INVENTED_METHOD,
                    'entity': method,
                    'confidence': confidence,
                    'description': f"Method '{method}' not found in Java context",
                    'context_snippet': HallucinationDetector._extract_snippet(
                        response_text, method
                    ),
                    'severity': 'LOW' if confidence < ConfidenceLevel.MEDIUM else 'MEDIUM'
                })
        
        return hallucinations
    
    @staticmethod
    def detect_fabricated_dependencies(
        response_text: str,
        dependencies: Dict[str, List[str]]
    ) -> List[Dict[str, Any]]:
        """
        Detect fabricated dependency relationships.
        
        Args:
            response_text: LLM response
            dependencies: Known dependency graph
        
        Returns:
            List of hallucination detections
        """
        hallucinations = []
        
        # Pattern: "Service A depends on Service B"
        dependency_patterns = [
            r'(\w+Service)\s+(?:depends on|calls|uses|integrates with)\s+(\w+Service)',
            r'(\w+Service)\s+→\s+(\w+Service)',
        ]
        
        for pattern in dependency_patterns:
            matches = re.findall(pattern, response_text, re.IGNORECASE)
            
            for source, target in matches:
                # Check if this dependency exists
                if source in dependencies:
                    if target not in dependencies[source]:
                        hallucinations.append({
                            'type': HallucinationType.INCORRECT_DEPENDENCY,
                            'entity': f"{source} → {target}",
                            'confidence': ConfidenceLevel.HIGH,
                            'description': f"Dependency '{source} → {target}' not found in graph",
                            'context_snippet': HallucinationDetector._extract_snippet(
                                response_text, f"{source}.*{target}"
                            ),
                            'actual_dependencies': dependencies.get(source, [])[:5],
                            'severity': 'HIGH'
                        })
                elif source not in dependencies:
                    # Source service itself might be invented
                    pass  # Already caught by service detection
        
        return hallucinations
    
    @staticmethod
    def detect_unsupported_metrics(
        response_text: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Detect metrics mentioned without supporting data.
        
        Args:
            response_text: LLM response
            context: Full context
        
        Returns:
            List of hallucination detections
        """
        hallucinations = []
        
        # Extract metrics from response
        detected_metrics = []
        for pattern_str in HallucinationDetector.METRIC_PATTERNS:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            matches = pattern.findall(response_text)
            detected_metrics.extend(matches)
        
        # Check if we have metric data in context
        has_metrics = bool(context.get('metrics') or context.get('log_analysis', {}).get('metrics'))
        
        if detected_metrics and not has_metrics:
            # Metrics mentioned but no metric data in context
            hallucinations.append({
                'type': HallucinationType.INVENTED_METRIC,
                'entity': f"{len(detected_metrics)} metric(s)",
                'confidence': ConfidenceLevel.HIGH,
                'description': "Response contains specific metrics without supporting data in context",
                'metrics': detected_metrics[:5],
                'severity': 'HIGH'
            })
        
        return hallucinations
    
    @staticmethod
    def detect_fabricated_logs(
        response_text: str,
        log_entries: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Detect fabricated log references.
        
        Args:
            response_text: LLM response
            log_entries: Actual log entries from context
        
        Returns:
            List of hallucination detections
        """
        hallucinations = []
        
        # Pattern for log references
        log_patterns = [
            r'(?:log shows?|logs? indicates?|logged as):\s*["\']([^"\']+)["\']',
            r'(?:ERROR|WARN|INFO|DEBUG):\s*([^\n]+)',
        ]
        
        referenced_logs = []
        for pattern in log_patterns:
            matches = re.findall(pattern, response_text, re.IGNORECASE)
            referenced_logs.extend(matches)
        
        if referenced_logs and not log_entries:
            # References logs but no logs in context
            hallucinations.append({
                'type': HallucinationType.INVENTED_LOG,
                'entity': f"{len(referenced_logs)} log reference(s)",
                'confidence': ConfidenceLevel.CERTAIN,
                'description': "Response references specific logs but no log data provided in context",
                'severity': 'CRITICAL'
            })
        elif referenced_logs and log_entries:
            # Check if referenced logs match actual logs
            log_messages = [entry.get('message', '') for entry in log_entries]
            
            for ref_log in referenced_logs:
                # Check for similarity
                max_similarity = max(
                    [SequenceMatcher(None, ref_log.lower(), msg.lower()).ratio() 
                     for msg in log_messages],
                    default=0
                )
                
                if max_similarity < 0.6:  # Less than 60% similar
                    hallucinations.append({
                        'type': HallucinationType.INVENTED_LOG,
                        'entity': ref_log[:100],
                        'confidence': ConfidenceLevel.HIGH,
                        'description': "Referenced log entry not found in provided logs",
                        'context_snippet': HallucinationDetector._extract_snippet(
                            response_text, ref_log[:50]
                        ),
                        'severity': 'HIGH'
                    })
        
        return hallucinations
    
    @staticmethod
    def detect_unsupported_claims(
        response_text: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Detect claims made without supporting evidence in context.
        
        Args:
            response_text: LLM response
            context: Full context
        
        Returns:
            List of hallucination detections
        """
        hallucinations = []
        
        # Patterns for strong claims
        claim_patterns = [
            r'(?:definitely|certainly|always|never)\s+(?:causes?|results? in|leads to)\s+([^.]+)',
            r'(?:the root cause is|caused by|due to)\s+([^.]+)',
            r'(?:will|must)\s+(?:fix|resolve|solve)\s+([^.]+)',
        ]
        
        claims = []
        for pattern in claim_patterns:
            matches = re.findall(pattern, response_text, re.IGNORECASE)
            claims.extend(matches)
        
        # Check if we have sufficient data to support these claims
        has_detailed_logs = bool(context.get('log_analysis') or context.get('log_context'))
        has_code_context = bool(context.get('java_context'))
        has_metrics = bool(context.get('metrics'))
        
        data_richness = sum([has_detailed_logs, has_code_context, has_metrics])
        
        if claims and data_richness < 2:
            # Strong claims with limited supporting data
            hallucinations.append({
                'type': HallucinationType.UNSUPPORTED_CLAIM,
                'entity': f"{len(claims)} strong claim(s)",
                'confidence': ConfidenceLevel.MEDIUM,
                'description': "Response makes definitive claims with limited supporting evidence",
                'claims': claims[:3],
                'available_data': {
                    'logs': has_detailed_logs,
                    'code': has_code_context,
                    'metrics': has_metrics
                },
                'severity': 'MEDIUM'
            })
        
        return hallucinations
    
    @staticmethod
    def _extract_services(context: Dict[str, Any]) -> List[str]:
        """Extract service names from context"""
        services = set()
        
        # From service graph
        if 'service_graph' in context:
            services.update(context['service_graph'].keys())
            for deps in context['service_graph'].values():
                services.update(deps)
        
        # From graph result
        if 'graph_result' in context:
            if 'services' in context['graph_result']:
                services.update(context['graph_result']['services'])
        
        return list(services)
    
    @staticmethod
    def _extract_classes(context: Dict[str, Any]) -> List[str]:
        """Extract class names from context"""
        classes = set()
        
        if 'java_context' in context:
            for item in context['java_context']:
                if 'name' in item:
                    classes.add(item['name'])
        
        return list(classes)
    
    @staticmethod
    def _extract_methods(context: Dict[str, Any]) -> List[str]:
        """Extract method names from context"""
        methods = set()
        
        if 'java_context' in context:
            for item in context['java_context']:
                if 'methods' in item:
                    methods.update(item['methods'])
        
        return list(methods)
    
    @staticmethod
    def _extract_log_entries(context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract log entries from context"""
        logs = []
        
        if 'log_context' in context:
            logs.extend(context['log_context'])
        
        if 'log_analysis' in context:
            if 'entries' in context['log_analysis']:
                logs.extend(context['log_analysis']['entries'])
        
        return logs
    
    @staticmethod
    def _extract_dependencies(context: Dict[str, Any]) -> Dict[str, List[str]]:
        """Extract dependency graph from context"""
        return context.get('service_graph', {})
    
    @staticmethod
    def _find_close_matches(
        target: str,
        candidates: List[str],
        threshold: float = 0.8
    ) -> List[str]:
        """
        Find close matches using fuzzy string matching.
        
        Args:
            target: String to match
            candidates: List of candidate strings
            threshold: Similarity threshold (0-1)
        
        Returns:
            List of close matches
        """
        matches = []
        
        for candidate in candidates:
            similarity = SequenceMatcher(None, target.lower(), candidate.lower()).ratio()
            if similarity >= threshold:
                matches.append(candidate)
        
        return matches[:3]  # Return top 3
    
    @staticmethod
    def _extract_snippet(text: str, search_term: str, context_chars: int = 100) -> str:
        """
        Extract snippet of text around search term.
        
        Args:
            text: Full text
            search_term: Term to find
            context_chars: Characters of context on each side
        
        Returns:
            Text snippet
        """
        try:
            # Handle regex patterns
            if '.*' in search_term or '[' in search_term:
                match = re.search(search_term, text, re.IGNORECASE)
                if match:
                    pos = match.start()
                else:
                    return ""
            else:
                pos = text.lower().find(search_term.lower())
            
            if pos == -1:
                return ""
            
            # Safe bounds calculation
            search_len = len(search_term) if not ('.*' in search_term or '[' in search_term) else 0
            start = max(0, pos - context_chars)
            end = min(len(text), pos + search_len + context_chars)
            
            # Validate indices before slicing
            if start >= len(text) or end <= start:
                return ""
            
            snippet = text[start:end]
            if start > 0:
                snippet = "..." + snippet
            if end < len(text):
                snippet = snippet + "..."
            
            return snippet
            
        except Exception as e:
            logger.warning(f"Snippet extraction failed for '{search_term[:20]}...': {e}")
            return ""
    
    @staticmethod
    def generate_report(hallucinations: List[Dict[str, Any]]) -> str:
        """
        Generate human-readable report of hallucinations.
        
        Args:
            hallucinations: List of detected hallucinations
        
        Returns:
            Formatted report
        """
        if not hallucinations:
            return "✓ No hallucinations detected. Response appears grounded in context."
        
        report_lines = [
            "=" * 70,
            f"HALLUCINATION DETECTION REPORT",
            f"Total Detections: {len(hallucinations)}",
            "=" * 70,
            ""
        ]
        
        # Group by severity
        by_severity = defaultdict(list)
        for h in hallucinations:
            by_severity[h['severity']].append(h)
        
        for severity in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']:
            if severity in by_severity:
                report_lines.append(f"\n{severity} SEVERITY ({len(by_severity[severity])} items):")
                report_lines.append("-" * 70)
                
                for h in by_severity[severity]:
                    report_lines.append(f"\n  Type: {h['type']}")
                    report_lines.append(f"  Entity: {h['entity']}")
                    report_lines.append(f"  Confidence: {h['confidence']:.0%}")
                    report_lines.append(f"  Description: {h['description']}")
                    
                    if 'suggestions' in h and h['suggestions']:
                        report_lines.append(f"  Suggestions: {', '.join(h['suggestions'])}")
                    
                    if 'context_snippet' in h and h['context_snippet']:
                        report_lines.append(f"  Context: {h['context_snippet']}")
        
        return "\n".join(report_lines)


# Convenience function
def detect_hallucinations(response: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Detect hallucinations in response"""
    return HallucinationDetector.detect_hallucinations(response, context)