"""
Enterprise Prompt Builder v4.0 - ULTIMATE EDITION
Complete Integration with ALL Validation, Safety, and Quality Systems

Features:
- Intelligent prompt routing with confidence scoring
- Expert-level domain templates
- Multi-layer guardrails (safety, compliance, accuracy)
- Hallucination detection integration
- Output validation pipeline
- Audit trail support
- Iterative refinement capability
- Rich context from ALL parsers

This is the PRODUCTION-READY prompt orchestration system.
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from enum import Enum
import json
from threading import Lock  # ADD THIS LINE
from contextlib import contextmanager  # ADD THIS LINE

# Import all integrated components
from  prompt_router import PromptRouter, IntentType
from prompt_templates import TEMPLATE_METADATA
from guardrails import GuardrailsEngine, ComplianceType, RiskLevel
from output_validator import OutputValidator, ValidationLevel
from hallucination_detector import HallucinationDetector
from output_validator import ValidationSeverity

logger = logging.getLogger("EnterprisePromptBuilder")
logging.basicConfig(level=logging.INFO)


class PromptQuality(Enum):
    """Prompt quality levels"""
    EXCELLENT = "excellent"  # All validations pass, high confidence
    GOOD = "good"  # Minor issues, acceptable confidence
    ACCEPTABLE = "acceptable"  # Some issues, low confidence
    POOR = "poor"  # Significant issues detected


class EnterprisePromptBuilder:
    """
    Production-ready prompt orchestration system.
    
    Integrates:
    - Intelligent routing
    - Expert templates
    - Multi-layer guardrails
    - Validation pipeline
    - Hallucination detection
    - Audit logging
    """
    
    def __init__(
        self,
        environment: str = "production",
        validation_level: ValidationLevel = ValidationLevel.STANDARD,
        compliance_requirements: Optional[List[ComplianceType]] = None,
        enable_audit: bool = True
    ):
        """
        Initialize enterprise prompt builder.
        
        Args:
            environment: Target environment (production, staging, dev)
            validation_level: How strict to validate outputs
            compliance_requirements: List of compliance standards
            enable_audit: Enable audit trail logging
        """
        self.environment = environment
        self.validation_level = validation_level
        self.compliance_requirements = compliance_requirements or []
        self.enable_audit = enable_audit
        
        # Audit trail with thread safety
        self.audit_log = []
        self._audit_lock = Lock()  # ADD THIS LINE
        
        logger.info(f"[PromptBuilder] Initialized for {environment} environment")
        logger.info(f"[PromptBuilder] Validation level: {validation_level.value}")
        if self.compliance_requirements:
            logger.info(f"[PromptBuilder] Compliance: {[c.value for c in self.compliance_requirements]}")
    @contextmanager
    def _track_operation(self, operation_name: str):
        """
        Context manager for tracking operation timing and errors.
        
        Usage:
            with self._track_operation('build_prompt'):
                # operation code here
        """
        start_time = datetime.now()
        error_occurred = False
        
        try:
            yield
        except Exception:
            error_occurred = True
            raise
        finally:
            duration = (datetime.now() - start_time).total_seconds()
            
            if self.enable_audit:
                self._log_to_audit({
                    'operation': operation_name,
                    'duration_seconds': duration,
                    'error': error_occurred
                }, 'operation_tracked')
    # ========================================
    # MAIN ORCHESTRATION
    # ========================================
    
    def build_complete_prompt(
        self,
        state: Dict[str, Any],
        allow_multi_intent: bool = True,
        user_id: str = "unknown"
    ) -> Dict[str, Any]:
        """
        Complete prompt orchestration with all integrations.
        
        This is the MAIN method that coordinates everything.
        
        Args:
            state: Complete copilot state with all analysis data
            allow_multi_intent: Enable multi-intent detection
            user_id: User identifier for audit
        
        Returns:
            Complete prompt package with metadata
        """
        start_time = datetime.now()
        
        question = state.get('question', '')
        
        logger.info("=" * 80)
        logger.info("[PromptBuilder] Starting complete prompt orchestration")
        logger.info(f"[PromptBuilder] Question: {question[:100]}")
        logger.info("=" * 80)
        
        # ========================================
        # STEP 1: INTELLIGENT ROUTING
        # ========================================
        logger.info("[Step 1/6] Intelligent routing...")
        
        routing_result = PromptRouter.route_query(
            question=question,
            context=state,
            allow_multiple_intents=allow_multi_intent
        )
        
        primary_intent = routing_result['primary_intent']
        all_intents = routing_result['all_intents']
        is_composite = routing_result['is_composite']
        confidence = routing_result['confidence']
        
        logger.info(f"  Primary intent: {primary_intent} (confidence: {confidence:.0%})")
        if is_composite:
            logger.info(f"  Composite intent with {len(all_intents)} perspectives")
        
        # Store in state for downstream use
        state['detected_intent'] = primary_intent
        state['intent_confidence'] = confidence
        state['all_intents'] = all_intents
        
        # ========================================
        # STEP 2: PRE-FLIGHT VALIDATION
        # ========================================
        logger.info("[Step 2/6] Pre-flight validation...")
        
        preflight_issues = self._run_preflight_checks(state, primary_intent)
        
        if preflight_issues:
            logger.warning(f"  Pre-flight issues detected: {len(preflight_issues)}")
            for issue in preflight_issues[:3]:
                logger.warning(f"    - {issue['description']}")
        else:
            logger.info("  ✓ Pre-flight checks passed")
        
        # ========================================
        # STEP 3: BUILD RICH CONTEXT
        # ========================================
        logger.info("[Step 3/6] Building rich context...")
        
        structured_context = self.build_enhanced_context(state, primary_intent)
        
        context_stats = self._analyze_context(state)
        logger.info(f"  Context richness:")
        logger.info(f"    Services: {context_stats['services']}")
        logger.info(f"    Classes: {context_stats['classes']}")
        logger.info(f"    Logs: {context_stats['logs']}")
        logger.info(f"    Integrations: {context_stats['integrations']}")
        
        # ========================================
        # STEP 4: GET EXPERT TEMPLATE
        # ========================================
        logger.info("[Step 4/6] Selecting expert template...")
        
        expert_template = routing_result['template']
        
        template_metadata = TEMPLATE_METADATA.get(primary_intent, {})
        logger.info(f"  Template: {primary_intent}")
        if template_metadata.get('expertise'):
            logger.info(f"  Expertise: {', '.join(template_metadata['expertise'][:3])}")
        
        # ========================================
        # STEP 5: INJECT COMPREHENSIVE GUARDRAILS
        # ========================================
        logger.info("[Step 5/6] Injecting comprehensive guardrails...")
        
        guardrails_enhanced = GuardrailsEngine.inject_guardrails(
            prompt=expert_template,
            intent=primary_intent,
            environment=self.environment,
            compliance_requirements=self.compliance_requirements
        )
        
        logger.info(f"  Environment: {self.environment}")
        logger.info(f"  Compliance: {len(self.compliance_requirements)} standards")
        
        # ========================================
        # STEP 6: ASSEMBLE FINAL PROMPT
        # ========================================
        logger.info("[Step 6/6] Assembling final prompt...")
        
        final_prompt = self._assemble_final_prompt(
            guardrails_template=guardrails_enhanced,
            question=question,
            context=structured_context,
            intent=primary_intent,
            state=state
        )
        
        # Calculate prompt quality
        prompt_quality = self._assess_prompt_quality(
            state=state,
            confidence=confidence,
            preflight_issues=preflight_issues,
            context_stats=context_stats
        )
        
        logger.info(f"  Prompt quality: {prompt_quality.value.upper()}")
        logger.info(f"  Final prompt length: {len(final_prompt)} chars")
        
        # Build complete package
        duration = (datetime.now() - start_time).total_seconds()
        
        prompt_package = {
            # Core prompt
            'prompt': final_prompt,
            
            # Routing metadata
            'intent': primary_intent,
            'all_intents': all_intents,
            'intent_confidence': confidence,
            'is_composite': is_composite,
            
            # Context metadata
            'context_stats': context_stats,
            'context_richness': self._calculate_context_richness(context_stats),
            
            # Quality metrics
            'prompt_quality': prompt_quality.value,
            'preflight_issues': preflight_issues,
            
            # Configuration
            'environment': self.environment,
            'validation_level': self.validation_level.value,
            'compliance_requirements': [c.value for c in self.compliance_requirements],
            
            # Timing
            'build_duration_seconds': duration,
            'timestamp': datetime.now().isoformat(),
            
            # For audit
            'user_id': user_id,
            'question_hash': hash(question)
        }
        
        # Log to audit trail
        if self.enable_audit:
            self._log_to_audit(prompt_package, 'prompt_built')
        
        logger.info("=" * 80)
        logger.info("[PromptBuilder] ✓ Prompt orchestration complete")
        logger.info(f"[PromptBuilder] Duration: {duration:.2f}s")
        logger.info("=" * 80)
        
        return prompt_package
    
    # ========================================
    # RESPONSE VALIDATION PIPELINE
    # ========================================
    
    def validate_response(
        self,
        response_text: str,
        prompt_package: Dict[str, Any],
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Complete response validation pipeline.
        
        This runs AFTER getting LLM response to ensure quality and safety.
        
        Args:
            response_text: Raw LLM response
            prompt_package: Original prompt package
            state: Original state
        
        Returns:
            Validation result with parsed response and issues
        """
        logger.info("=" * 80)
        logger.info("[ResponseValidator] Starting validation pipeline")
        logger.info("=" * 80)
        
        validation_start = datetime.now()
        
        intent = prompt_package['intent']
        
        # ========================================
        # VALIDATION STEP 1: JSON Schema & Quality
        # ========================================
        logger.info("[Validation 1/4] JSON schema and quality checks...")
        
        is_valid, parsed_json, validation_issues = OutputValidator.validate_json_response(
            text=response_text,
            validation_level=self.validation_level,
            intent=intent
        )
        
        logger.info(f"  JSON valid: {is_valid}")
        logger.info(f"  Issues found: {len(validation_issues)}")
        
        critical_issues = [i for i in validation_issues 
                          if i['severity'] == ValidationSeverity.CRITICAL]
        high_issues = [i for i in validation_issues 
                      if i['severity'] == ValidationSeverity.HIGH]
        
        if critical_issues:
            logger.warning(f"  ⚠️  {len(critical_issues)} CRITICAL issues")
        if high_issues:
            logger.warning(f"  ⚠️  {len(high_issues)} HIGH severity issues")
        
        # ========================================
        # VALIDATION STEP 2: Hallucination Detection
        # ========================================
        logger.info("[Validation 2/4] Hallucination detection...")
        
        hallucinations = HallucinationDetector.detect_hallucinations(
            response_text=response_text,
            context=state
        )
        
        logger.info(f"  Hallucinations detected: {len(hallucinations)}")
        
        high_confidence_hallucinations = [h for h in hallucinations 
                                         if h['confidence'] >= 0.7]
        if high_confidence_hallucinations:
            logger.warning(f"  ⚠️  {len(high_confidence_hallucinations)} high-confidence hallucinations")
            for h in high_confidence_hallucinations[:3]:
                logger.warning(f"    - {h['type']}: {h['entity']}")
        
        # ========================================
        # VALIDATION STEP 3: Safety & Guardrails
        # ========================================
        logger.info("[Validation 3/4] Safety and guardrails check...")
        
        context_services = self._extract_services_for_validation(state)
        
        is_safe, safety_violations = GuardrailsEngine.validate_response_safety(
            response=response_text,
            context_services=context_services,
            environment=self.environment
        )
        
        logger.info(f"  Response safe: {is_safe}")
        logger.info(f"  Safety violations: {len(safety_violations)}")
        
        critical_violations = [v for v in safety_violations 
                              if v['severity'] == RiskLevel.CRITICAL]
        if critical_violations:
            logger.error(f"  🚨 {len(critical_violations)} CRITICAL safety violations!")
            for v in critical_violations:
                logger.error(f"    - {v['description']}")
        
        # ========================================
        # VALIDATION STEP 4: Overall Assessment
        # ========================================
        logger.info("[Validation 4/4] Overall quality assessment...")
        
        overall_quality = self._assess_response_quality(
            is_valid=is_valid,
            validation_issues=validation_issues,
            hallucinations=hallucinations,
            safety_violations=safety_violations
        )
        
        logger.info(f"  Overall quality: {overall_quality}")
        
        # Determine if response should be accepted
        should_accept = self._should_accept_response(
            is_valid=is_valid,
            is_safe=is_safe,
            overall_quality=overall_quality,
            critical_issues=critical_issues,
            critical_violations=critical_violations
        )
        
        logger.info(f"  Accept response: {should_accept}")
        
        # ========================================
        # AUTO-FIX ATTEMPT (if needed and possible)
        # ========================================
        fixed_response = None
        fix_attempted = False
        
        if not should_accept and parsed_json and not critical_violations:
            logger.info("[Auto-fix] Attempting automatic fixes...")
            
            fixed_response = OutputValidator._apply_fixes(parsed_json, validation_issues)
            fix_attempted = True
            
            # Re-validate fixed response
            _, fixed_parsed, fixed_issues = OutputValidator.validate_json_response(
                text=json.dumps(fixed_response),
                validation_level=self.validation_level,
                intent=intent
            )
            
            if len(fixed_issues) < len(validation_issues):
                logger.info(f"  ✓ Auto-fix improved: {len(validation_issues)} → {len(fixed_issues)} issues")
                parsed_json = fixed_response
                validation_issues = fixed_issues
            else:
                logger.warning("  Auto-fix did not improve quality")
        
        # Build validation result
        duration = (datetime.now() - validation_start).total_seconds()
        
        validation_result = {
            # Core results
            'is_valid': is_valid,
            'is_safe': is_safe,
            'should_accept': should_accept,
            'overall_quality': overall_quality,
            'parsed_response': parsed_json,
            
            # Detailed findings
            'validation_issues': validation_issues,
            'hallucinations': hallucinations,
            'safety_violations': safety_violations,
            
            # Issue counts
            'critical_issues_count': len(critical_issues),
            'high_issues_count': len(high_issues),
            'hallucination_count': len(hallucinations),
            'safety_violation_count': len(safety_violations),
            
            # Auto-fix
            'fix_attempted': fix_attempted,
            'fixed_response': fixed_response,
            
            # Metadata
            'validation_duration_seconds': duration,
            'timestamp': datetime.now().isoformat(),
            
            # Reports
            'validation_report': OutputValidator.generate_validation_report(
                is_valid, validation_issues
            ),
            'hallucination_report': HallucinationDetector.generate_report(
                hallucinations
            )
        }
        
        # Log to audit trail
        if self.enable_audit:
            self._log_to_audit(validation_result, 'response_validated')
        
        logger.info("=" * 80)
        logger.info(f"[ResponseValidator] ✓ Validation complete ({duration:.2f}s)")
        logger.info("=" * 80)
        
        return validation_result
    
    # ========================================
    # ENHANCED CONTEXT BUILDING
    # ========================================
    
    def build_enhanced_context(
        self,
        state: Dict[str, Any],
        intent: str
    ) -> str:
        """
        Build rich, enhanced context with cross-validation.
        
        Args:
            state: Complete state
            intent: Detected intent
        
        Returns:
            Rich formatted context
        """
        sections = []
        
        # Add context confidence indicators
        sections.append(self._build_context_metadata(state))
        
        # Graph architecture (enhanced)
        if state.get("graph_result") or state.get("service_graph"):
            sections.append(self._build_graph_context_enhanced(state))
        
        # Java code context (enhanced)
        if state.get("java_context"):
            sections.append(self._build_java_context_enhanced(state))
        
        # Log analysis (enhanced)
        if state.get("log_analysis") or state.get("log_context"):
            sections.append(self._build_log_context_enhanced(state))
        
        # Integration patterns (enhanced)
        if state.get("integration_summary") or state.get("integration_context"):
            sections.append(self._build_integration_context_enhanced(state))
        
        # GNN analysis (enhanced)
        if state.get("gnn_embedding") or state.get("gnn_summary"):
            sections.append(self._build_gnn_context_enhanced(state))
        
        # Architecture validation (enhanced)
        if state.get("architecture_validation"):
            sections.append(self._build_architecture_context_enhanced(state))
        
        # Agent outputs (enhanced)
        sections.append(self._build_agent_outputs_enhanced(state))
        
        # RL planner (enhanced)
        if state.get("rl_plan"):
            sections.append(self._build_rl_context_enhanced(state))
        
        # Intent-specific context enhancement
        sections.append(self._build_intent_specific_context(state, intent))
        
        return "\n\n".join([s for s in sections if s])
    
    def _build_context_metadata(self, state: Dict[str, Any]) -> str:
        """Build context metadata section with data confidence"""
        stats = self._analyze_context(state)
        richness = self._calculate_context_richness(stats)
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                     CONTEXT METADATA                                ║
╚════════════════════════════════════════════════════════════════════╝

Data Availability:
  Services: {stats['services']} | Classes: {stats['classes']} | Methods: {stats['methods']}
  Logs: {stats['logs']} entries | Integrations: {stats['integrations']}
  
Context Richness: {richness:.0%}
Confidence Level: {'HIGH' if richness > 0.7 else 'MEDIUM' if richness > 0.4 else 'LOW'}

⚠️  IMPORTANT: Base ALL analysis on the context provided below.
    Do NOT invent services, classes, or data not present in this context.
"""
    
    def _build_graph_context_enhanced(self, state: Dict[str, Any]) -> str:
        """Enhanced graph architecture context"""
        graph_info = state.get("graph_result", {})
        service_graph = state.get("service_graph", {})
        
        service_count = graph_info.get('service_count', len(service_graph))
        integration_count = graph_info.get('integration_count', 0)
        
        # Build service list with metadata
        service_details = []
        for service, deps in list(service_graph.items())[:15]:
            dep_count = len(deps)
            complexity_indicator = "🔴" if dep_count > 10 else "🟡" if dep_count > 5 else "🟢"
            service_details.append(f"  {complexity_indicator} {service} → {dep_count} dependencies")
            if dep_count <= 5:
                service_details.append(f"     Dependencies: {', '.join(deps)}")
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                   GRAPH ARCHITECTURE                                ║
╚════════════════════════════════════════════════════════════════════╝

System Scale:
  Total Services: {service_count}
  Total Integration Points: {integration_count}
  Average Dependencies: {integration_count / max(service_count, 1):.1f}

Service Dependency Map:
{chr(10).join(service_details)}

🔴 High complexity (>10 deps) | 🟡 Medium (5-10) | 🟢 Low (<5)
"""
    
    def _build_java_context_enhanced(self, state: Dict[str, Any]) -> str:
        """Enhanced Java code context"""
        java_context = state.get("java_context", [])
        
        # Categorize classes
        controllers = []
        services = []
        repositories = []
        others = []
        
        for ctx in java_context:
            element_type = ctx.get('type', 'unknown')
            name = ctx.get('name', 'Unknown')
            complexity = ctx.get('complexity', 0)
            has_integrations = ctx.get('has_integrations', False)
            
            complexity_emoji = "🔴" if complexity > 20 else "🟡" if complexity > 10 else "🟢"
            integration_marker = " [INTEGRATIONS]" if has_integrations else ""
            
            class_info = f"{complexity_emoji} {name} (CC: {complexity}){integration_marker}"
            
            if 'controller' in element_type.lower():
                controllers.append(class_info)
            elif 'service' in element_type.lower():
                services.append(class_info)
            elif 'repository' in element_type.lower():
                repositories.append(class_info)
            else:
                others.append(class_info)
        
        sections = [f"Total Classes: {len(java_context)}\n"]
        
        if controllers:
            sections.append(f"Controllers ({len(controllers)}):")
            sections.extend([f"  {c}" for c in controllers[:5]])
        
        if services:
            sections.append(f"\nServices ({len(services)}):")
            sections.extend([f"  {s}" for s in services[:5]])
        
        if repositories:
            sections.append(f"\nRepositories ({len(repositories)}):")
            sections.extend([f"  {r}" for r in repositories[:5]])
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                    JAVA CODE CONTEXT                                ║
╚════════════════════════════════════════════════════════════════════╝

{chr(10).join(sections)}

🔴 High complexity (>20) | 🟡 Medium (10-20) | 🟢 Low (<10)
"""
    
    def _build_log_context_enhanced(self, state: Dict[str, Any]) -> str:
        """Enhanced log analysis context"""
        log_analysis = state.get("log_analysis", {})
        log_context = state.get("log_context", [])
        error_patterns = state.get("error_patterns", [])
        
        severity = log_analysis.get('severity_level', 'UNKNOWN')
        error_count = log_analysis.get('error_count', 0)
        warn_count = log_analysis.get('warn_count', 0)
        
        severity_emoji = "🔴" if severity in ['CRITICAL', 'ERROR'] else "🟡" if severity == 'WARN' else "🟢"
        
        sections = [
            f"Severity: {severity_emoji} {severity}",
            f"Errors: {error_count} | Warnings: {warn_count} | Total Entries: {len(log_context)}"
        ]
        
        if error_patterns:
            sections.append("\nTop Error Patterns:")
            for i, pattern in enumerate(error_patterns[:3], 1):
                exc_type = pattern.get('exception_type', 'Unknown')
                count = pattern.get('count', 0)
                sections.append(f"  {i}. {exc_type}: {count} occurrences")
                if pattern.get('sample_messages'):
                    sections.append(f"     Sample: {pattern['sample_messages'][0][:80]}...")
        
        if log_context:
            sections.append(f"\nRecent Log Entries ({len(log_context[:5])} shown):")
            for log in log_context[:5]:
                level = log.get('level', 'INFO')
                message = log.get('message', '')[:60]
                sections.append(f"  [{level}] {message}")
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                     LOG ANALYSIS                                    ║
╚════════════════════════════════════════════════════════════════════╝

{chr(10).join(sections)}
"""
    
    def _build_integration_context_enhanced(self, state: Dict[str, Any]) -> str:
        """Enhanced integration patterns context"""
        integration_summary = state.get("integration_summary", {})
        
        http_calls = integration_summary.get('total_http_calls', 0)
        batch_ops = integration_summary.get('total_batch_ops', 0)
        message_queues = integration_summary.get('total_message_queues', 0)
        
        sections = [
            f"HTTP Calls: {http_calls}",
            f"  RestTemplate: {integration_summary.get('resttemplate', 0)}",
            f"  WebClient: {integration_summary.get('webclient', 0)}",
            f"  Feign: {integration_summary.get('feign', 0)}",
            f"\nBatch Operations: {batch_ops}",
            f"  @Scheduled Jobs: {integration_summary.get('scheduled_jobs', 0)}",
            f"  @Async Methods: {integration_summary.get('async_methods', 0)}",
            f"\nMessage Queues: {message_queues}",
            f"  Kafka: {integration_summary.get('kafka', 0)}",
            f"  RabbitMQ: {integration_summary.get('rabbitmq', 0)}"
        ]
        
        total_integrations = http_calls + batch_ops + message_queues
        if total_integrations > 50:
            sections.append(f"\n⚠️  High integration complexity ({total_integrations} total)")
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                  INTEGRATION PATTERNS                               ║
╚════════════════════════════════════════════════════════════════════╝

{chr(10).join(sections)}
"""
    
    def _build_gnn_context_enhanced(self, state: Dict[str, Any]) -> str:
        """Enhanced GNN analysis context"""
        gnn_summary = state.get("gnn_summary", {})
        similar_nodes = state.get("similar_nodes", [])
        
        sections = [
            f"Graph Nodes: {gnn_summary.get('node_count', 0)}",
            f"Average Degree: {gnn_summary.get('avg_degree', 0):.2f}",
            f"Graph Density: {gnn_summary.get('density', 0):.4f}"
        ]
        
        if similar_nodes:
            sections.append("\nMost Similar Nodes:")
            for node, similarity in similar_nodes[:5]:
                sections.append(f"  {node}: {similarity:.1%} similar")
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                      GNN ANALYSIS                                   ║
╚════════════════════════════════════════════════════════════════════╝

{chr(10).join(sections)}
"""
    
    def _build_architecture_context_enhanced(self, state: Dict[str, Any]) -> str:
        """Enhanced architecture validation context"""
        arch_validation = state.get("architecture_validation", {})
        validation_score = state.get("validation_score", 0)
        
        score_emoji = "🟢" if validation_score > 80 else "🟡" if validation_score > 60 else "🔴"
        
        sections = [f"Overall Score: {score_emoji} {validation_score}/100"]
        
        for key, value in arch_validation.items():
            if key != "overall_score":
                sections.append(f"  {key}: {value}")
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                ARCHITECTURE VALIDATION                              ║
╚════════════════════════════════════════════════════════════════════╝

{chr(10).join(sections)}
"""
    
    def _build_agent_outputs_enhanced(self, state: Dict[str, Any]) -> str:
        """Enhanced agent outputs context"""
        agent_outputs = {
            "Dependency Analysis": state.get("dependency_code"),
            "Controller Flow": state.get("controller_flow"),
            "Impact Analysis": state.get("impact_analysis"),
            "Refactor Suggestions": state.get("refactor_suggestions"),
            "Generated Tests": state.get("generated_tests"),
            "Documentation": state.get("generated_doc"),
            "Static Analysis": state.get("static_analysis"),
            "API Specs": state.get("swagger"),
            "Metrics": state.get("metrics"),
            "Memory": state.get("memory"),
        }
        
        active_agents = {k: v for k, v in agent_outputs.items() if v}
        
        if not active_agents:
            return ""
        
        sections = [f"Active Agents: {len(active_agents)}"]
        
        for agent_name, output in active_agents.items():
            if isinstance(output, str):
                preview = output[:80] + "..." if len(output) > 80 else output
                sections.append(f"\n{agent_name}:")
                sections.append(f"  {preview}")
            elif isinstance(output, (dict, list)):
                sections.append(f"\n{agent_name}: {len(output)} items")
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                    AGENT OUTPUTS                                    ║
╚════════════════════════════════════════════════════════════════════╝

{chr(10).join(sections)}
"""
    
    def _build_rl_context_enhanced(self, state: Dict[str, Any]) -> str:
        """Enhanced RL planner context"""
        rl_plan = state.get("rl_plan", [])
        plan_quality = state.get("plan_quality", 0)
        
        quality_emoji = "🟢" if plan_quality > 0.8 else "🟡" if plan_quality > 0.6 else "🔴"
        
        sections = [
            f"Plan Quality: {quality_emoji} {plan_quality:.0%}",
            f"Steps: {' → '.join(rl_plan)}"
        ]
        
        return f"""
╔════════════════════════════════════════════════════════════════════╗
║                    RL PLANNER                                       ║
╚════════════════════════════════════════════════════════════════════╝

{chr(10).join(sections)}
"""
    
    def _build_intent_specific_context(self, state: Dict[str, Any], intent: str) -> str:
        """Build context specific to detected intent"""
        
        # Add intent-specific data highlights
        if intent == IntentType.LOG_ANALYSIS or intent == IntentType.ERROR_DEBUGGING:
            return self._highlight_error_context(state)
        
        elif intent == IntentType.INTEGRATION_ANALYSIS:
            return self._highlight_integration_context(state)
        
        elif intent == IntentType.PERFORMANCE_ANALYSIS:
            return self._highlight_performance_context(state)
        
        elif intent == IntentType.SECURITY_ANALYSIS:
            return self._highlight_security_context(state)
        
        return ""
    
    def _highlight_error_context(self, state: Dict[str, Any]) -> str:
        """Highlight error-specific context"""
        log_analysis = state.get("log_analysis", {})
        
        if not log_analysis:
            return ""
        
        top_exceptions = log_analysis.get('top_exceptions', [])[:3]
        
        if not top_exceptions:
            return ""
        
        sections = ["⚠️  ERROR FOCUS:"]
        for exc in top_exceptions:
            sections.append(f"  • {exc.get('type')}: {exc.get('count')} times")
            if exc.get('sample'):
                sections.append(f"    Sample: {exc['sample'][:100]}")
        
        return "\n" + "\n".join(sections)
    
    def _highlight_integration_context(self, state: Dict[str, Any]) -> str:
        """Highlight integration-specific context"""
        integration_context = state.get("integration_context", [])
        
        if not integration_context:
            return ""
        
        sections = ["🔗 INTEGRATION FOCUS:"]
        for ctx in integration_context[:3]:
            sections.append(f"  • {ctx.get('class')}: "
                          f"{ctx.get('http_calls', 0)} HTTP, "
                          f"{ctx.get('batch_ops', 0)} batch, "
                          f"{ctx.get('message_queues', 0)} MQ")
        
        return "\n" + "\n".join(sections)
    
    def _highlight_performance_context(self, state: Dict[str, Any]) -> str:
        """Highlight performance-specific context"""
        metrics = state.get("metrics", {})
        
        if not metrics:
            return ""
        
        sections = ["⚡ PERFORMANCE FOCUS:"]
        for metric, value in list(metrics.items())[:5]:
            sections.append(f"  • {metric}: {value}")
        
        return "\n" + "\n".join(sections)
    
    def _highlight_security_context(self, state: Dict[str, Any]) -> str:
        """Highlight security-specific context"""
        # Could highlight security-related findings
        return "\n🔒 SECURITY FOCUS: Analyze for vulnerabilities and compliance"
    
    # ========================================
    # FINAL ASSEMBLY
    # ========================================
    
    def _assemble_final_prompt(
        self,
        guardrails_template: str,
        question: str,
        context: str,
        intent: str,
        state: Dict[str, Any]
    ) -> str:
        """Assemble the final prompt"""
        
        # Get JSON format requirements
        json_format = self._get_json_format_requirements(intent)
        
        # Add verification checklist
        verification = self._get_verification_checklist(state)
        
        return f"""
{guardrails_template}

═══════════════════════════════════════════════════════════════════════
USER QUESTION
═══════════════════════════════════════════════════════════════════════

{question}

═══════════════════════════════════════════════════════════════════════
ANALYSIS CONTEXT
═══════════════════════════════════════════════════════════════════════

{context}

═══════════════════════════════════════════════════════════════════════
VERIFICATION CHECKLIST
═══════════════════════════════════════════════════════════════════════

{verification}

═══════════════════════════════════════════════════════════════════════
OUTPUT FORMAT REQUIREMENTS
═══════════════════════════════════════════════════════════════════════

{json_format}

═══════════════════════════════════════════════════════════════════════
FINAL INSTRUCTIONS
═══════════════════════════════════════════════════════════════════════

1. Analyze the above context thoroughly
2. Verify all service/class names against provided context
3. Base ALL reasoning on provided evidence
4. Provide specific, actionable recommendations
5. Return response in the required JSON format
6. Include confidence levels for uncertain conclusions

Remember: Data integrity is paramount. Do not invent or assume data not present in context.
"""
    
    def _get_json_format_requirements(self, intent: str) -> str:
        """Get JSON format requirements"""
        return """
Return your response as a structured JSON object with these fields:

{
    "summary": "Brief 2-3 sentence summary of findings",
    "confidence_level": "HIGH|MEDIUM|LOW",
    "root_cause": "Identified root cause (if applicable)",
    "key_findings": [
        "Specific finding 1 with evidence",
        "Specific finding 2 with evidence",
        "Specific finding 3 with evidence"
    ],
    "recommended_actions": [
        {
            "action": "Specific action description",
            "priority": "CRITICAL|HIGH|MEDIUM|LOW",
            "effort": "Time estimate (e.g., '2 hours', '1 day')",
            "impact": "Expected impact description",
            "validation": "How to verify success"
        }
    ],
    "risk_analysis": {
        "level": "CRITICAL|HIGH|MEDIUM|LOW",
        "description": "Risk description with evidence",
        "mitigation": "Specific mitigation strategy"
    },
    "technical_details": {
        "affected_components": ["Component1", "Component2"],
        "dependencies": ["Dependency1", "Dependency2"],
        "metrics": {},
        "evidence": ["Evidence point 1", "Evidence point 2"]
    },
    "data_gaps": [
        "What additional data would improve analysis"
    ],
    "next_steps": [
        "Immediate next step 1",
        "Immediate next step 2"
    ]
}

CRITICAL: All service names, class names, and technical terms MUST match the context exactly.
"""
    
    def _get_verification_checklist(self, state: Dict[str, Any]) -> str:
        """Get verification checklist based on available data"""
        services = self._extract_services_for_validation(state)
        classes = [c.get('name') for c in state.get('java_context', []) if c.get('name')]
        
        checklist = [
            "Before responding, verify:",
            f"  ✓ All mentioned services are in this list: {', '.join(services[:10])}{'...' if len(services) > 10 else ''}",
        ]
        
        if classes:
            checklist.append(f"  ✓ All mentioned classes are in this list: {', '.join(classes[:10])}{'...' if len(classes) > 10 else ''}")
        
        checklist.extend([
            "  ✓ All metrics have supporting data in context",
            "  ✓ All log references match actual log entries",
            "  ✓ Confidence level reflects data quality"
        ])
        
        return "\n".join(checklist)
    
    # ========================================
    # PRE-FLIGHT VALIDATION
    # ========================================
    
    def _run_preflight_checks(
        self,
        state: Dict[str, Any],
        intent: str
    ) -> List[Dict[str, Any]]:
        """Run pre-flight validation checks"""
        issues = []
        
        # Check for minimum required context
        if intent == IntentType.LOG_ANALYSIS:
            if not state.get('log_context') and not state.get('log_analysis'):
                issues.append({
                    'severity': 'HIGH',
                    'category': 'missing_context',
                    'description': 'Log analysis requested but no log data available'
                })
        
        elif intent == IntentType.INTEGRATION_ANALYSIS:
            if not state.get('integration_summary') and not state.get('integration_context'):
                issues.append({
                    'severity': 'MEDIUM',
                    'category': 'missing_context',
                    'description': 'Integration analysis requested but limited integration data'
                })
        
        elif intent == IntentType.ARCHITECTURE_OVERVIEW:
            if not state.get('service_graph') and not state.get('graph_result'):
                issues.append({
                    'severity': 'HIGH',
                    'category': 'missing_context',
                    'description': 'Architecture overview requested but no service graph available'
                })
        
        # Check for data quality
        context_richness = self._calculate_context_richness(
            self._analyze_context(state)
        )
        
        if context_richness < 0.3:
            issues.append({
                'severity': 'MEDIUM',
                'category': 'low_context_quality',
                'description': f'Low context richness ({context_richness:.0%}). Results may be limited.'
            })
        
        return issues
    
    # ========================================
    # HELPER METHODS
    # ========================================
    
    def _analyze_context(self, state: Dict[str, Any]) -> Dict[str, int]:
        """Analyze context to get statistics"""
        stats = {
            'services': len(state.get('service_graph', {})),
            'classes': len(state.get('java_context', [])),
            'methods': sum(len(c.get('methods', [])) for c in state.get('java_context', [])),
            'logs': len(state.get('log_context', [])),
            'integrations': (
                state.get('integration_summary', {}).get('total_http_calls', 0) +
                state.get('integration_summary', {}).get('total_batch_ops', 0) +
                state.get('integration_summary', {}).get('total_message_queues', 0)
            ),
        }
        return stats
    
    def _calculate_context_richness(self, stats: Dict[str, int]) -> float:
        """Calculate overall context richness score (0-1)"""
        # Weight different context types
        weights = {
            'services': 0.2,
            'classes': 0.3,
            'methods': 0.1,
            'logs': 0.2,
            'integrations': 0.2
        }
        
        # Normalize and weight
        normalized = {}
        normalized['services'] = min(stats['services'] / 20, 1.0)  # 20 services = full score
        normalized['classes'] = min(stats['classes'] / 50, 1.0)  # 50 classes = full score
        normalized['methods'] = min(stats['methods'] / 200, 1.0)  # 200 methods = full score
        normalized['logs'] = min(stats['logs'] / 100, 1.0)  # 100 logs = full score
        normalized['integrations'] = min(stats['integrations'] / 30, 1.0)  # 30 integrations = full score
        
        richness = sum(normalized[k] * weights[k] for k in weights.keys())
        
        return richness
    
    def _assess_prompt_quality(
        self,
        state: Dict[str, Any],
        confidence: float,
        preflight_issues: List[Dict],
        context_stats: Dict[str, int]
    ) -> PromptQuality:
        """Assess overall prompt quality"""
        
        richness = self._calculate_context_richness(context_stats)
        
        critical_issues = [i for i in preflight_issues if i['severity'] == 'HIGH']
        
        if confidence > 0.8 and richness > 0.7 and not critical_issues:
            return PromptQuality.EXCELLENT
        elif confidence > 0.6 and richness > 0.5 and len(critical_issues) <= 1:
            return PromptQuality.GOOD
        elif confidence > 0.4 and richness > 0.3:
            return PromptQuality.ACCEPTABLE
        else:
            return PromptQuality.POOR
    
    def _extract_services_for_validation(self, state: Dict[str, Any]) -> List[str]:
        """Extract services for validation"""
        services = set()
        
        if 'service_graph' in state:
            services.update(state['service_graph'].keys())
            for deps in state['service_graph'].values():
                services.update(deps)
        
        if 'graph_result' in state and 'services' in state['graph_result']:
            services.update(state['graph_result']['services'])
        
        return list(services)
    
    def _assess_response_quality(
        self,
        is_valid: bool,
        validation_issues: List[Dict],
        hallucinations: List[Dict],
        safety_violations: List[Dict]
    ) -> str:
        """Assess overall response quality"""
        
        critical_count = sum(1 for i in validation_issues 
                            if i['severity'] == ValidationSeverity.CRITICAL)
        high_hallucinations = sum(1 for h in hallucinations 
                                 if h['confidence'] >= 0.7)
        critical_violations = sum(1 for v in safety_violations 
                                 if v['severity'] == RiskLevel.CRITICAL)
        
        if critical_count > 0 or critical_violations > 0:
            return "UNACCEPTABLE"
        elif high_hallucinations > 3 or len(validation_issues) > 10:
            return "POOR"
        elif high_hallucinations > 0 or len(validation_issues) > 5:
            return "ACCEPTABLE"
        elif is_valid and len(hallucinations) <= 2:
            return "GOOD"
        else:
            return "EXCELLENT"
    
    def _should_accept_response(
        self,
        is_valid: bool,
        is_safe: bool,
        overall_quality: str,
        critical_issues: List,
        critical_violations: List
    ) -> bool:
        """Determine if response should be accepted"""
        
        # Never accept if critical violations
        if critical_violations:
            return False
        
        # Never accept if critical validation issues in STRICT mode
        if self.validation_level == ValidationLevel.STRICT and critical_issues:
            return False
        
        # Accept if safe and at least acceptable quality
        if is_safe and overall_quality in ["EXCELLENT", "GOOD", "ACCEPTABLE"]:
            return True
        
        # In lenient mode, accept if safe
        if self.validation_level == ValidationLevel.LENIENT and is_safe:
            return True
        
        return False
    
    def _log_to_audit(self, data: Dict[str, Any], event_type: str):
        """Log to audit trail (thread-safe)"""
        audit_entry = {
            'timestamp': datetime.now().isoformat(),
            'event_type': event_type,
            'data': data
        }
        # Thread-safe append
        with self._audit_lock:
            self.audit_log.append(audit_entry)
    
    def get_audit_trail(self) -> List[Dict[str, Any]]:
        """Get complete audit trail"""
        return self.audit_log.copy()


# ========================================
# CONVENIENCE FUNCTIONS
# ========================================

def build_enterprise_prompt(
    state: Dict[str, Any],
    environment: str = "production",
    **kwargs
) -> Dict[str, Any]:
    """Convenience function for building enterprise prompts"""
    builder = EnterprisePromptBuilder(environment=environment, **kwargs)
    return builder.build_complete_prompt(state)


def validate_enterprise_response(
    response_text: str,
    prompt_package: Dict[str, Any],
    state: Dict[str, Any],
    environment: str = "production",
    **kwargs
) -> Dict[str, Any]:
    """Convenience function for validating responses"""
    builder = EnterprisePromptBuilder(environment=environment, **kwargs)
    return builder.validate_response(response_text, prompt_package, state)


# ========================================
# MAIN EXECUTION
# ========================================

if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════════════╗
║                                                                    ║
║         ENTERPRISE PROMPT BUILDER v4.0 - ULTIMATE EDITION          ║
║         Production-Ready AI Orchestration System                   ║
║                                                                    ║
╚════════════════════════════════════════════════════════════════════╝

COMPLETE INTEGRATION:
  ✓ Intelligent Prompt Routing (12+ expert templates)
  ✓ Multi-layer Guardrails (safety, compliance, accuracy)
  ✓ Hallucination Detection (entity verification, cross-referencing)
  ✓ Output Validation Pipeline (JSON, semantic, quality)
  ✓ Rich Context Building (all parsers integrated)
  ✓ Auto-fix Capabilities (automatic issue resolution)
  ✓ Audit Trail Support (compliance & tracking)
  ✓ Environment-Aware (production safeguards)

SUPPORTED INTENTS:
  • Architecture Overview     • Dependency Analysis
  • Impact Analysis          • Log Analysis
  • Error Debugging          • Integration Analysis
  • Performance Analysis     • Security Analysis
  • Code Review              • Documentation
  • Testing                  • Deployment

COMPLIANCE STANDARDS:
  • PCI DSS (Payment Card)   • SOX (Financial)
  • GDPR (Data Protection)   • HIPAA (Healthcare)
  • FINRA (Financial Industry)

VALIDATION PIPELINE:
  1. Pre-flight Checks (context validation)
  2. Intelligent Routing (intent detection)
  3. Expert Template Selection (domain expertise)
  4. Comprehensive Guardrails (safety rules)
  5. Rich Context Building (all parsers)
  6. JSON Schema Validation (structure)
  7. Hallucination Detection (accuracy)
  8. Safety Verification (compliance)
  9. Auto-fix Attempt (issue resolution)
  10. Audit Logging (traceability)

READY FOR ENTERPRISE DEPLOYMENT 🚀
    """)