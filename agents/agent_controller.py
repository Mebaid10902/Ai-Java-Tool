"""
Controller Flow Analysis Agent v3.0
Advanced REST API and controller flow analysis

Features:
- Endpoint mapping and documentation
- Request/response flow analysis
- Authentication/authorization tracking
- Rate limiting detection
- Error handling analysis
- Integration point identification
- API versioning detection
"""

import logging
import re
from typing import Dict, Any, List, Optional, Set
from collections import defaultdict

logger = logging.getLogger("ControllerAgent")


class EndpointAnalyzer:
    """Analyzes REST endpoints and controller flows"""
    
    # HTTP method patterns
    HTTP_METHODS = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']
    
    @staticmethod
    def extract_endpoints_from_context(
        java_context: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Extract REST endpoints from Java controller context.
        """
        endpoints = []
        
        for ctx in java_context:
            if ctx.get('type') != 'controller':
                continue
            
            class_name = ctx.get('name', '')
            package = ctx.get('package', '')
            preview = ctx.get('preview', '')
            
            # Extract base path from class-level @RequestMapping
            base_path = EndpointAnalyzer._extract_base_path(preview)
            
            # Extract method-level endpoints
            method_endpoints = EndpointAnalyzer._extract_method_endpoints(
                preview,
                class_name,
                base_path
            )
            
            endpoints.extend(method_endpoints)
        
        return endpoints
    
    @staticmethod
    def _extract_base_path(code: str) -> str:
        """Extract base path from controller class annotation"""
        # Match @RequestMapping("/api/v1/users")
        patterns = [
            r'@RequestMapping\s*\(\s*["\']([^"\']+)["\']',
            r'@RequestMapping\s*\(\s*path\s*=\s*["\']([^"\']+)["\']',
            r'@RequestMapping\s*\(\s*value\s*=\s*["\']([^"\']+)["\']',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, code)
            if match:
                return match.group(1)
        
        return ""
    
    @staticmethod
    def _extract_method_endpoints(
        code: str,
        class_name: str,
        base_path: str
    ) -> List[Dict[str, Any]]:
        """Extract endpoints from controller methods"""
        endpoints = []
        
        # Pattern for method annotations and signatures
        # Matches @GetMapping, @PostMapping, etc.
        mapping_pattern = r'@(Get|Post|Put|Delete|Patch)Mapping\s*\((.*?)\)\s+(?:public|private|protected)?\s+\w+\s+(\w+)\s*\('
        
        for match in re.finditer(mapping_pattern, code, re.DOTALL):
            http_method = match.group(1).upper()
            annotation_params = match.group(2)
            method_name = match.group(3)
            
            # Extract path
            path = EndpointAnalyzer._extract_path_from_annotation(annotation_params)
            full_path = f"{base_path}{path}".replace('//', '/')
            
            # Extract other metadata
            endpoint = {
                'path': full_path,
                'method': http_method,
                'handler': method_name,
                'controller': class_name,
                'produces': EndpointAnalyzer._extract_produces(annotation_params),
                'consumes': EndpointAnalyzer._extract_consumes(annotation_params),
            }
            
            endpoints.append(endpoint)
        
        # Also check @RequestMapping with method parameter
        request_mapping_pattern = r'@RequestMapping\s*\((.*?)\)\s+(?:public|private|protected)?\s+\w+\s+(\w+)\s*\('
        
        for match in re.finditer(request_mapping_pattern, code, re.DOTALL):
            annotation_params = match.group(1)
            method_name = match.group(2)
            
            # Extract method
            http_method = EndpointAnalyzer._extract_method_from_annotation(annotation_params)
            if not http_method:
                http_method = 'GET'  # Default
            
            # Extract path
            path = EndpointAnalyzer._extract_path_from_annotation(annotation_params)
            full_path = f"{base_path}{path}".replace('//', '/')
            
            endpoint = {
                'path': full_path,
                'method': http_method,
                'handler': method_name,
                'controller': class_name,
                'produces': EndpointAnalyzer._extract_produces(annotation_params),
                'consumes': EndpointAnalyzer._extract_consumes(annotation_params),
            }
            
            endpoints.append(endpoint)
        
        return endpoints
    
    @staticmethod
    def _extract_path_from_annotation(params: str) -> str:
        """Extract path from annotation parameters"""
        patterns = [
            r'["\']([^"\']+)["\']',  # Simple string
            r'path\s*=\s*["\']([^"\']+)["\']',
            r'value\s*=\s*["\']([^"\']+)["\']',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, params)
            if match:
                return match.group(1)
        
        return "/"
    
    @staticmethod
    def _extract_method_from_annotation(params: str) -> Optional[str]:
        """Extract HTTP method from RequestMapping annotation"""
        match = re.search(r'method\s*=\s*RequestMethod\.(\w+)', params)
        if match:
            return match.group(1).upper()
        return None
    
    @staticmethod
    def _extract_produces(params: str) -> List[str]:
        """Extract produces media types"""
        match = re.search(r'produces\s*=\s*["\']([^"\']+)["\']', params)
        if match:
            return [match.group(1)]
        return ['application/json']  # Default
    
    @staticmethod
    def _extract_consumes(params: str) -> List[str]:
        """Extract consumes media types"""
        match = re.search(r'consumes\s*=\s*["\']([^"\']+)["\']', params)
        if match:
            return [match.group(1)]
        return ['application/json']  # Default
    
    @staticmethod
    def analyze_authentication(
        java_context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze authentication and authorization patterns.
        """
        auth_info = {
            'secured_endpoints': 0,
            'auth_methods': set(),
            'role_based_access': [],
            'public_endpoints': 0
        }
        
        for ctx in java_context:
            preview = ctx.get('preview', '')
            
            # Check for security annotations
            if '@Secured' in preview or '@PreAuthorize' in preview or '@RolesAllowed' in preview:
                auth_info['secured_endpoints'] += 1
                
                # Extract roles
                role_matches = re.findall(r'hasRole\(["\']([^"\']+)["\']\)', preview)
                auth_info['role_based_access'].extend(role_matches)
            
            # Check authentication methods
            if '@Secured' in preview:
                auth_info['auth_methods'].add('@Secured')
            if '@PreAuthorize' in preview:
                auth_info['auth_methods'].add('@PreAuthorize')
            if '@RolesAllowed' in preview:
                auth_info['auth_methods'].add('@RolesAllowed')
            if 'SecurityContext' in preview:
                auth_info['auth_methods'].add('SecurityContext')
            if 'JWT' in preview or 'JwtToken' in preview:
                auth_info['auth_methods'].add('JWT')
            
            # Check for public endpoints
            if '@PermitAll' in preview or 'permitAll' in preview:
                auth_info['public_endpoints'] += 1
        
        auth_info['auth_methods'] = list(auth_info['auth_methods'])
        auth_info['unique_roles'] = list(set(auth_info['role_based_access']))
        
        return auth_info
    
    @staticmethod
    def detect_rate_limiting(
        java_context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Detect rate limiting implementation.
        """
        rate_limit_info = {
            'has_rate_limiting': False,
            'methods': [],
            'endpoints_with_limits': 0
        }
        
        for ctx in java_context:
            preview = ctx.get('preview', '')
            
            # Check for rate limiting annotations/patterns
            if any(pattern in preview for pattern in [
                '@RateLimiter',
                '@RateLimit',
                'RateLimiter',
                'Bucket4j',
                'Guava RateLimiter'
            ]):
                rate_limit_info['has_rate_limiting'] = True
                rate_limit_info['endpoints_with_limits'] += 1
                
                if '@RateLimiter' in preview or '@RateLimit' in preview:
                    rate_limit_info['methods'].append('annotation-based')
                if 'Bucket4j' in preview:
                    rate_limit_info['methods'].append('Bucket4j')
                if 'RateLimiter.create' in preview:
                    rate_limit_info['methods'].append('Guava')
        
        rate_limit_info['methods'] = list(set(rate_limit_info['methods']))
        
        return rate_limit_info
    
    @staticmethod
    def analyze_error_handling(
        java_context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze error handling patterns in controllers.
        """
        error_handling = {
            'has_global_handler': False,
            'has_controller_advice': False,
            'exception_handlers': [],
            'custom_exceptions': []
        }
        
        for ctx in java_context:
            preview = ctx.get('preview', '')
            class_name = ctx.get('name', '')
            
            # Check for global error handling
            if '@ControllerAdvice' in preview or '@RestControllerAdvice' in preview:
                error_handling['has_controller_advice'] = True
                error_handling['has_global_handler'] = True
            
            # Find exception handler methods
            exception_handler_pattern = r'@ExceptionHandler\s*\(\s*(\w+)\.class\s*\)'
            for match in re.finditer(exception_handler_pattern, preview):
                exception_class = match.group(1)
                error_handling['exception_handlers'].append({
                    'exception': exception_class,
                    'handler_class': class_name
                })
            
            # Find custom exceptions
            if 'Exception' in class_name and class_name not in ['Exception', 'RuntimeException']:
                error_handling['custom_exceptions'].append(class_name)
        
        return error_handling
    
    @staticmethod
    def group_endpoints_by_resource(
        endpoints: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Group endpoints by resource (first path segment).
        """
        resources = defaultdict(list)
        
        for endpoint in endpoints:
            path = endpoint['path']
            # Extract resource (e.g., /api/v1/users -> users)
            parts = [p for p in path.split('/') if p and p not in ['api', 'v1', 'v2']]
            resource = parts[0] if parts else 'root'
            
            resources[resource].append(endpoint)
        
        return dict(resources)


class ControllerAgent:
    """Main controller flow analysis agent"""
    
    @staticmethod
    async def handle_controller(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Comprehensive controller and API flow analysis.
        """
        logger.info("Starting controller flow analysis")
        
        java_context = state.get("java_context", [])
        
        if not java_context:
            state["controller_flow"] = "No controller context available for analysis."
            return state
        
        # Extract endpoints
        logger.info("Extracting REST endpoints...")
        endpoints = EndpointAnalyzer.extract_endpoints_from_context(java_context)
        
        # Analyze authentication
        logger.info("Analyzing authentication...")
        auth_info = EndpointAnalyzer.analyze_authentication(java_context)
        
        # Detect rate limiting
        logger.info("Detecting rate limiting...")
        rate_limit_info = EndpointAnalyzer.detect_rate_limiting(java_context)
        
        # Analyze error handling
        logger.info("Analyzing error handling...")
        error_handling = EndpointAnalyzer.analyze_error_handling(java_context)
        
        # Group by resource
        resources = EndpointAnalyzer.group_endpoints_by_resource(endpoints)
        
        # Get HTTP integrations if available
        http_calls = state.get("http_calls", [])
        
        # Build output
        output_parts = [
            "=" * 70,
            "CONTROLLER & API FLOW ANALYSIS",
            "=" * 70,
            "",
        ]
        
        # Summary
        output_parts.extend([
            "📊 SUMMARY:",
            f"   Total Endpoints: {len(endpoints)}",
            f"   Resources: {len(resources)}",
            f"   Controllers: {len(set(e['controller'] for e in endpoints))}",
            "",
        ])
        
        # Endpoints by resource
        if resources:
            output_parts.append("🔗 ENDPOINTS BY RESOURCE:")
            for resource, resource_endpoints in list(resources.items())[:10]:
                output_parts.append(f"\n   {resource.upper()}:")
                for ep in resource_endpoints[:5]:
                    output_parts.append(
                        f"      {ep['method']:6} {ep['path']:40} → {ep['handler']}"
                    )
            output_parts.append("")
        
        # Authentication
        if auth_info['secured_endpoints'] > 0 or auth_info['auth_methods']:
            output_parts.append("🔐 AUTHENTICATION & AUTHORIZATION:")
            output_parts.append(f"   Secured Endpoints: {auth_info['secured_endpoints']}")
            output_parts.append(f"   Public Endpoints: {auth_info['public_endpoints']}")
            if auth_info['auth_methods']:
                output_parts.append(f"   Auth Methods: {', '.join(auth_info['auth_methods'])}")
            if auth_info['unique_roles']:
                output_parts.append(f"   Roles Defined: {', '.join(auth_info['unique_roles'][:10])}")
            output_parts.append("")
        
        # Rate limiting
        if rate_limit_info['has_rate_limiting']:
            output_parts.append("⏱️  RATE LIMITING:")
            output_parts.append(f"   Enabled: Yes")
            output_parts.append(f"   Methods: {', '.join(rate_limit_info['methods'])}")
            output_parts.append(f"   Protected Endpoints: {rate_limit_info['endpoints_with_limits']}")
            output_parts.append("")
        
        # Error handling
        output_parts.append("⚠️  ERROR HANDLING:")
        output_parts.append(f"   Global Handler: {'Yes' if error_handling['has_global_handler'] else 'No'}")
        output_parts.append(f"   Controller Advice: {'Yes' if error_handling['has_controller_advice'] else 'No'}")
        
        if error_handling['exception_handlers']:
            output_parts.append(f"   Exception Handlers: {len(error_handling['exception_handlers'])}")
            for handler in error_handling['exception_handlers'][:5]:
                output_parts.append(f"      • {handler['exception']} → {handler['handler_class']}")
        
        if error_handling['custom_exceptions']:
            output_parts.append(f"   Custom Exceptions: {', '.join(error_handling['custom_exceptions'][:5])}")
        
        output_parts.append("")
        
        # HTTP integrations
        if http_calls:
            output_parts.append("🌐 OUTBOUND HTTP INTEGRATIONS:")
            for call in http_calls[:10]:
                output_parts.append(
                    f"   • {call.get('method', 'GET'):6} {call.get('url', 'N/A'):40} "
                    f"[{call.get('client_type', 'unknown')}]"
                )
            output_parts.append("")
        
        # API versioning
        versioned_endpoints = [e for e in endpoints if any(v in e['path'] for v in ['/v1/', '/v2/', '/v3/'])]
        if versioned_endpoints:
            output_parts.append("📌 API VERSIONING:")
            versions = defaultdict(int)
            for ep in versioned_endpoints:
                for v in ['/v1/', '/v2/', '/v3/']:
                    if v in ep['path']:
                        versions[v.strip('/')] += 1
            
            for version, count in sorted(versions.items()):
                output_parts.append(f"   {version}: {count} endpoints")
            output_parts.append("")
        
        # Recommendations
        output_parts.extend([
            "💡 RECOMMENDATIONS:",
        ])
        
        recommendations = []
        
        if not error_handling['has_global_handler']:
            recommendations.append("   1. Implement global error handling with @ControllerAdvice")
        
        if auth_info['public_endpoints'] > auth_info['secured_endpoints']:
            recommendations.append("   2. Review security - more public than secured endpoints")
        
        if not rate_limit_info['has_rate_limiting']:
            recommendations.append("   3. Consider implementing rate limiting for API protection")
        
        if len(endpoints) > 50 and not versioned_endpoints:
            recommendations.append("   4. Consider API versioning for future compatibility")
        
        if http_calls and not rate_limit_info['has_rate_limiting']:
            recommendations.append("   5. Add circuit breakers for external API calls")
        
        if recommendations:
            output_parts.extend(recommendations)
        else:
            output_parts.append("   ✓ No critical issues found")
        
        output_parts.append("")
        output_parts.append("=" * 70)
        
        # Store results
        state["controller_flow"] = "\n".join(output_parts)
        state["controller_analysis"] = {
            'endpoints': endpoints,
            'resources': {k: len(v) for k, v in resources.items()},
            'authentication': auth_info,
            'rate_limiting': rate_limit_info,
            'error_handling': error_handling
        }
        
        logger.info("Controller flow analysis complete")
        
        return state


# Create singleton instance
controller_agent = ControllerAgent()