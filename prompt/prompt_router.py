"""
Enterprise Prompt Router v3.0
Intelligent routing of prompts to appropriate templates

Features:
- Intent-based template selection
- Context-aware routing
- Multi-intent handling
- Template composition
- Dynamic template generation
- Fallback strategies
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
import re

logger = logging.getLogger("PromptRouter")


class IntentType:
    """Standardized intent types"""
    ARCHITECTURE_OVERVIEW = "architecture_overview"
    DEPENDENCY_ANALYSIS = "dependency_analysis"
    IMPACT_ANALYSIS = "impact_analysis"
    LOG_ANALYSIS = "log_analysis"
    ERROR_DEBUGGING = "error_debugging"
    INTEGRATION_ANALYSIS = "integration_analysis"
    PERFORMANCE_ANALYSIS = "performance_analysis"
    SECURITY_ANALYSIS = "security"
    CODE_REVIEW = "code_review"
    DOCUMENTATION = "documentation"
    TESTING = "testing"
    DEPLOYMENT = "deployment"
    GENERAL = "general"


class PromptRouter:
    """
    Routes user queries to appropriate prompt templates.
    Intelligently selects and combines templates based on intent and context.
    """
    
    # Intent detection patterns
    INTENT_PATTERNS = {
        IntentType.LOG_ANALYSIS: [
            r'\b(?:log|logs|logging)\b',
            r'\b(?:error|exception|stack\s*trace)\b',
            r'\b(?:debug|troubleshoot)\b.*\b(?:log|error)\b',
        ],
        IntentType.ERROR_DEBUGGING: [
            r'\b(?:debug|fix|resolve|troubleshoot)\b',
            r'\b(?:error|bug|issue|problem|failure)\b',
            r'\b(?:not\s*working|broken|failing)\b',
            r'\b(?:root\s*cause)\b',
        ],
        IntentType.INTEGRATION_ANALYSIS: [
            r'\b(?:integration|api|rest|http)\b',
            r'\b(?:client|call|request|response)\b',
            r'\b(?:kafka|rabbitmq|message\s*queue|mq)\b',
            r'\b(?:batch|async|scheduled)\b',
        ],
        IntentType.PERFORMANCE_ANALYSIS: [
            r'\b(?:performance|slow|latency|response\s*time)\b',
            r'\b(?:optimize|optimization|tuning)\b',
            r'\b(?:bottleneck|throughput|qps|tps)\b',
            r'\b(?:memory|cpu|resource)\b',
        ],
        IntentType.SECURITY_ANALYSIS: [
            r'\b(?:security|vulnerability|vulnerabilities)\b',
            r'\b(?:auth|authentication|authorization)\b',
            r'\b(?:xss|sql\s*injection|csrf|owasp)\b',
            r'\b(?:encryption|tls|ssl|certificate)\b',
            r'\b(?:pen\s*test|penetration|audit)\b',
        ],
        IntentType.ARCHITECTURE_OVERVIEW: [
            r'\b(?:architecture|design|structure)\b',
            r'\b(?:overview|diagram|topology)\b',
            r'\b(?:system|platform|infrastructure)\b',
            r'\b(?:pattern|approach|strategy)\b',
        ],
        IntentType.DEPENDENCY_ANALYSIS: [
            r'\b(?:dependency|dependencies|depends?\s*on)\b',
            r'\b(?:coupling|tight|loose)\b',
            r'\b(?:impact|affected|downstream)\b',
            r'\b(?:relationship|connection)\b',
        ],
        IntentType.IMPACT_ANALYSIS: [
            r'\b(?:impact|effect|consequence)\b',
            r'\b(?:what\s*if|if\s*we|affect)\b',
            r'\b(?:change|modify|update|delete)\b',
            r'\b(?:blast\s*radius|ripple\s*effect)\b',
        ],
        IntentType.CODE_REVIEW: [
            r'\b(?:review|code\s*review|quality)\b',
            r'\b(?:best\s*practice|anti\s*pattern)\b',
            r'\b(?:refactor|clean\s*up|improve)\b',
            r'\b(?:smell|technical\s*debt)\b',
        ],
        IntentType.DOCUMENTATION: [
            r'\b(?:document|documentation|readme)\b',
            r'\b(?:explain|describe|how\s*does)\b',
            r'\b(?:what\s*is|what\s*are)\b',
        ],
        IntentType.TESTING: [
            r'\b(?:test|testing|unit\s*test)\b',
            r'\b(?:coverage|test\s*case)\b',
            r'\b(?:integration\s*test|e2e\s*test)\b',
        ],
    }
    
    @staticmethod
    def detect_intent(
        question: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, float]:
        """
        Detect user intent from question and context.
        
        Args:
            question: User's question
            context: Additional context (logs, code, etc.)
        
        Returns:
            Tuple of (intent, confidence)
        """
        question_lower = question.lower()
        
        # Score each intent
        intent_scores = {}
        
        for intent, patterns in PromptRouter.INTENT_PATTERNS.items():
            score = 0
            for pattern in patterns:
                matches = re.findall(pattern, question_lower, re.IGNORECASE)
                score += len(matches)
            
            if score > 0:
                intent_scores[intent] = score
        
        # Context-based intent boosting
        if context:
            # Boost log_analysis if logs present
            if context.get('log_context') or context.get('log_analysis'):
                intent_scores[IntentType.LOG_ANALYSIS] = \
                    intent_scores.get(IntentType.LOG_ANALYSIS, 0) + 2
            
            # Boost integration_analysis if integration data present
            if context.get('integration_summary') or context.get('integration_context'):
                intent_scores[IntentType.INTEGRATION_ANALYSIS] = \
                    intent_scores.get(IntentType.INTEGRATION_ANALYSIS, 0) + 2
            
            # Boost architecture if service graph present
            if context.get('service_graph') or context.get('graph_result'):
                intent_scores[IntentType.ARCHITECTURE_OVERVIEW] = \
                    intent_scores.get(IntentType.ARCHITECTURE_OVERVIEW, 0) + 1
        
        # Get highest scoring intent
        if intent_scores:
            best_intent = max(intent_scores.items(), key=lambda x: x[1])
            confidence = min(best_intent[1] / 5.0, 1.0)  # Normalize to 0-1
            return best_intent[0], confidence
        
        return IntentType.GENERAL, 0.5
    
    @staticmethod
    def detect_multiple_intents(
        question: str,
        context: Optional[Dict[str, Any]] = None,
        threshold: float = 0.3
    ) -> List[Tuple[str, float]]:
        """
        Detect multiple intents in a complex query.
        
        Args:
            question: User's question
            context: Additional context
            threshold: Minimum confidence threshold
        
        Returns:
            List of (intent, confidence) tuples
        """
        question_lower = question.lower()
        
        # Score all intents
        intent_scores = {}
        
        for intent, patterns in PromptRouter.INTENT_PATTERNS.items():
            score = 0
            for pattern in patterns:
                matches = re.findall(pattern, question_lower, re.IGNORECASE)
                score += len(matches)
            
            if score > 0:
                confidence = min(score / 5.0, 1.0)
                if confidence >= threshold:
                    intent_scores[intent] = confidence
        
        # Context boosting (same as single intent)
        if context:
            if context.get('log_context') or context.get('log_analysis'):
                current = intent_scores.get(IntentType.LOG_ANALYSIS, 0)
                intent_scores[IntentType.LOG_ANALYSIS] = min(current + 0.3, 1.0)
            
            if context.get('integration_summary') or context.get('integration_context'):
                current = intent_scores.get(IntentType.INTEGRATION_ANALYSIS, 0)
                intent_scores[IntentType.INTEGRATION_ANALYSIS] = min(current + 0.3, 1.0)
        
        # Sort by confidence
        sorted_intents = sorted(intent_scores.items(), key=lambda x: x[1], reverse=True)
        
        return sorted_intents if sorted_intents else [(IntentType.GENERAL, 0.5)]
    
    @staticmethod
    def get_template(
        intent: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Get appropriate template for intent.
        
        Args:
            intent: Detected intent
            context: Additional context for template customization
        
        Returns:
            Template string
        """
        from prompt_templates import (
            ARCHITECTURE_TEMPLATE,
            DEPENDENCY_TEMPLATE,
            IMPACT_TEMPLATE,
            LOG_ANALYSIS_TEMPLATE,
            ERROR_DEBUGGING_TEMPLATE,
            INTEGRATION_ANALYSIS_TEMPLATE,
            PERFORMANCE_ANALYSIS_TEMPLATE,
            SECURITY_ANALYSIS_TEMPLATE,
            CODE_REVIEW_TEMPLATE,
            DOCUMENTATION_TEMPLATE,
            TESTING_TEMPLATE,
            GENERAL_TEMPLATE
        )
        
        template_map = {
            IntentType.ARCHITECTURE_OVERVIEW: ARCHITECTURE_TEMPLATE,
            IntentType.DEPENDENCY_ANALYSIS: DEPENDENCY_TEMPLATE,
            IntentType.IMPACT_ANALYSIS: IMPACT_TEMPLATE,
            IntentType.LOG_ANALYSIS: LOG_ANALYSIS_TEMPLATE,
            IntentType.ERROR_DEBUGGING: ERROR_DEBUGGING_TEMPLATE,
            IntentType.INTEGRATION_ANALYSIS: INTEGRATION_ANALYSIS_TEMPLATE,
            IntentType.PERFORMANCE_ANALYSIS: PERFORMANCE_ANALYSIS_TEMPLATE,
            IntentType.SECURITY_ANALYSIS: SECURITY_ANALYSIS_TEMPLATE,
            IntentType.CODE_REVIEW: CODE_REVIEW_TEMPLATE,
            IntentType.DOCUMENTATION: DOCUMENTATION_TEMPLATE,
            IntentType.TESTING: TESTING_TEMPLATE,
            IntentType.GENERAL: GENERAL_TEMPLATE,
        }
        
        template = template_map.get(intent, GENERAL_TEMPLATE)
        
        # Customize template based on context
        if context:
            template = PromptRouter._customize_template(template, context, intent)
        
        return template
    
    @staticmethod
    def get_composite_template(
        intents: List[Tuple[str, float]],
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create composite template for multiple intents.
        
        Args:
            intents: List of (intent, confidence) tuples
            context: Additional context
        
        Returns:
            Composite template
        """
        if len(intents) == 1:
            return PromptRouter.get_template(intents[0][0], context)
        
        # Get templates for top intents
        templates = []
        for intent, confidence in intents[:3]:  # Max 3 intents
            template = PromptRouter.get_template(intent, context)
            templates.append((template, intent, confidence))
        
        # Compose templates
        composite = """
You are analyzing a complex software system with multiple analytical perspectives.

"""
        
        for template, intent, confidence in templates:
            weight = "PRIMARY" if confidence > 0.7 else "SECONDARY"
            composite += f"""
--- {weight} FOCUS: {intent.upper().replace('_', ' ')} ---
{template}

"""
        
        composite += """
Integrate insights from all perspectives into a comprehensive analysis.
"""
        
        return composite
    
    @staticmethod
    def _customize_template(
        template: str,
        context: Dict[str, Any],
        intent: str
    ) -> str:
        """
        Customize template based on available context.
        
        Args:
            template: Base template
            context: Available context data
            intent: Intent type
        
        Returns:
            Customized template
        """
        customizations = []
        
        # Add context-specific instructions
        if context.get('log_analysis') and intent == IntentType.LOG_ANALYSIS:
            severity = context['log_analysis'].get('severity_level', 'UNKNOWN')
            customizations.append(f"""
Context Note: Log severity level is {severity}.
Focus your analysis accordingly.
""")
        
        if context.get('service_graph'):
            service_count = len(context['service_graph'])
            customizations.append(f"""
Context Note: System has {service_count} services.
Consider service mesh complexity in your analysis.
""")
        
        if context.get('java_context'):
            class_count = len(context['java_context'])
            customizations.append(f"""
Context Note: Analysis includes {class_count} Java classes.
Reference specific classes in your recommendations.
""")
        
        if context.get('integration_summary'):
            summary = context['integration_summary']
            http_calls = summary.get('total_http_calls', 0)
            if http_calls > 50:
                customizations.append(f"""
Context Note: System has {http_calls} HTTP integration points.
Pay special attention to integration reliability and error handling.
""")
        
        # Append customizations to template
        if customizations:
            template += "\n\n--- CONTEXT-SPECIFIC GUIDANCE ---\n"
            template += "\n".join(customizations)
        
        return template
    
    @staticmethod
    def route_query(
        question: str,
        context: Optional[Dict[str, Any]] = None,
        allow_multiple_intents: bool = True
    ) -> Dict[str, Any]:
        """
        Complete routing decision for a query.
        
        Args:
            question: User's question
            context: Available context
            allow_multiple_intents: Whether to detect multiple intents
        
        Returns:
            Routing decision with template and metadata
        """
        if allow_multiple_intents:
            intents = PromptRouter.detect_multiple_intents(question, context)
            primary_intent = intents[0][0]
            
            if len(intents) > 1:
                template = PromptRouter.get_composite_template(intents, context)
            else:
                template = PromptRouter.get_template(primary_intent, context)
        else:
            primary_intent, confidence = PromptRouter.detect_intent(question, context)
            intents = [(primary_intent, confidence)]
            template = PromptRouter.get_template(primary_intent, context)
        
        return {
            'primary_intent': primary_intent,
            'all_intents': intents,
            'template': template,
            'is_composite': len(intents) > 1,
            'confidence': intents[0][1]
        }
    
    @staticmethod
    def suggest_clarifications(
        question: str,
        context: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """
        Suggest clarifying questions if intent is unclear.
        
        Args:
            question: User's question
            context: Available context
        
        Returns:
            List of clarifying questions
        """
        intent, confidence = PromptRouter.detect_intent(question, context)
        
        suggestions = []
        
        if confidence < 0.4:
            suggestions.append(
                "Your question could be interpreted in multiple ways. "
                "Could you clarify what you're trying to understand?"
            )
            
            # Suggest specific clarifications based on available data
            if context:
                if context.get('log_context'):
                    suggestions.append("Are you analyzing errors from the logs?")
                
                if context.get('service_graph'):
                    suggestions.append("Are you interested in service dependencies?")
                
                if context.get('integration_summary'):
                    suggestions.append("Are you analyzing integration patterns?")
        
        return suggestions


# Convenience functions
def detect_intent(question: str, context: Optional[Dict] = None) -> Tuple[str, float]:
    """Detect user intent"""
    return PromptRouter.detect_intent(question, context)


def get_template(intent: str, context: Optional[Dict] = None) -> str:
    """Get template for intent"""
    return PromptRouter.get_template(intent, context)


def route_query(question: str, context: Optional[Dict] = None, **kwargs) -> Dict:
    """Route query to appropriate template"""
    return PromptRouter.route_query(question, context, **kwargs)