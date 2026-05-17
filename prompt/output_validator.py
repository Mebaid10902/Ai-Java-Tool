"""
Enterprise Output Validator v3.0
Comprehensive validation of LLM responses for production use

Features:
- JSON schema validation
- Semantic quality checks
- Completeness validation
- Consistency verification
- Format compliance
- Actionability assessment
- Multi-format support
"""

import json
import logging
import re
from typing import Dict, Any, List, Optional, Set, Tuple
from enum import Enum
from datetime import datetime

logger = logging.getLogger("OutputValidator")


# Configuration constants
class ValidationConstants:
    """Validation thresholds and limits"""
    
    # Summary length
    MIN_SUMMARY_WORDS = 10  # Minimum for meaningful summary
    MAX_SUMMARY_WORDS = 300  # Maximum for conciseness
    
    # Context quality
    MIN_FINDING_WORDS = 5  # Minimum words per finding
    MAX_GENERIC_PHRASES = 2  # Max generic phrases before flagging
    
    # Similarity thresholds
    SIMILARITY_THRESHOLD = 0.85  # For typo detection
    HIGH_CONFIDENCE = 0.7  # High confidence level

class ValidationLevel(Enum):
    """Validation strictness levels"""
    STRICT = "strict"  # Fail on any violation
    STANDARD = "standard"  # Fail on critical violations
    LENIENT = "lenient"  # Allow minor violations


class ValidationSeverity(Enum):
    """Severity of validation issues"""
    CRITICAL = "CRITICAL"  # Must fix
    HIGH = "HIGH"  # Should fix
    MEDIUM = "MEDIUM"  # Consider fixing
    LOW = "LOW"  # Optional
    INFO = "INFO"  # Informational


class OutputValidator:
    """
    Validates LLM outputs for correctness, completeness, and quality.
    Ensures responses meet enterprise standards.
    """
    
    # Required top-level keys for structured responses
    REQUIRED_KEYS = [
        "summary",
        "key_findings",
        "recommended_actions",
        "risk_analysis",
        "technical_details"
    ]
    
    # Optional but recommended keys
    RECOMMENDED_KEYS = [
        "root_cause",
        "confidence_level",
        "next_steps",
        "references"
    ]
    
    # Valid priority levels
    VALID_PRIORITIES = {"HIGH", "MEDIUM", "LOW", "CRITICAL"}
    
    # Valid risk levels
    VALID_RISK_LEVELS = {"CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"}
    
    @staticmethod
    def validate_json_response(
        text: str,
        validation_level: ValidationLevel = ValidationLevel.STANDARD,
        intent: str = "general"
    ) -> Tuple[bool, Dict[str, Any], List[Dict[str, Any]]]:
        """
        Comprehensive validation of JSON response.
        
        Args:
            text: LLM response text (should be JSON)
            validation_level: How strict to be
            intent: User intent for context-specific validation
        
        Returns:
            Tuple of (is_valid, parsed_json, list of validation issues)
        """
        issues = []
        parsed = None
        
        try:
            # Step 1: Parse JSON
            parsed = OutputValidator._parse_json(text)
            
            # Step 2: Schema validation
            schema_issues = OutputValidator._validate_schema(parsed, validation_level)
            issues.extend(schema_issues)
            
            # Step 3: Semantic validation
            semantic_issues = OutputValidator._validate_semantics(parsed, intent)
            issues.extend(semantic_issues)
            
            # Step 4: Completeness check
            completeness_issues = OutputValidator._validate_completeness(parsed)
            issues.extend(completeness_issues)
            
            # Step 5: Quality checks
            quality_issues = OutputValidator._validate_quality(parsed)
            issues.extend(quality_issues)
            
            # Step 6: Actionability check
            actionability_issues = OutputValidator._validate_actionability(parsed)
            issues.extend(actionability_issues)
            
            # Step 7: Consistency checks
            consistency_issues = OutputValidator._validate_consistency(parsed)
            issues.extend(consistency_issues)
            
            # Determine if valid based on validation level
            is_valid = OutputValidator._determine_validity(issues, validation_level)
            
            logger.info(f"Validation complete: {len(issues)} issues found, valid={is_valid}")
            
            return is_valid, parsed, issues
            
        except json.JSONDecodeError as e:
            issues.append({
                'severity': ValidationSeverity.CRITICAL,
                'category': 'json_parsing',
                'description': f"Invalid JSON: {str(e)}",
                'location': f"Position {e.pos}",
                'suggestion': "Ensure response is valid JSON format"
            })
            return False, None, issues
            
        except Exception as e:
            logger.error(f"Validation error: {e}", exc_info=True)
            issues.append({
                'severity': ValidationSeverity.CRITICAL,
                'category': 'validation_error',
                'description': f"Validation failed: {str(e)}",
                'suggestion': "Review response format"
            })
            return False, None, issues
    
    @staticmethod
    def _parse_json(text: str) -> Dict[str, Any]:
        """
        Parse JSON from text, handling common formatting issues.
        
        Args:
            text: Text that should contain JSON
        
        Returns:
            Parsed JSON object
        """
        # Try direct parsing first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # Try to extract JSON from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # Try to find JSON object in text
        brace_match = re.search(r'\{.*\}', text, re.DOTALL)
        if brace_match:
            try:
                return json.loads(brace_match.group(0))
            except json.JSONDecodeError:
                pass
        
        # If all else fails, raise original error
        return json.loads(text)
    
    @staticmethod
    def _validate_schema(
        parsed: Dict[str, Any],
        validation_level: ValidationLevel
    ) -> List[Dict[str, Any]]:
        """Validate JSON schema structure"""
        issues = []
        
        # Check required keys
        for key in OutputValidator.REQUIRED_KEYS:
            if key not in parsed:
                severity = (ValidationSeverity.CRITICAL 
                          if validation_level == ValidationLevel.STRICT 
                          else ValidationSeverity.HIGH)
                
                issues.append({
                    'severity': severity,
                    'category': 'missing_field',
                    'description': f"Missing required field: '{key}'",
                    'field': key,
                    'suggestion': f"Add '{key}' field to response"
                })
        
        # Check recommended keys
        if validation_level == ValidationLevel.STRICT:
            for key in OutputValidator.RECOMMENDED_KEYS:
                if key not in parsed:
                    issues.append({
                        'severity': ValidationSeverity.MEDIUM,
                        'category': 'missing_recommended_field',
                        'description': f"Missing recommended field: '{key}'",
                        'field': key,
                        'suggestion': f"Consider adding '{key}' field"
                    })
        
        # Validate field types
        type_validations = {
            'summary': str,
            'key_findings': list,
            'recommended_actions': list,
            'risk_analysis': dict,
            'technical_details': dict
        }
        
        for field, expected_type in type_validations.items():
            if field in parsed:
                if not isinstance(parsed[field], expected_type):
                    issues.append({
                        'severity': ValidationSeverity.HIGH,
                        'category': 'type_mismatch',
                        'description': f"Field '{field}' should be {expected_type.__name__}",
                        'field': field,
                        'actual_type': type(parsed[field]).__name__,
                        'expected_type': expected_type.__name__
                    })
        
        # Validate nested structures
        if 'recommended_actions' in parsed and isinstance(parsed['recommended_actions'], list):
            for i, action in enumerate(parsed['recommended_actions']):
                if isinstance(action, dict):
                    required_action_fields = ['action', 'priority']
                    for field in required_action_fields:
                        if field not in action:
                            issues.append({
                                'severity': ValidationSeverity.MEDIUM,
                                'category': 'incomplete_action',
                                'description': f"Action {i+1} missing '{field}' field",
                                'field': f"recommended_actions[{i}].{field}"
                            })
                    
                    # Validate priority
                    if 'priority' in action:
                        priority = action['priority'].upper() if isinstance(action['priority'], str) else str(action['priority'])
                        if priority not in OutputValidator.VALID_PRIORITIES:
                            issues.append({
                                'severity': ValidationSeverity.MEDIUM,
                                'category': 'invalid_priority',
                                'description': f"Invalid priority '{action['priority']}' in action {i+1}",
                                'valid_values': list(OutputValidator.VALID_PRIORITIES)
                            })
        
        # Validate risk_analysis structure
        if 'risk_analysis' in parsed and isinstance(parsed['risk_analysis'], dict):
            risk = parsed['risk_analysis']
            if 'level' in risk:
                level = risk['level'].upper() if isinstance(risk['level'], str) else str(risk['level'])
                if level not in OutputValidator.VALID_RISK_LEVELS:
                    issues.append({
                        'severity': ValidationSeverity.MEDIUM,
                        'category': 'invalid_risk_level',
                        'description': f"Invalid risk level '{risk['level']}'",
                        'valid_values': list(OutputValidator.VALID_RISK_LEVELS)
                    })
        
        return issues
    
    @staticmethod
    def _validate_semantics(
        parsed: Dict[str, Any],
        intent: str
    ) -> List[Dict[str, Any]]:
        """Validate semantic correctness for intent"""
        issues = []
        
        # Intent-specific validation
        if intent == "log_analysis" or intent == "error_debugging":
            # Should have root_cause for error analysis
            if 'root_cause' not in parsed or not parsed.get('root_cause'):
                issues.append({
                    'severity': ValidationSeverity.MEDIUM,
                    'category': 'missing_root_cause',
                    'description': "Error analysis should include root cause",
                    'intent': intent
                })
        
        elif intent == "security":
            # Security analysis should have risk assessment
            if 'risk_analysis' not in parsed or not parsed.get('risk_analysis'):
                issues.append({
                    'severity': ValidationSeverity.HIGH,
                    'category': 'missing_security_risk',
                    'description': "Security analysis must include risk assessment",
                    'intent': intent
                })
            
            # Should identify specific vulnerabilities
            if 'technical_details' in parsed:
                tech = parsed['technical_details']
                if 'vulnerabilities' not in tech and 'security_issues' not in tech:
                    issues.append({
                        'severity': ValidationSeverity.MEDIUM,
                        'category': 'missing_vulnerability_details',
                        'description': "Security analysis should identify specific vulnerabilities"
                    })
        
        elif intent == "performance_analysis":
            # Should include metrics
            if 'technical_details' in parsed:
                tech = parsed['technical_details']
                if 'metrics' not in tech or not tech.get('metrics'):
                    issues.append({
                        'severity': ValidationSeverity.MEDIUM,
                        'category': 'missing_performance_metrics',
                        'description': "Performance analysis should include metrics"
                    })
        
        return issues
    
    @staticmethod
    def _validate_completeness(parsed: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check response completeness"""
        issues = []
        
        # Check for empty collections
        if 'key_findings' in parsed:
            if not parsed['key_findings']:
                issues.append({
                    'severity': ValidationSeverity.HIGH,
                    'category': 'empty_findings',
                    'description': "No key findings provided",
                    'suggestion': "Include at least one key finding"
                })
            elif len(parsed['key_findings']) < 2:
                issues.append({
                    'severity': ValidationSeverity.LOW,
                    'category': 'minimal_findings',
                    'description': "Only one key finding provided",
                    'suggestion': "Consider providing more detailed findings"
                })
        
        if 'recommended_actions' in parsed:
            if not parsed['recommended_actions']:
                issues.append({
                    'severity': ValidationSeverity.HIGH,
                    'category': 'no_recommendations',
                    'description': "No recommended actions provided",
                    'suggestion': "Include actionable recommendations"
                })
        
        # Check for empty strings
        for key in ['summary', 'root_cause']:
            if key in parsed:
                value = parsed[key]
                if isinstance(value, str) and not value.strip():
                    issues.append({
                        'severity': ValidationSeverity.MEDIUM,
                        'category': 'empty_field',
                        'description': f"Field '{key}' is empty",
                        'field': key
                    })
        
        return issues
    
    @staticmethod
    def _validate_quality(parsed: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate content quality"""
        issues = []
        
        # Check summary length and quality
# Check summary length and quality (use constants)
        if 'summary' in parsed:
            summary = parsed['summary']
            if isinstance(summary, str):
                word_count = len(summary.split())
                
                if word_count < ValidationConstants.MIN_SUMMARY_WORDS:
                    issues.append({
                        'severity': ValidationSeverity.MEDIUM,
                        'category': 'summary_too_short',
                        'description': f"Summary is too brief ({word_count} words)",
                        'suggestion': f"Provide more comprehensive summary ({ValidationConstants.MIN_SUMMARY_WORDS}-{ValidationConstants.MAX_SUMMARY_WORDS} words)"
                    })
                elif word_count > ValidationConstants.MAX_SUMMARY_WORDS:
                    issues.append({
                        'severity': ValidationSeverity.LOW,
                        'category': 'summary_too_long',
                        'description': f"Summary is too long ({word_count} words)",
                        'suggestion': f"Keep summary concise ({ValidationConstants.MIN_SUMMARY_WORDS}-{ValidationConstants.MAX_SUMMARY_WORDS} words)"
                    })
                
                # Check for generic phrases
                generic_phrases = [
                    "further investigation needed",
                    "more information required",
                    "cannot determine",
                    "insufficient data"
                ]
                
                summary_lower = summary.lower()
                generic_found = [p for p in generic_phrases if p in summary_lower]
                if generic_found and len(generic_found) > ValidationConstants.MAX_GENERIC_PHRASES:
                    issues.append({
                        'severity': ValidationSeverity.MEDIUM,
                        'category': 'generic_summary',
                        'description': "Summary contains too many generic phrases",
                        'phrases': generic_found,
                        'suggestion': "Provide more specific analysis"
                    })
        # Check findings quality (use constants)
        if 'key_findings' in parsed and isinstance(parsed['key_findings'], list):
            for i, finding in enumerate(parsed['key_findings']):
                if isinstance(finding, str):
                    if len(finding.split()) < ValidationConstants.MIN_FINDING_WORDS:
                        issues.append({
                            'severity': ValidationSeverity.LOW,
                            'category': 'finding_too_brief',
                            'description': f"Finding {i+1} is too brief",
                            'finding_index': i
                        })
        
        # Check for confidence/uncertainty indicators
        if 'confidence_level' not in parsed:
            # Check if uncertainty is expressed in text
            uncertainty_patterns = [
                r'\b(?:might|maybe|possibly|perhaps|likely|probably)\b',
                r'\b(?:uncertain|unclear|unknown|ambiguous)\b'
            ]
            
            text = json.dumps(parsed)
            uncertainty_found = any(re.search(p, text, re.IGNORECASE) 
                                  for p in uncertainty_patterns)
            
            if uncertainty_found:
                issues.append({
                    'severity': ValidationSeverity.LOW,
                    'category': 'missing_confidence_level',
                    'description': "Response expresses uncertainty but no confidence level provided",
                    'suggestion': "Add 'confidence_level' field"
                })
        
        return issues
    
    @staticmethod
    def _validate_actionability(parsed: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate that recommendations are actionable"""
        issues = []
        
        if 'recommended_actions' in parsed and isinstance(parsed['recommended_actions'], list):
            for i, action in enumerate(parsed['recommended_actions']):
                if isinstance(action, dict):
                    action_text = action.get('action', '')
                    
                    if isinstance(action_text, str):
                        # Check for vague language
                        vague_patterns = [
                            r'\b(?:consider|might want to|should probably|could)\b',
                            r'\b(?:review|check|investigate|analyze)\b(?! (?:the|how|whether|if))',
                            r'\b(?:improve|enhance|optimize)\b(?! (?:by|through|using))',
                        ]
                        
                        vague_count = sum(1 for p in vague_patterns 
                                        if re.search(p, action_text, re.IGNORECASE))
                        
                        if vague_count >= 2:
                            issues.append({
                                'severity': ValidationSeverity.MEDIUM,
                                'category': 'vague_action',
                                'description': f"Action {i+1} is too vague",
                                'action': action_text[:100],
                                'suggestion': "Provide specific, concrete steps"
                            })
                        
                        # Check for missing implementation details
                        if 'effort' not in action and 'steps' not in action:
                            issues.append({
                                'severity': ValidationSeverity.LOW,
                                'category': 'missing_implementation_details',
                                'description': f"Action {i+1} lacks implementation details",
                                'suggestion': "Add effort estimate or implementation steps"
                            })
        
        return issues
    
    @staticmethod
    def _validate_consistency(parsed: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Validate internal consistency"""
        issues = []
        
        # Check risk level consistency with recommended actions
        if 'risk_analysis' in parsed and 'recommended_actions' in parsed:
            risk_level = parsed['risk_analysis'].get('level', '').upper()
            actions = parsed['recommended_actions']
            
            if risk_level in ['CRITICAL', 'HIGH']:
                # Should have at least one HIGH priority action
                high_priority_actions = [
                    a for a in actions 
                    if isinstance(a, dict) and a.get('priority', '').upper() in ['CRITICAL', 'HIGH']
                ]
                
                if not high_priority_actions:
                    issues.append({
                        'severity': ValidationSeverity.MEDIUM,
                        'category': 'inconsistent_priority',
                        'description': f"Risk level is {risk_level} but no high-priority actions",
                        'suggestion': "Ensure action priorities match risk level"
                    })
            
            elif risk_level == 'LOW' and actions:
                # Most actions should be LOW or MEDIUM priority
                high_priority_count = sum(
                    1 for a in actions 
                    if isinstance(a, dict) and a.get('priority', '').upper() in ['CRITICAL', 'HIGH']
                )
                
                if high_priority_count > len(actions) / 2:
                    issues.append({
                        'severity': ValidationSeverity.LOW,
                        'category': 'inconsistent_priority',
                        'description': "Risk level is LOW but many high-priority actions",
                        'suggestion': "Review priority assignments"
                    })
        
        # Check that technical details align with findings
        if 'technical_details' in parsed and 'key_findings' in parsed:
            tech_details = parsed['technical_details']
            findings = parsed['key_findings']
            
            # If findings mention components, they should be in technical_details
            if findings and isinstance(findings, list):
                findings_text = ' '.join(str(f) for f in findings)
                
                # Extract component mentions
                component_pattern = r'\b[A-Z][a-zA-Z0-9]*(?:Service|Controller|Repository)\b'
                mentioned_components = set(re.findall(component_pattern, findings_text))
                
                if mentioned_components:
                    listed_components = set(tech_details.get('affected_components', []))
                    
                    missing_components = mentioned_components - listed_components
                    if missing_components:
                        issues.append({
                            'severity': ValidationSeverity.LOW,
                            'category': 'missing_technical_details',
                            'description': "Components mentioned in findings not listed in technical details",
                            'components': list(missing_components)
                        })
        
        return issues
    
    @staticmethod
    def _determine_validity(
        issues: List[Dict[str, Any]],
        validation_level: ValidationLevel
    ) -> bool:
        """Determine if response is valid based on issues and validation level"""
        
        if not issues:
            return True
        
        # Count by severity
        critical_count = sum(1 for i in issues if i['severity'] == ValidationSeverity.CRITICAL)
        high_count = sum(1 for i in issues if i['severity'] == ValidationSeverity.HIGH)
        
        if validation_level == ValidationLevel.STRICT:
            # No critical or high severity issues
            return critical_count == 0 and high_count == 0
        
        elif validation_level == ValidationLevel.STANDARD:
            # No critical issues
            return critical_count == 0
        
        else:  # LENIENT
            # Only fail on multiple critical issues
            return critical_count < 2
    
    @staticmethod
    def generate_validation_report(
        is_valid: bool,
        issues: List[Dict[str, Any]],
        include_suggestions: bool = True
    ) -> str:
        """
        Generate human-readable validation report.
        
        Args:
            is_valid: Whether validation passed
            issues: List of validation issues
            include_suggestions: Include suggestions in report
        
        Returns:
            Formatted report
        """
        lines = [
            "=" * 70,
            "OUTPUT VALIDATION REPORT",
            "=" * 70,
            f"Status: {'✓ VALID' if is_valid else '✗ INVALID'}",
            f"Total Issues: {len(issues)}",
            ""
        ]
        
        if not issues:
            lines.append("✓ No issues found. Response meets all quality standards.")
            return "\n".join(lines)
        
        # Group by severity
        by_severity = {}
        for issue in issues:
            severity = issue['severity'].value
            if severity not in by_severity:
                by_severity[severity] = []
            by_severity[severity].append(issue)
        
        # Report by severity
        for severity in [ValidationSeverity.CRITICAL, ValidationSeverity.HIGH, 
                        ValidationSeverity.MEDIUM, ValidationSeverity.LOW, 
                        ValidationSeverity.INFO]:
            severity_key = severity.value
            if severity_key in by_severity:
                severity_issues = by_severity[severity_key]
                lines.append(f"\n{severity_key} ({len(severity_issues)} issues):")
                lines.append("-" * 70)
                
                for i, issue in enumerate(severity_issues, 1):
                    lines.append(f"\n  {i}. {issue['description']}")
                    
                    if 'field' in issue:
                        lines.append(f"     Field: {issue['field']}")
                    
                    if include_suggestions and 'suggestion' in issue:
                        lines.append(f"     Suggestion: {issue['suggestion']}")
        
        return "\n".join(lines)
    
    @staticmethod
    def validate_and_fix(
        text: str,
        validation_level: ValidationLevel = ValidationLevel.STANDARD
    ) -> Tuple[bool, Dict[str, Any], List[Dict[str, Any]]]:
        """
        Validate and attempt automatic fixes for common issues.
        
        Args:
            text: Response text
            validation_level: Validation strictness
        
        Returns:
            Tuple of (is_valid, fixed_json, issues)
        """
        is_valid, parsed, issues = OutputValidator.validate_json_response(
            text, validation_level
        )
        
        if parsed and issues:
            # Attempt fixes
            fixed = OutputValidator._apply_fixes(parsed, issues)
            
            # Re-validate
            is_valid_after_fix, _, remaining_issues = OutputValidator.validate_json_response(
                json.dumps(fixed), validation_level
            )
            
            return is_valid_after_fix, fixed, remaining_issues
        
        return is_valid, parsed, issues
    
    @staticmethod
    def _apply_fixes(parsed: Dict[str, Any], issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Apply automatic fixes where possible"""
        fixed = parsed.copy()
        
        for issue in issues:
            category = issue.get('category')
            
            # Add empty arrays/dicts for missing fields
            if category == 'missing_field':
                field = issue.get('field')
                if field and field not in fixed:
                    if field in ['key_findings', 'recommended_actions']:
                        fixed[field] = []
                    elif field in ['risk_analysis', 'technical_details']:
                        fixed[field] = {}
                    else:
                        fixed[field] = ""
            
            # Normalize priority values
            elif category == 'invalid_priority':
                if 'recommended_actions' in fixed:
                    for action in fixed['recommended_actions']:
                        if isinstance(action, dict) and 'priority' in action:
                            # Try to map to valid priority
                            priority_map = {
                                'very high': 'HIGH',
                                'very low': 'LOW',
                                'normal': 'MEDIUM',
                                'urgent': 'CRITICAL'
                            }
                            priority_lower = str(action['priority']).lower()
                            if priority_lower in priority_map:
                                action['priority'] = priority_map[priority_lower]
        
        return fixed


# Convenience functions
def validate_response(text: str, **kwargs) -> Tuple[bool, Dict, List]:
    """Validate JSON response"""
    return OutputValidator.validate_json_response(text, **kwargs)


def generate_report(is_valid: bool, issues: List[Dict]) -> str:
    """Generate validation report"""
    return OutputValidator.generate_validation_report(is_valid, issues)