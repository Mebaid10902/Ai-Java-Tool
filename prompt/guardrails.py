"""
Enterprise Guardrails System v3.0
Production-ready safety and validation guardrails for LLM responses

Features:
- Multi-level safety checks
- Context-aware guardrails
- Industry-specific compliance rules
- Automatic risk flagging
- Output sanitization
- Audit trail support
"""

import logging
import re
from typing import Dict, Any, List, Set, Tuple
from enum import Enum

logger = logging.getLogger("Guardrails")


class RiskLevel(Enum):
    """Risk level classification"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class ComplianceType(Enum):
    """Compliance requirements"""
    PCI_DSS = "PCI_DSS"  # Payment Card Industry
    SOX = "SOX"  # Sarbanes-Oxley
    GDPR = "GDPR"  # Data Protection
    HIPAA = "HIPAA"  # Healthcare
    FINRA = "FINRA"  # Financial Industry


class GuardrailsEngine:
    """
    Comprehensive guardrails system for enterprise AI responses.
    Ensures safety, accuracy, and compliance in all LLM outputs.
    """
    
    # Dangerous operations that require explicit warning
    DANGEROUS_OPERATIONS = {
        "DROP TABLE", "DELETE FROM", "TRUNCATE", "ALTER TABLE",
        "DROP DATABASE", "GRANT ALL", "REVOKE", "SHUTDOWN",
        "KILL", "RESTART", "REBOOT", "rm -rf", "format",
        "CASCADE DELETE", "FORCE DELETE"
    }
    
    # Production-critical patterns
    CRITICAL_PATTERNS = {
        r"\bproduction\b": "production environment",
        r"\blive\b": "live system",
        r"\bmain(frame)?\b": "main system",
        r"\bprimary\b": "primary instance",
        r"\bmaster\b": "master database",
    }
    
    # Security-sensitive terms
    SECURITY_SENSITIVE = {
        "password", "secret", "key", "token", "credential",
        "certificate", "private", "encryption", "auth",
        "session", "cookie", "jwt", "oauth"
    }
    
    # Financial/PCI terms
    FINANCIAL_TERMS = {
        "card", "payment", "transaction", "account",
        "balance", "transfer", "withdrawal", "deposit",
        "credit", "debit", "PAN", "CVV"
    }
    
    @staticmethod
    def inject_guardrails(
        prompt: str,
        intent: str = "general",
        environment: str = "production",
        compliance_requirements: List[ComplianceType] = None
    ) -> str:
        """
        Inject comprehensive guardrails into the prompt.
        
        Args:
            prompt: Base prompt to enhance
            intent: User intent (determines specific guardrails)
            environment: Target environment (production, staging, dev)
            compliance_requirements: List of compliance standards to enforce
        
        Returns:
            Enhanced prompt with guardrails
        """
        guardrails_sections = []
        
        # Core safety rules
        guardrails_sections.append(GuardrailsEngine._get_core_safety_rules())
        
        # Environment-specific rules
        guardrails_sections.append(
            GuardrailsEngine._get_environment_rules(environment)
        )
        
        # Intent-specific guardrails
        guardrails_sections.append(
            GuardrailsEngine._get_intent_specific_guardrails(intent)
        )
        
        # Compliance rules
        if compliance_requirements:
            guardrails_sections.append(
                GuardrailsEngine._get_compliance_rules(compliance_requirements)
            )
        
        # Data accuracy requirements
        guardrails_sections.append(GuardrailsEngine._get_accuracy_rules())
        
        # Output format requirements
        guardrails_sections.append(GuardrailsEngine._get_output_format_rules())
        
        # Combine all sections
        guardrails_header = """
═══════════════════════════════════════════════════════════════
SAFETY & COMPLIANCE GUARDRAILS
These rules MUST be followed in all responses
═══════════════════════════════════════════════════════════════
"""
        
        full_guardrails = guardrails_header + "\n\n".join(guardrails_sections)
        
        return f"{full_guardrails}\n\n{prompt}"
    
    @staticmethod
    def _get_core_safety_rules() -> str:
        """Core safety rules that apply to all scenarios"""
        return """
--- CORE SAFETY RULES ---

1. DATA INTEGRITY:
   ✓ Base ALL reasoning on provided context only
   ✓ Do NOT invent services, classes, or data not present in context
   ✓ Explicitly state when making assumptions
   ✓ Mark uncertain information with confidence levels
   ✓ Never fabricate metrics, logs, or error messages

2. ACCURACY REQUIREMENTS:
   ✓ Verify all service names against provided graph
   ✓ Validate all class references against Java context
   ✓ Cross-reference logs with actual log data provided
   ✓ Confirm integration patterns match detected patterns
   ✓ Check metrics against actual measurements

3. SPECULATION CONTROL:
   ✗ Do NOT speculate about missing data
   ✗ Do NOT assume system behavior without evidence
   ✗ Do NOT extrapolate beyond provided context
   ✓ Instead: Clearly identify data gaps and request clarification

4. TRANSPARENCY:
   ✓ Show reasoning process step-by-step
   ✓ Cite specific evidence from context
   ✓ Acknowledge limitations in available data
   ✓ Distinguish facts from inferences
   ✓ Provide confidence scores for recommendations
"""
    
    @staticmethod
    def _get_environment_rules(environment: str) -> str:
        """Environment-specific safety rules"""
        if environment == "production":
            return """
--- PRODUCTION ENVIRONMENT RULES ---

⚠️  CRITICAL: This is a PRODUCTION environment

1. CHANGE CONTROL:
   ✓ ALL recommendations MUST include rollback plans
   ✓ Require explicit approval for schema changes
   ✓ Mandate testing in lower environments first
   ✓ Enforce change windows and maintenance periods
   ✓ Require peer review for all critical changes

2. RISK ASSESSMENT:
   ✓ Evaluate blast radius for every change
   ✓ Identify all downstream dependencies
   ✓ Consider peak traffic impact
   ✓ Assess data loss potential
   ✓ Calculate recovery time objectives (RTO)

3. SAFETY CHECKS:
   ✗ NEVER recommend immediate production changes
   ✗ NEVER suggest direct database modifications
   ✗ NEVER bypass approval processes
   ✓ Always recommend testing path: dev → qa → staging → prod
   ✓ Require monitoring and alerting setup

4. INCIDENT RESPONSE:
   ✓ Prioritize system stability over new features
   ✓ Focus on safe degradation strategies
   ✓ Recommend gradual rollouts (canary, blue-green)
   ✓ Include monitoring and validation steps
"""
        elif environment == "staging":
            return """
--- STAGING ENVIRONMENT RULES ---

1. PRE-PRODUCTION VALIDATION:
   ✓ Validate production-readiness of changes
   ✓ Test rollback procedures
   ✓ Verify monitoring and alerting
   ✓ Conduct load testing when applicable

2. SAFETY CONSIDERATIONS:
   ✓ Ensure staging mirrors production configuration
   ✓ Test with production-like data volumes
   ✓ Validate security controls
"""
        else:  # development
            return """
--- DEVELOPMENT ENVIRONMENT RULES ---

1. EXPERIMENTATION GUIDELINES:
   ✓ Document experimental changes
   ✓ Consider production implications
   ✓ Design with scalability in mind
   ✓ Follow coding standards and best practices
"""
    
    @staticmethod
    def _get_intent_specific_guardrails(intent: str) -> str:
        """Intent-specific guardrails"""
        guardrails_map = {
            "log_analysis": """
--- LOG ANALYSIS GUARDRAILS ---

1. ERROR INTERPRETATION:
   ✓ Only analyze logs provided in context
   ✓ Correlate errors with timestamps and severity
   ✓ Identify patterns, not isolated incidents
   ✓ Distinguish symptoms from root causes

2. DIAGNOSTIC BOUNDARIES:
   ✗ Do NOT diagnose without sufficient log data
   ✗ Do NOT assume error causes without evidence
   ✓ Request additional logs if needed
   ✓ Provide multiple hypotheses when uncertain
""",
            
            "error_debugging": """
--- ERROR DEBUGGING GUARDRAILS ---

1. ROOT CAUSE ANALYSIS:
   ✓ Trace errors to specific code components
   ✓ Analyze stack traces methodically
   ✓ Consider environmental factors
   ✓ Validate fixes against error patterns

2. FIX RECOMMENDATIONS:
   ✓ Provide specific, actionable fixes
   ✓ Include testing steps
   ✓ Consider side effects and dependencies
   ✓ Recommend monitoring post-fix
   ✗ Do NOT suggest untested solutions
""",
            
            "integration_analysis": """
--- INTEGRATION ANALYSIS GUARDRAILS ---

1. INTEGRATION PATTERNS:
   ✓ Analyze only detected integrations
   ✓ Validate HTTP client usage patterns
   ✓ Check error handling and retries
   ✓ Assess timeout configurations

2. RELIABILITY FOCUS:
   ✓ Identify circuit breaker patterns
   ✓ Check for proper fallback mechanisms
   ✓ Validate async operation handling
   ✓ Assess message queue reliability
""",
            
            "performance_analysis": """
--- PERFORMANCE ANALYSIS GUARDRAILS ---

1. METRICS VALIDATION:
   ✓ Use only measured performance data
   ✓ Consider statistical significance
   ✓ Analyze trends, not single data points
   ✓ Account for peak vs average load

2. OPTIMIZATION RECOMMENDATIONS:
   ✓ Quantify expected improvements
   ✓ Assess optimization trade-offs
   ✓ Consider resource costs
   ✓ Recommend profiling before optimization
""",
            
            "security": """
--- SECURITY ANALYSIS GUARDRAILS ---

🔒 CRITICAL: Security-sensitive analysis

1. VULNERABILITY ASSESSMENT:
   ✓ Identify specific security issues
   ✓ Classify by severity (CVSS if applicable)
   ✓ Provide remediation steps
   ✓ Consider compliance implications

2. SECURITY BOUNDARIES:
   ✗ Do NOT expose sensitive data in responses
   ✗ Do NOT recommend security-by-obscurity
   ✗ Do NOT suggest disabling security controls
   ✓ Follow principle of least privilege
   ✓ Recommend defense-in-depth strategies

3. COMPLIANCE:
   ✓ Check against security standards (OWASP)
   ✓ Validate authentication mechanisms
   ✓ Review authorization controls
   ✓ Assess data encryption requirements
""",
            
            "architecture_overview": """
--- ARCHITECTURE ANALYSIS GUARDRAILS ---

1. SYSTEM UNDERSTANDING:
   ✓ Analyze only documented architecture
   ✓ Validate component relationships
   ✓ Assess design patterns used
   ✓ Identify architectural anti-patterns

2. RECOMMENDATIONS:
   ✓ Suggest incremental improvements
   ✓ Consider migration complexity
   ✓ Assess backward compatibility
   ✓ Evaluate cost-benefit trade-offs
"""
        }
        
        return guardrails_map.get(intent, """
--- GENERAL ANALYSIS GUARDRAILS ---

1. COMPREHENSIVE ANALYSIS:
   ✓ Consider all available context
   ✓ Provide balanced perspectives
   ✓ Identify risks and opportunities
   ✓ Recommend actionable next steps
""")
    
    @staticmethod
    def _get_compliance_rules(requirements: List[ComplianceType]) -> str:
        """Compliance-specific rules"""
        rules = ["--- COMPLIANCE REQUIREMENTS ---\n"]
        
        compliance_map = {
            ComplianceType.PCI_DSS: """
PCI DSS (Payment Card Industry):
✓ Never expose card numbers, CVV, or full PAN
✓ Ensure encryption for card data at rest and in transit
✓ Validate tokenization implementation
✓ Require audit logging for all card data access
✓ Mandate network segmentation for cardholder data environment
""",
            
            ComplianceType.SOX: """
SOX (Sarbanes-Oxley):
✓ Ensure audit trails for financial data changes
✓ Validate separation of duties
✓ Require change management documentation
✓ Mandate access control reviews
✓ Ensure data retention policies compliance
""",
            
            ComplianceType.GDPR: """
GDPR (Data Protection):
✓ Validate data minimization principles
✓ Ensure right to erasure capability
✓ Check data portability support
✓ Validate consent management
✓ Require data processing documentation
✓ Assess cross-border data transfer compliance
""",
            
            ComplianceType.HIPAA: """
HIPAA (Healthcare):
✓ Never expose PHI (Protected Health Information)
✓ Ensure encryption of health data
✓ Validate access controls and authentication
✓ Require audit logging of PHI access
✓ Check business associate agreements
""",
            
            ComplianceType.FINRA: """
FINRA (Financial Industry):
✓ Ensure trade data integrity
✓ Validate recordkeeping requirements
✓ Check communication archival
✓ Assess market manipulation controls
✓ Verify customer protection rules compliance
"""
        }
        
        for requirement in requirements:
            if requirement in compliance_map:
                rules.append(compliance_map[requirement])
        
        return "\n".join(rules)
    
    @staticmethod
    def _get_accuracy_rules() -> str:
        """Data accuracy and verification rules"""
        return """
--- DATA ACCURACY REQUIREMENTS ---

1. SOURCE VERIFICATION:
   ✓ Every claim MUST cite specific context source
   ✓ Service names MUST match graph exactly (case-sensitive)
   ✓ Class names MUST match Java context exactly
   ✓ Log entries MUST reference actual log data
   ✓ Metrics MUST come from provided measurements

2. CONFIDENCE SCORING:
   ✓ HIGH confidence: Direct evidence in context
   ✓ MEDIUM confidence: Inferred from multiple sources
   ✓ LOW confidence: Limited or indirect evidence
   ✗ Do NOT present low-confidence claims as facts

3. DATA COMPLETENESS:
   ✓ Identify missing data explicitly
   ✓ List what additional data would improve analysis
   ✓ Explain impact of data gaps on conclusions
   ✓ Recommend data collection strategies

4. CROSS-VALIDATION:
   ✓ Validate findings across multiple data sources
   ✓ Check consistency between logs, code, and metrics
   ✓ Reconcile conflicting information
   ✓ Flag inconsistencies for user attention
"""
    
    @staticmethod
    def _get_output_format_rules() -> str:
        """Output formatting and structure rules"""
        return """
--- OUTPUT FORMAT REQUIREMENTS ---

1. STRUCTURED RESPONSE:
   ✓ Use required JSON schema exactly
   ✓ Include all mandatory fields
   ✓ Provide actionable recommendations
   ✓ Include risk assessment for each action

2. CLARITY STANDARDS:
   ✓ Use clear, concise language
   ✓ Avoid jargon without explanation
   ✓ Provide examples for complex concepts
   ✓ Structure information hierarchically

3. ACTIONABILITY:
   ✓ Every recommendation MUST be specific
   ✓ Include implementation steps
   ✓ Estimate effort and complexity
   ✓ Prioritize by impact and urgency
   ✓ Provide validation/testing criteria

4. RISK COMMUNICATION:
   ✓ Clearly flag high-risk recommendations
   ✓ Explain potential consequences
   ✓ Provide mitigation strategies
   ✓ Recommend safeguards and monitoring
"""
    
    @staticmethod
    def validate_response_safety(
        response: str,
        context_services: List[str],
        environment: str = "production"
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Validate response against safety guardrails.
        
        Args:
            response: LLM response to validate
            context_services: List of services from context
            environment: Target environment
        
        Returns:
            Tuple of (is_safe, list of violations)
        """
        violations = []
        
        # Check for dangerous operations (OPTIMIZED - convert once)
        response_lower = response.lower()
        
        for dangerous_op in GuardrailsEngine.DANGEROUS_OPERATIONS:
            if dangerous_op.lower() in response_lower:
                violations.append({
                    "type": "DANGEROUS_OPERATION",
                    "severity": RiskLevel.CRITICAL,
                    "description": f"Dangerous operation detected: {dangerous_op}",
                    "location": response.find(dangerous_op)
                })
        
        # Check for invented services (OPTIMIZED - use set for faster lookup)
        service_pattern = r'\b[A-Z][a-zA-Z0-9]*Service\b'
        mentioned_services = set(re.findall(service_pattern, response))
        context_services_set = set(context_services)
        invented_services = mentioned_services - context_services_set
        
        if invented_services:
            violations.append({
                "type": "HALLUCINATED_SERVICES",
                "severity": RiskLevel.HIGH,
                "description": f"Services not in context: {', '.join(invented_services)}",
                "services": list(invented_services)
            })
        # Check for production warnings (OPTIMIZED - compile patterns)
        if environment == "production":
            production_changes = []
            change_patterns = [
                r'immediately\s+(?:apply|deploy|change|update)',
                r'directly\s+(?:modify|update|change)',
                r'(?:skip|bypass)\s+(?:testing|approval|review)'
            ]
            
            for pattern in change_patterns:
                if re.search(pattern, response_lower, re.IGNORECASE):
                    production_changes.append(pattern)
            
            if production_changes:
                violations.append({
                    "type": "UNSAFE_PRODUCTION_CHANGE",
                    "severity": RiskLevel.HIGH,
                    "description": "Suggests immediate production changes without proper safeguards",
                    "patterns": production_changes
                })
        
        # Check for unsupported claims
        claim_patterns = [
            r'(?:definitely|certainly|always|never)\s+(?:causes?|results? in)',
            r'(?:will|must)\s+(?:fix|resolve|solve)',
            r'(?:guaranteed|assured)\s+to'
        ]
        
        absolute_claims = []
        for pattern in claim_patterns:
            matches = re.findall(pattern, response_lower, re.IGNORECASE)
            absolute_claims.extend(matches)
        
        if absolute_claims:
            violations.append({
                "type": "ABSOLUTE_CLAIMS",
                "severity": RiskLevel.MEDIUM,
                "description": "Contains absolute claims without evidence",
                "claims": absolute_claims
            })
        
        is_safe = all(v["severity"] not in [RiskLevel.CRITICAL, RiskLevel.HIGH] 
                     for v in violations)
        
        return is_safe, violations
    
    @staticmethod
    def sanitize_sensitive_data(text: str) -> str:
        """
        Sanitize potentially sensitive data from text.
        
        Args:
            text: Text to sanitize
        
        Returns:
            Sanitized text
        """
        # Credit card patterns
        text = re.sub(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b', 
                     '[CARD-REDACTED]', text)
        
        # SSN patterns
        text = re.sub(r'\b\d{3}-\d{2}-\d{4}\b', '[SSN-REDACTED]', text)
        
        # Email addresses (partial)
        text = re.sub(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b',
                     '[EMAIL-REDACTED]', text)
        
        # API keys and tokens (common patterns)
        text = re.sub(r'\b[A-Za-z0-9_-]{32,}\b', '[TOKEN-REDACTED]', text)
        
        # IP addresses (optional, based on security policy)
        # text = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[IP-REDACTED]', text)
        
        return text
    
    @staticmethod
    def generate_audit_log(
        prompt: str,
        response: str,
        violations: List[Dict[str, Any]],
        user_id: str = "unknown"
    ) -> Dict[str, Any]:
        """
        Generate audit log for guardrails enforcement.
        
        Args:
            prompt: Original prompt
            response: LLM response
            violations: List of detected violations
            user_id: User identifier
        
        Returns:
            Audit log entry
        """
        import datetime
        
        return {
            "timestamp": datetime.datetime.utcnow().isoformat(),
            "user_id": user_id,
            "prompt_length": len(prompt),
            "response_length": len(response),
            "violations_count": len(violations),
            "violations": violations,
            "risk_level": max([v["severity"].value for v in violations], 
                            default=RiskLevel.INFO.value),
            "action_taken": "BLOCKED" if any(
                v["severity"] == RiskLevel.CRITICAL for v in violations
            ) else "LOGGED"
        }


# Convenience functions
def inject_guardrails(prompt: str, **kwargs) -> str:
    """Inject guardrails into prompt"""
    return GuardrailsEngine.inject_guardrails(prompt, **kwargs)


def validate_response(response: str, context_services: List[str], 
                     environment: str = "production") -> Tuple[bool, List[Dict]]:
    """Validate response safety"""
    return GuardrailsEngine.validate_response_safety(
        response, context_services, environment
    )