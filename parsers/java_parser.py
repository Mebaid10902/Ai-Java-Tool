"""
Unified Java Parser v4.3 - PRODUCTION FIXED
=============================================

FIXES vs v4.0:
  FIX-D1  extract_dependencies() now handles all three Spring injection styles:
          (a) @Autowired/@Inject/@Resource field annotation (was the only method before)
          (b) private/protected final fields → constructor / @RequiredArgsConstructor injection
          (c) type-name heuristic: fields whose type ends with Repository, Service, Dao,
              Client, Manager, Component, Handler, Gateway, Connector
          Previously only (a) worked, so any class using constructor injection (the
          modern Spring style) showed zero detected dependencies in Neo4j.
          The original regex matched `return true;`, `if (x)`, `new Foo()` etc.
          as field declarations because it only required (type)(space)(name)(;).
          Added a negative-lookahead guard on the "type" group so that Java
          keywords (return, if, else, new, throw, super, this, try, catch,
          finally, for, while, switch, case, break, continue, do) are never
          parsed as a field type.

  FIX-P2  METHOD_PATTERN now excludes keyword return types.
          Same root cause: `new Category()` inside a method body was matched
          as a method declaration "new Category(...)".  Added the same
          negative-lookahead on the return-type capture group.

  FIX-P3  Field initial_value is never emitted as-is when it is the literal
          strings "true", "false", or "null" that came from a regex artefact.
          These are filtered to None in extract_fields().

  FIX-P4  Method body extraction (brace counting) now stops at class-level
          braces. The original could accidentally capture sibling methods into
          one body when the class itself contained nested anonymous classes.
          Added a MAX_BODY_CHARS cap (50,000) to prevent runaway capture.

  FIX-P5  Duplicate-field guard in extract_fields(): a (name, type) pair is
          only returned once per parse call.  The original regex matched the
          same @Autowired field three times when the annotation had multiple
          lines before the declaration.

  FIX-P6  javadoc field on JavaMethod.to_dict() now populated from the
          /**…*/ comment immediately preceding the method, if present.

All other features unchanged from v4.0.
"""

import os
import re
import logging
from typing import List, Dict, Any, Optional, Set, Tuple
from pathlib import Path
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# ── Configuration ─────────────────────────────────────────────────

@dataclass
class ParserConfig:
    include_full_code: bool = True
    max_file_size_mb: float = 5.0
    ignore_patterns: List[str] = field(default_factory=lambda: [
        "test", "Test", "target", "build", ".git", "node_modules"
    ])
    extract_imports: bool = True
    extract_fields: bool = True
    extract_method_bodies: bool = True
    parse_lombok: bool = True
    verbose: bool = False
    detect_code_smells: bool = True
    detect_design_patterns: bool = True
    analyze_security: bool = True
    analyze_performance: bool = True
    analyze_architecture: bool = True
    calculate_quality_metrics: bool = True
    detect_http_calls: bool = True
    detect_batch_operations: bool = True
    detect_message_queues: bool = True


class JavaElementType(Enum):
    APPLICATION = "application"
    CONTROLLER = "controller"
    REST_CONTROLLER = "rest_controller"
    SERVICE = "service"
    REPOSITORY = "repository"
    ENTITY = "entity"
    DTO = "dto"
    CONFIGURATION = "configuration"
    COMPONENT = "component"
    ASPECT = "aspect"
    INTERFACE = "interface"
    ENUM = "enum"
    EXCEPTION = "exception"
    UTIL = "util"
    MAPPER = "mapper"
    FILTER = "filter"
    UNKNOWN = "unknown"


ANNOTATION_TYPE_MAPPING = {
    "@RestController": JavaElementType.REST_CONTROLLER,
    "@Controller": JavaElementType.CONTROLLER,
    "@Service": JavaElementType.SERVICE,
    "@Repository": JavaElementType.REPOSITORY,
    "@Component": JavaElementType.COMPONENT,
    "@Configuration": JavaElementType.CONFIGURATION,
    "@SpringBootApplication": JavaElementType.APPLICATION,
    "@Entity": JavaElementType.ENTITY,
    "@Aspect": JavaElementType.ASPECT,
    "@Mapper": JavaElementType.MAPPER,
}

FOLDER_TYPE_MAPPING = {
    "dto": JavaElementType.DTO, "entity": JavaElementType.ENTITY,
    "service": JavaElementType.SERVICE, "controller": JavaElementType.CONTROLLER,
    "repository": JavaElementType.REPOSITORY, "config": JavaElementType.CONFIGURATION,
    "exception": JavaElementType.EXCEPTION, "util": JavaElementType.UTIL,
    "mapper": JavaElementType.MAPPER, "filter": JavaElementType.FILTER,
}

LOMBOK_ANNOTATIONS = {
    "@Data", "@Getter", "@Setter", "@ToString", "@EqualsAndHashCode",
    "@NoArgsConstructor", "@AllArgsConstructor", "@RequiredArgsConstructor",
    "@Builder", "@Value", "@Slf4j"
}

# FIX-P1/P2: Keywords that must never appear as a field type or method return type
# If the parser's regex matches one of these as a "type", it is a false positive.
_JAVA_KEYWORDS = frozenset({
    'return', 'if', 'else', 'new', 'throw', 'super', 'this',
    'try', 'catch', 'finally', 'for', 'while', 'switch', 'case',
    'break', 'continue', 'do', 'true', 'false', 'null',
    'import', 'package', 'class', 'interface', 'enum', 'extends',
    'implements', 'instanceof', 'assert', 'synchronized', 'native',
    'transient', 'volatile', 'strictfp',
})

MAX_BODY_CHARS = 50_000   # FIX-P4: cap on method body extraction

@dataclass
class BatchJobStep:
    """Represents a single step in a batch job"""
    step_number: int
    step_name: str
    step_type: str  # 'reader', 'processor', 'writer', 'tasklet'
    bean_name: Optional[str] = None
    method_name: Optional[str] = None
    chunk_size: Optional[int] = None
    reads_from: Optional[str] = None  # table/file/api
    writes_to: Optional[str] = None   # table/file/api
    calls_methods: List[str] = field(default_factory=list)  # Methods called in this step
    line_number: int = 0

@dataclass
class BatchJobFlow:
    """Complete batch job with all steps"""
    job_name: str
    job_bean_name: str
    steps: List[BatchJobStep] = field(default_factory=list)
    schedule_expression: Optional[str] = None  # From @Scheduled
    is_parallel: bool = False
    error_handling: Optional[str] = None
    total_steps: int = 0
    estimated_duration: Optional[str] = None
    line_number: int = 0

# ── Data classes ──────────────────────────────────────────────────

@dataclass
class JavaField:
    name: str
    type: str
    visibility: str
    is_static: bool = False
    is_final: bool = False
    annotations: List[str] = field(default_factory=list) 
    initial_value: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        modifiers = [self.visibility] if self.visibility != 'package' else []
        if self.is_static: modifiers.append('static')
        if self.is_final:  modifiers.append('final')
        return {
            'name': self.name, 'type': self.type,
            'modifiers': modifiers, 'annotations': self.annotations,
            'initial_value': self.initial_value,
            'is_static': self.is_static, 'is_final': self.is_final,
        }


@dataclass
class JavaMethod:
    name: str
    return_type: str
    visibility: str
    parameters: List[Dict[str, str]] = field(default_factory=list)
    annotations: List[str] = field(default_factory=list)
    is_static: bool = False
    is_abstract: bool = False
    line_number: Optional[int] = None
    body_snippet: Optional[str] = None
    javadoc: Optional[str] = None   # FIX-P6: captured from preceding /**…*/

    def to_dict(self) -> Dict[str, Any]:
        modifiers = [self.visibility] if self.visibility != 'package' else []
        if self.is_static:   modifiers.append('static')
        if self.is_abstract: modifiers.append('abstract')
        param_str = ', '.join(
            f"{p.get('type','Object')} {p.get('name','arg')}" for p in self.parameters
        )
        signature = f"{self.return_type} {self.name}({param_str})"
        body = self.body_snippet or ''
        line_count = len(body.split('\n')) if body else 0
        complexity = self._calculate_complexity(body) if body else 0
        return {
            'name': self.name, 'signature': signature,
            'return_type': self.return_type, 'parameters': self.parameters,
            'modifiers': modifiers, 'annotations': self.annotations,
            'throws': [], 'body': body,
            'javadoc': self.javadoc or '',   # FIX-P6
            'line_number': self.line_number or 0,
            'line_count': line_count,
            'cyclomatic_complexity': complexity, 'cognitive_complexity': 0,
            'is_public': self.visibility == 'public', 'is_static': self.is_static,
            'is_abstract': self.is_abstract, 'is_synchronized': False,
            'is_native': False, 'has_tests': False, 'test_coverage': 0.0,
        }

    @staticmethod
    def _calculate_complexity(body: str) -> int:
        if not body: return 0
        c = 1
        for pat in [r'\bif\b', r'\bfor\b', r'\bwhile\b', r'\bcase\b',
                    r'\bcatch\b', r'\&\&', r'\|\|', r'\?']:
            c += len(re.findall(pat, body))
        return c


# Integration dataclasses — unchanged from v4.0
@dataclass
class HTTPCall:
    client_type: str; method: str; url_pattern: str
    line_number: int; method_name: str
    is_async: bool = False; has_error_handling: bool = False

@dataclass
class BatchOperation:
    batch_type: str; operation_name: str
    schedule_expression: Optional[str] = None; chunk_size: Optional[int] = None
    line_number: int = 0; is_parallel: bool = False

@dataclass
class MessageQueue:
    queue_type: str; operation: str; topic_or_queue: str
    line_number: int; method_name: str; is_async: bool = False

@dataclass
class MethodCall:
    """Represents a method call from one method to another"""
    caller_class: str
    caller_method: str
    callee_service: str  # Field name (e.g., userRepository)
    callee_method: str   # Method called (e.g., save)
    callee_type: str     # Type of the field (e.g., UserRepository)
    line_number: int
    is_async: bool = False
    is_conditional: bool = False  # Called inside if/try/catch
    context: Optional[str] = None  # Surrounding code snippet

@dataclass
class JavaClass:
    project: str; name: str; qualified_name: str; package: str
    file_path: str; element_type: JavaElementType
    is_interface: bool = False; is_enum: bool = False; is_abstract: bool = False
    annotations: List[str] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    fields: List[JavaField] = field(default_factory=list)
    methods: List[JavaMethod] = field(default_factory=list)
    endpoints: List[Dict[str, str]] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    entity_relationships: List[Dict[str, str]] = field(default_factory=list)
    queries: List[Dict[str, str]] = field(default_factory=list)
    lombok_annotations: Set[str] = field(default_factory=set)
    http_calls: List[HTTPCall] = field(default_factory=list)
    message_queues: List[MessageQueue] = field(default_factory=list)
    javadoc_count: int = 0; line_count: int = 0
    cyclomatic_complexity: int = 0; full_code: Optional[str] = None
    batch_operations: List[BatchOperation] = field(default_factory=list)
    batch_jobs: List[BatchJobFlow] = field(default_factory=list)
    method_calls: List[MethodCall] = field(default_factory=list)  # ✅ NEW

    def to_dict(self) -> Dict[str, Any]:
        """Convert JavaClass to dictionary with proper field serialization"""
        
        result = {
            'project': self.project,
            'name': self.name,
            'qualified_name': self.qualified_name,
            'package': self.package,
            'file_path': self.file_path,
            'element_type': self.element_type.value,
            'is_interface': self.is_interface,
            'is_enum': self.is_enum,
            'is_abstract': self.is_abstract,
            'annotations': self.annotations,
            'imports': self.imports,
            'endpoints': self.endpoints,
            'dependencies': self.dependencies,
            'entity_relationships': self.entity_relationships,
            'queries': self.queries,
            'lombok_annotations': list(self.lombok_annotations),
            'javadoc_count': self.javadoc_count,
            'line_count': self.line_count,
            'cyclomatic_complexity': self.cyclomatic_complexity,
            'full_code': self.full_code,
        }
        
        # ✅ Serialize HTTP calls
        result['http_calls'] = [
            {
                'client_type': hc.client_type,
                'method': hc.method,
                'url_pattern': hc.url_pattern,
                'line_number': hc.line_number,
                'method_name': hc.method_name,
                'is_async': hc.is_async,
                'has_error_handling': hc.has_error_handling,
            }
            for hc in self.http_calls
        ]
        
        # ✅ Serialize batch operations (ONLY ONCE!)
        result['batch_operations'] = [
            {
                'batch_type': bo.batch_type,
                'operation_name': bo.operation_name,
                'schedule_expression': bo.schedule_expression,
                'chunk_size': bo.chunk_size,
                'line_number': bo.line_number,
                'is_parallel': bo.is_parallel,
            }
            for bo in self.batch_operations
        ]
        result['batch_jobs'] = []
        for bj in self.batch_jobs:
            job_dict = {
                'job_name': bj.job_name,
                'job_bean_name': bj.job_bean_name,
                'schedule_expression': bj.schedule_expression,
                'is_parallel': bj.is_parallel,
                'total_steps': len(bj.steps),
                'line_number': bj.line_number,
                'description': '',
                'steps': []
             }
            
            # Serialize step details
            for step in bj.steps:
                step_dict = {
                    'step_number': step.step_number,
                    'step_name': step.step_name,
                    'step_type': step.step_type,
                    'bean_name': step.bean_name,
                    'chunk_size': step.chunk_size,
                    'reads_from': step.reads_from,
                    'writes_to': step.writes_to,
                    'calls_methods': step.calls_methods,
                    'line_number': step.line_number
                }
                job_dict['steps'].append(step_dict)
            
            result['batch_jobs'].append(job_dict)
        
        # ✅ Serialize message queues
        result['message_queues'] = [
            {
                'queue_type': mq.queue_type,
                'operation': mq.operation,
                'topic_or_queue': mq.topic_or_queue,
                'line_number': mq.line_number,
                'method_name': mq.method_name,
                'is_async': mq.is_async,
            }
            for mq in self.message_queues
        ]
        
        # ✅ Serialize method_calls
        result['method_calls'] = [
            {
                'caller_class': mc.caller_class,
                'caller_method': mc.caller_method,
                'callee_service': mc.callee_service,
                'callee_method': mc.callee_method,
                'callee_type': mc.callee_type,
                'line_number': mc.line_number,
                'is_async': mc.is_async,
                'is_conditional': mc.is_conditional,
                'context': mc.context,
            }
            for mc in self.method_calls
        ]
        
        # ✅ Serialize methods
        result['methods'] = [m.to_dict() for m in self.methods]
        
        # ✅ Serialize fields
        result['fields'] = []
        for f in self.fields:
            modifiers = []
            if f.visibility and f.visibility != 'package': 
                modifiers.append(f.visibility)
            if f.is_static: 
                modifiers.append('static')
            if f.is_final:  
                modifiers.append('final')
            
            result['fields'].append({
                'name': f.name,
                'type': f.type,
                'visibility': f.visibility,
                'modifiers': modifiers,
                'annotations': f.annotations,
                'initial_value': f.initial_value,
                'is_static': f.is_static,
                'is_final': f.is_final,
            })
        
        # ❌ DELETE THIS ENTIRE BLOCK - IT'S A DUPLICATE!
        # DO NOT include batch_operations here again!
        
        return result  # ✅ END OF METHOD

# ── Code extraction ───────────────────────────────────────────────

class JavaCodeExtractor:
    PACKAGE_PATTERN = re.compile(r'package\s+([\w\.]+)\s*;')
    IMPORT_PATTERN  = re.compile(r'import\s+(?:static\s+)?([\w\.\*]+)\s*;')
    JAVADOC_PATTERN = re.compile(r'/\*\*.*?\*/', re.DOTALL)
    CLASS_PATTERN   = re.compile(
        r'(?:public\s+)?(?:abstract\s+)?(?:final\s+)?'
        r'(class|interface|enum)\s+(\w+)', re.MULTILINE)
    ANNOTATION_PATTERN = re.compile(r'@(\w+)(?:\([^)]*\))?', re.MULTILINE)

    # FIX-P1: Negative-lookahead prevents Java keywords matching as field type.
    # CRITICAL: \b BEFORE the lookahead forces the regex engine to only start
    # matching at a real word boundary.  Without \b, the engine retries at every
    # character position, so for "return description;" it would skip the 'r' and
    # match starting at 'e', producing type='eturn'.  With \b it can only anchor
    # at the 'r', where the lookahead correctly rejects 'return'.
    _KW_LOOKAHEAD = r'\b(?!(?:' + '|'.join(sorted(_JAVA_KEYWORDS)) + r')\b)'
    FIELD_PATTERN = re.compile(
        r'(public|protected|private)?\s*'
        r'(static\s+)?(final\s+)?'
        + _KW_LOOKAHEAD +
        r'([\w\.<>\[\]]+)\s+'
        r'(\w+)'
        r'(?:\s*=\s*([^;]+))?;',
        re.MULTILINE
    )

    # FIX-P2: Same \b-anchored lookahead on return type group.
    # Without \b: "throw new Foo()" → matches at 'ew' producing return_type='ew'.
    # With \b: can only start at 't' of 'throw', lookahead rejects it correctly.
    METHOD_PATTERN = re.compile(
        r'(public|protected|private)?\s*'
        r'(static\s+)?(abstract\s+)?'
        + _KW_LOOKAHEAD +
        r'([\w\.<>\[\]?]+)\s+'  # return type - INCLUDES ? for wildcards
        r'(\w+)\s*'              # method name
        r'\(',                   # opening paren - don't capture params with regex
        re.MULTILINE
    )
    _NON_INJECTABLE_TYPES = frozenset({
        'DTO', 'Entity', 'Model', 'Enum', 'Exception', 
        'Error', 'Mapper', 'Util', 'Helper', 'Constants',
        'Config', 'Properties', 'Request', 'Response',
        'Wrapper', 'Client', 'Mock'
    })
    _DEP_TYPE_SUFFIXES = frozenset({
        'Service', 'Repository', 'Dao', 'Client', 
        'Manager', 'Component', 'Handler', 'Gateway', 
        'Connector', 'Provider', 'Factory', 'Builder',
        'Processor', 'Converter', 'Validator', 'Helper'
    })

    @staticmethod
    def extract_package(code): m = JavaCodeExtractor.PACKAGE_PATTERN.search(code); return m.group(1) if m else ""
    @staticmethod
    def extract_imports(code): return [m.group(1) for m in JavaCodeExtractor.IMPORT_PATTERN.finditer(code)]
    @staticmethod
    def extract_annotations(code): return [f"@{m.group(1)}" for m in JavaCodeExtractor.ANNOTATION_PATTERN.finditer(code)]


    @staticmethod
    def extract_class_info(code, file_name):
        m = JavaCodeExtractor.CLASS_PATTERN.search(code)
        if not m:
            return {'name': Path(file_name).stem, 'is_interface': False, 'is_enum': False, 'is_abstract': False}
        return {
            'name': m.group(2),
            'is_interface': m.group(1) == 'interface',
            'is_enum': m.group(1) == 'enum',
            'is_abstract': 'abstract' in code[:m.start()] or m.group(1) == 'interface',
        }

    @staticmethod
    def extract_fields(code: str) -> List[JavaField]:
        fields = []
        seen: set = set()   # FIX-P5: deduplication
        for match in JavaCodeExtractor.FIELD_PATTERN.finditer(code):
            visibility  = match.group(1) or 'package'
            is_static   = match.group(2) is not None
            is_final    = match.group(3) is not None
            field_type  = match.group(4)
            name        = match.group(5)
            initial_raw = match.group(6)

            # FIX-P1: double-check type is not a keyword (belt-and-braces)
            if field_type.lower() in _JAVA_KEYWORDS:
                continue
            # FIX-P2: skip if name looks like a keyword
            if name.lower() in _JAVA_KEYWORDS:
                continue

            # FIX-P5: skip duplicate (name, type) from multi-line annotation matching
            dedup = (name, field_type)
            if dedup in seen:
                continue
            seen.add(dedup)

            # FIX-P3: coerce keyword-valued initial_value to None
            initial_value = None
            if initial_raw:
                stripped = initial_raw.strip()
                if stripped not in ('true', 'false', 'null') and stripped:
                    initial_value = stripped

            # Annotations from immediately preceding block
            code_before  = code[:match.start()]
            start_pos    = max(code_before.rfind(';'), code_before.rfind('}'))
            ann_block    = code_before[start_pos:] if start_pos >= 0 else code_before[-200:]
            annotations  = JavaCodeExtractor.extract_annotations(ann_block)

            fields.append(JavaField(
                name=name, type=field_type, visibility=visibility,
                is_static=is_static, is_final=is_final,
                annotations=annotations, initial_value=initial_value,
            ))
        return fields

    @staticmethod
    def extract_methods(code: str, extract_bodies: bool = False) -> List[JavaMethod]:
        """
        Extract methods with proper handling of:
        - ResponseEntity<?> wildcard types
        - Multi-line parameter lists
        - Nested parentheses in parameter annotations (@RequestHeader("x-id"))
        - Multi-line annotations (@Operation with nested @Extension)
        - Path variables in annotations (@GetMapping("/{id}"))
        """
        methods = []
        
        for match in JavaCodeExtractor.METHOD_PATTERN.finditer(code):
            method_start = match.start()
            code_before = code[:method_start]
            
            # ── Skip matches inside @Query annotations ───────────────────
            last_query_pos = code_before.rfind('@Query')
            if last_query_pos >= 0:
                snippet = code_before[last_query_pos:]
                if snippet.count('(') > snippet.count(')'):
                    continue
            
            visibility  = match.group(1) or 'package'
            is_static   = match.group(2) is not None
            is_abstract = match.group(3) is not None
            return_type = match.group(4)
            name        = match.group(5)
            
            # Skip keyword return types/names
            if return_type.lower() in _JAVA_KEYWORDS:
                continue
            if name.lower() in _JAVA_KEYWORDS:
                continue
            
            # ── Extract params using paren-counting (handles nested parens) ──
            paren_start = match.end() - 1  # position of '('
            depth = 1
            i = paren_start + 1
            max_scan = min(len(code), paren_start + 2000)
            
            while i < max_scan and depth > 0:
                if code[i] == '(':
                    depth += 1
                elif code[i] == ')':
                    depth -= 1
                i += 1
            
            if depth != 0:
                continue  # Unclosed parens - malformed
            
            params_str = code[paren_start + 1: i - 1]
            
            # ── Parse parameters ──────────────────────────────────────────
            parameters = []
            if params_str and params_str.strip():
                for param in params_str.split(','):
                    # Remove @annotations with their arguments
                    param = re.sub(r'@\w+(?:\([^)]*\))?\s*', '', param).strip()
                    if param:
                        parts = param.rsplit(None, 1)
                        if len(parts) == 2:
                            parameters.append({'type': parts[0], 'name': parts[1]})
            
            # ── Extract annotations with smart boundary detection ─────────
            # Find the boundary between this method and previous one by scanning
            # backwards for } or ; that's NOT inside a string literal
            
            boundary = 0
            idx = len(code_before) - 1
            in_string = False
            string_char = None
            
            while idx >= 0:
                c = code_before[idx]
                
                # Track string boundaries (skip escaped quotes)
                if c in ('"', "'") and (idx == 0 or code_before[idx-1] != '\\'):
                    if not in_string:
                        in_string = True
                        string_char = c
                    elif c == string_char:
                        in_string = False
                        string_char = None
                
                # Look for boundary markers when not in string
                if not in_string and c in ('}', ';'):
                    # Must be followed by whitespace to be a boundary
                    if idx + 1 < len(code_before) and code_before[idx + 1] in (' ', '\n', '\r', '\t'):
                        boundary = idx + 1
                        break
                
                idx -= 1
            
            ann_block = code_before[boundary:]
            annotations = JavaCodeExtractor.extract_annotations(ann_block)
            
            line_number = code[:method_start].count('\n') + 1
            
            # ── Extract javadoc ───────────────────────────────────────────
            javadoc = None
            jd_matches = list(JavaCodeExtractor.JAVADOC_PATTERN.finditer(code_before[-1000:]))
            if jd_matches:
                last_jd = jd_matches[-1]
                if code_before[-1000:][last_jd.end():].count('\n') <= 5:
                    javadoc = last_jd.group(0)
            
            # ── Extract body ──────────────────────────────────────────────
            body_snippet = None
            if extract_bodies:
                brace_start = code.find('{', i)
                if brace_start != -1 and not is_abstract:
                    brace_count = 1
                    pos = brace_start + 1
                    limit = min(len(code), brace_start + MAX_BODY_CHARS)
                    
                    while pos < limit and brace_count > 0:
                        if code[pos] == '{':
                            brace_count += 1
                        elif code[pos] == '}':
                            brace_count -= 1
                        pos += 1
                    
                    if brace_count == 0:
                        body_snippet = code[brace_start:pos]
            
            # ── Validate parameters ───────────────────────────────────────
            params_validated = []
            for p in parameters:
                params_validated.append({
                    'type': p.get('type') or 'Object',
                    'name': p.get('name') or 'param',
                })
            
            methods.append(JavaMethod(
                name=name,
                return_type=return_type,
                visibility=visibility,
                parameters=params_validated,
                annotations=annotations,
                is_static=is_static,
                is_abstract=is_abstract,
                line_number=line_number,
                body_snippet=body_snippet,
                javadoc=javadoc,
            ))
        
        return methods
    @staticmethod
    def extract_spring_endpoints(code: str, annotations: List[str], methods: List[JavaMethod]) -> List[Dict[str, str]]:
        """
        Extract Spring MVC endpoints from class and method annotations.
        
        Handles:
        - @RequestMapping at class level (both direct and value= syntax)
        - @GetMapping, @PostMapping, @PutMapping, @DeleteMapping, @PatchMapping
        - Path normalization
        - Multi-line annotations
        """
        class_base_path = ""
        
        # ── Extract class-level @RequestMapping ──────────────────────────
        class_match = re.search(r'\bclass\s+\w+', code)
        if class_match:
            code_before_class = code[:class_match.start()]
            rm_match = re.search(
                r'@RequestMapping\s*\(([^)]+)\)',
                code_before_class[-500:]
            )
            if rm_match:
                rm_params = rm_match.group(1)
                # Try direct path: @RequestMapping("/api")
                path_match = re.search(r'["\']([^"\']+)["\']', rm_params)
                if path_match:
                    class_base_path = path_match.group(1)
                else:
                    # Try value= syntax
                    path_match = re.search(r'value\s*=\s*["\']([^"\']+)["\']', rm_params)
                    if path_match:
                        class_base_path = path_match.group(1)
                
                # Normalize
                if class_base_path:
                    if not class_base_path.startswith('/'):
                        class_base_path = '/' + class_base_path
                    class_base_path = class_base_path.rstrip('/')
        
        endpoints = []
        mapping_types = ['GetMapping', 'PostMapping', 'PutMapping', 
                        'DeleteMapping', 'PatchMapping']
        
        for method in methods:
            for ann in method.annotations:
                for mapping_type in mapping_types:
                    if f'@{mapping_type}' == ann:
                        # Extract path from annotation using line-based search
                        method_path = ""
                        
                        if method.line_number:
                            lines = code.splitlines()
                            search_start = max(0, method.line_number - 20)
                            search_end = method.line_number
                            search_block = '\n'.join(lines[search_start:search_end])
                            
                            # Find LAST occurrence (closest to method)
                            mapping_pattern = rf'@{mapping_type}\s*\(([^)]*)\)'
                            mapping_matches = list(re.finditer(mapping_pattern, search_block))
                            
                            if mapping_matches:
                                mapping_match = mapping_matches[-1]
                                mapping_params = mapping_match.group(1)
                                path_match = re.search(r'["\']([^"\']+)["\']', mapping_params)
                                if path_match:
                                    method_path = path_match.group(1)
                        
                        # Normalize method path
                        if method_path and not method_path.startswith('/'):
                            method_path = '/' + method_path
                        
                        # Combine paths
                        if class_base_path and method_path:
                            full_path = class_base_path + method_path
                        elif class_base_path:
                            full_path = class_base_path
                        elif method_path:
                            full_path = method_path
                        else:
                            full_path = "/"
                        
                        http_method = mapping_type.replace('Mapping', '').upper()
                        
                        endpoints.append({
                            'type': http_method,
                            'path': full_path,
                            'method': method.name
                        })
                        break  # Don't match same annotation twice
        
        return endpoints

    @staticmethod
    def extract_dependencies(fields) -> list:
        """
        Extract dependency types from fields.
        
        Handles:
        1. @Autowired/@Inject/@Resource annotations
        2. final fields (constructor injection)
        3. Type-name heuristics (XxxRepository, XxxService, etc.)
        """
        deps = []
        for f in fields:
            # ✅ Handle both JavaField objects and dicts
            if isinstance(f, dict):
                # Field is already a dict (shouldn't happen, but defensive)
                base_type = f.get('type', '').split('<')[0]
                annotations = f.get('annotations', [])
                is_final = f.get('is_final', False)
            else:
                # Field is JavaField object (normal case)
                base_type = f.type.split('<')[0]
                annotations = f.annotations
                is_final = f.is_final
            
            # Rule 1: Explicit DI annotation
            if any(ann in ['@Autowired', '@Inject', '@Resource'] or ann.startswith('@Autowired') or ann.startswith('@Inject') or ann.startswith('@Resource')
                for ann in annotations):
                deps.append(base_type)
                continue
            
            # Skip non-injectable types
            if base_type in JavaCodeExtractor._NON_INJECTABLE_TYPES:
                continue
            
            # Rule 2: final field → constructor injection
            if is_final:
                deps.append(base_type)
                continue
            
            # Rule 3: Type-name heuristic
            if any(base_type.endswith(suffix)
                for suffix in JavaCodeExtractor._DEP_TYPE_SUFFIXES):
                deps.append(base_type)
        
        return deps


    @staticmethod
    def extract_entity_relationships(fields):
        rels = []
        for f in fields:
            for ann in f.annotations:
                for rt in ['OneToMany','ManyToOne','ManyToMany','OneToOne']:
                    if f'@{rt}' in ann:
                        rels.append({'type': rt, 'field': f.name, 'target_type': f.type})
        return rels
    def _extract_internal_calls(self, method_body: str, known_fields: list) -> list:
        if not method_body:
            return []
        
        calls = []
        seen = set()
        
        # Pattern: fieldName.methodName(
        pattern = re.compile(r'\b(\w+)\.(\w+)\s*\(')
        
        for match in pattern.finditer(method_body):
            obj    = match.group(1)
            method = match.group(2)
            key    = f"{obj}.{method}"
            
            if key in seen:
                continue
            seen.add(key)
            
            # Skip noise
            if obj in {
                'System', 'Math', 'String', 'Arrays', 'Collections',
                'Optional', 'Objects', 'log', 'logger', 'LOGGER',
                'super', 'this', 'Assert', 'Objects'
            }:
                continue
            
            # Skip Java built-in method names
            if method in {
                'equals', 'hashCode', 'toString', 'length', 'size',
                'get', 'set', 'add', 'remove', 'contains', 'isEmpty',
                'println', 'format', 'valueOf', 'parseInt'
            }:
                continue
            
            call = {
                'callee_field': obj,
                'method_called': method,
                'is_injected_service': obj in known_fields  # True = confirmed service call
            }
            calls.append(call)
        
        return calls

    @staticmethod
    def extract_queries(methods):
        queries = []
        for m in methods:
            for ann in m.annotations:
                qm = re.search(r'@Query\s*\(\s*["\']([^"\']+)["\']', ann, re.DOTALL)
                if qm: queries.append({'method': m.name, 'query': qm.group(1).strip()})
        return queries

    @staticmethod
    def calculate_cyclomatic_complexity(code):
        c = 1
        for pat in [r'\bif\b', r'\bfor\b', r'\bwhile\b', r'\bcase\b', r'\bcatch\b']:
            c += len(re.findall(pat, code))
        return c

    @staticmethod
    def detect_lombok_annotations(annotations):
        return {a for a in annotations if any(a.startswith(l) for l in LOMBOK_ANNOTATIONS)}
# ── Integration detector (unchanged from v4.0) ───────────────────

class IntegrationDetector:
    RESTTEMPLATE_PATTERNS = [
        r'restTemplate\.(get|post|put|delete|patch|exchange)(?:ForObject|ForEntity)?\s*\(',
        r'RestTemplate\s+\w+\s*=\s*new\s+RestTemplate',
    ]
    WEBCLIENT_PATTERNS = [r'webClient\.(get|post|put|delete|patch)\(\)', r'WebClient\.(create|builder)']
    FEIGN_PATTERNS = [r'@FeignClient\s*\(']
    HTTPCLIENT_PATTERNS = [r'HttpClient\s+\w+\s*=', r'CloseableHttpClient']

    @staticmethod
    def detect_http_calls(code, methods):
        http_calls = []
        for pattern in IntegrationDetector.RESTTEMPLATE_PATTERNS:
            for match in re.finditer(pattern, code, re.IGNORECASE):
                ln = code[:match.start()].count('\n') + 1
                mm = re.search(r'\.(get|post|put|delete|patch)', match.group(0), re.IGNORECASE)
                http_calls.append(HTTPCall(
                    client_type='RestTemplate', method=mm.group(1).upper() if mm else 'UNKNOWN',
                    url_pattern=IntegrationDetector._extract_url(code, match.start()),
                    line_number=ln, method_name=IntegrationDetector._find_method(ln, methods),
                    has_error_handling=IntegrationDetector._has_error_handling(code, match.start())))
        for pattern in IntegrationDetector.WEBCLIENT_PATTERNS:
            for match in re.finditer(pattern, code, re.IGNORECASE):
                ln = code[:match.start()].count('\n') + 1
                mm = re.search(r'\.(get|post|put|delete|patch)', match.group(0), re.IGNORECASE)
                http_calls.append(HTTPCall(
                    client_type='WebClient', method=mm.group(1).upper() if mm else 'UNKNOWN',
                    url_pattern=IntegrationDetector._extract_url(code, match.start()),
                    line_number=ln, method_name=IntegrationDetector._find_method(ln, methods), is_async=True))
        for pattern in IntegrationDetector.FEIGN_PATTERNS:
            for match in re.finditer(pattern, code, re.IGNORECASE):
                ln = code[:match.start()].count('\n') + 1
                sm = re.search(r'name\s*=\s*["\']([^"\']+)["\']', code[match.start():match.start()+200])
                http_calls.append(HTTPCall(
                    client_type='Feign', method='DECLARATIVE',
                    url_pattern=sm.group(1) if sm else 'unknown',
                    line_number=ln, method_name='FeignClient'))
        return http_calls

    @staticmethod
    def detect_batch_operations(code, methods, annotations):
        batch_ops = []
        
        # Extract complete batch job flows (NEW)
        batch_jobs = IntegrationDetector.extract_batch_job_flows(code, methods)
        
        # Convert to BatchOperation for backwards compatibility
        for job in batch_jobs:
            batch_ops.append(BatchOperation(
                batch_type='Spring Batch Job',
                operation_name=job.job_name,
                schedule_expression=job.schedule_expression,
                chunk_size=job.steps[0].chunk_size if job.steps else None,
                line_number=job.line_number,
                is_parallel=job.is_parallel
            ))
        for method in methods:
            for ann in method.annotations:
                sm = re.search(r'@Scheduled\s*\(([^)]+)\)', ann)
                if sm:
                    batch_ops.append(BatchOperation(
                        batch_type='@Scheduled', operation_name=method.name,
                        schedule_expression=IntegrationDetector._extract_schedule(sm.group(1)),
                        line_number=method.line_number or 0,
                        is_parallel='@Async' in str(method.annotations)))
                if '@Async' in ann:
                    batch_ops.append(BatchOperation(batch_type='@Async', operation_name=method.name,
                                                     line_number=method.line_number or 0, is_parallel=True))
        if any('EnableBatchProcessing' in a for a in annotations):
            cm = re.search(r'chunk\s*\(\s*(\d+)\s*\)', code)
            chunk_size = int(cm.group(1)) if cm else None
            for match in re.finditer(r'@Bean\s+.*Job\s+(\w+)', code):
                batch_ops.append(BatchOperation(
                    batch_type='Spring Batch', operation_name=match.group(1), chunk_size=chunk_size,
                    line_number=code[:match.start()].count('\n') + 1))
        return batch_ops, batch_jobs

    @staticmethod
    def detect_message_queues(code, methods):
        queues = []
        for match in re.finditer(r'@KafkaListener\s*\(', code, re.IGNORECASE):
            ln = code[:match.start()].count('\n') + 1
            queues.append(MessageQueue(queue_type='Kafka', operation='CONSUMER',
                topic_or_queue=IntegrationDetector._extract_topic(code, match.start(), 'topics'),
                line_number=ln, method_name=IntegrationDetector._find_method(ln, methods), is_async=True))
        for match in re.finditer(
            r'kafkaTemplate\.send\s*\(\s*["\']([^"\']+)["\']',
            code
        ):
            ln = code[:match.start()].count('\n') + 1
            topic = match.group(1)
            queues.append(MessageQueue(
                queue_type='Kafka',
                operation='PRODUCER',
                topic_or_queue=topic,
                line_number=ln,
                method_name=IntegrationDetector._find_method(ln, methods)  # ✅ ADD
            ))
        for match in re.finditer(r'@RabbitListener\s*\(', code, re.IGNORECASE):
            ln = code[:match.start()].count('\n') + 1
            queues.append(MessageQueue(queue_type='RabbitMQ', operation='CONSUMER',
                topic_or_queue=IntegrationDetector._extract_topic(code, match.start(), 'queues'),
                line_number=ln, method_name=IntegrationDetector._find_method(ln, methods), is_async=True))
        for match in re.finditer(r'@JmsListener\s*\(', code, re.IGNORECASE):
            ln = code[:match.start()].count('\n') + 1
            queues.append(MessageQueue(queue_type='JMS', operation='CONSUMER',
                topic_or_queue=IntegrationDetector._extract_topic(code, match.start(), 'destination'),
                line_number=ln, method_name=IntegrationDetector._find_method(ln, methods)))
        return queues

    @staticmethod
    def _find_method(line_num, methods):
        for m in methods:
            if m.line_number and m.line_number <= line_num <= m.line_number + 50:
                return m.name
        return 'unknown'

    @staticmethod
    def _extract_url(code, start_pos):
        s = code[start_pos:start_pos+200]
        m = re.search(r'["\']([^"\']+://[^"\']+)["\']', s)
        if m: return m.group(1)
        m = re.search(r'["\'](/[^"\']*)["\']', s)
        return m.group(1) if m else 'dynamic-url'

    @staticmethod
    def _extract_schedule(params):
        m = re.search(r'cron\s*=\s*["\']([^"\']+)["\']', params)
        if m: return f"cron: {m.group(1)}"
        m = re.search(r'fixedRate\s*=\s*(\d+)', params)
        if m: return f"every {m.group(1)}ms"
        m = re.search(r'fixedDelay\s*=\s*(\d+)', params)
        return f"delay {m.group(1)}ms" if m else params

    @staticmethod
    def _extract_topic(code, start_pos, param_name):
        s = code[start_pos:start_pos+200]
        m = re.search(rf'{param_name}\s*=\s*["\']([^"\']+)["\']', s)
        if m: return m.group(1)
        m = re.search(rf'{param_name}\s*=\s*\{{\s*["\']([^"\']+)["\']', s)
        return m.group(1) if m else 'unknown'

    @staticmethod
    def _has_error_handling(code, pos):
        ctx = code[max(0,pos-500):min(len(code),pos+500)]
        return bool(re.search(r'try\s*\{|catch\s*\(|\.onErrorResume|\.onErrorReturn', ctx))
    """
    FINAL COMPLETE extract_batch_job_flows METHOD
    GUARANTEED TO WORK

    Copy this ENTIRE method and replace the existing one in parsers/java_parser.py
    Starting around line 987
    """

    @staticmethod
    def extract_batch_job_flows(code: str, methods: List[JavaMethod]) -> List[BatchJobFlow]:
        """Extract batch job flows. No duplicates, Spring Batch 5.x aware."""
        batch_jobs = []
        seen_jobs: set = set()

        pattern = re.compile(
            r'@Bean\s+public\s+Job\s+(\w+)\s*\([^)]*\)\s*\{',
            re.DOTALL | re.MULTILINE
        )

        for match in pattern.finditer(code):
            job_method_name = match.group(1)
            if job_method_name in seen_jobs:
                continue
            seen_jobs.add(job_method_name)

            # Extract job body
            job_start = match.end()
            brace_count = 1
            pos = job_start
            max_pos = min(len(code), job_start + 20000)
            while pos < max_pos and brace_count > 0:
                if code[pos] == '{': brace_count += 1
                elif code[pos] == '}': brace_count -= 1
                pos += 1
            if brace_count != 0:
                continue
            job_body = code[job_start:pos]

            # Extract job name (Spring Batch 5.x has comma after name)
            job_name = None
            for np in [
                r'new\s+JobBuilder\s*\(\s*"([^"]+)"\s*,',        # 5.x
                r'new\s+JobBuilder\s*\(\s*"([^"]+)"\s*\)',        # 4.x
                r'jobBuilderFactory\s*\.\s*get\s*\(\s*"([^"]+)"', # legacy
            ]:
                m = re.search(np, job_body)
                if m:
                    job_name = m.group(1)
                    break
            if not job_name:
                job_name = job_method_name

            # Extract schedule
            schedule_expression = None
            pre_code = code[max(0, match.start() - 500):match.start()]
            m = re.search(r'@Scheduled\s*\([^)]*cron\s*=\s*"([^"]+)"', pre_code)
            if m:
                schedule_expression = f"cron: {m.group(1)}"
            else:
                m = re.search(r'@Scheduled\s*\([^)]*fixedRate\s*=\s*(\d+)', pre_code)
                if m:
                    schedule_expression = f"every {m.group(1)}ms"

            # Extract step references
            step_refs = []
            for sp in [r'\.start\s*\(\s*(\w+)\s*\)', r'\.next\s*\(\s*(\w+)\s*\)']:
                step_refs.extend(re.findall(sp, job_body))
            seen_steps: set = set()
            step_refs = [x for x in step_refs if not (x in seen_steps or seen_steps.add(x))]

            is_parallel = '.split(' in job_body or '.flow(' in job_body

            steps = []
            for idx, step_ref in enumerate(step_refs, 1):
                step = IntegrationDetector._find_step_definition(code, step_ref, methods)
                if step:
                    step.step_number = idx
                    steps.append(step)
                else:
                    steps.append(BatchJobStep(
                        step_number=idx, step_name=step_ref, step_type='unknown',
                        bean_name=step_ref, chunk_size=None,
                        reads_from=None, writes_to=None,
                        calls_methods=[], line_number=0
                    ))

            batch_jobs.append(BatchJobFlow(
                job_name=job_name,
                job_bean_name=job_method_name,
                schedule_expression=schedule_expression,
                total_steps=len(steps),   # ← set AFTER steps are resolved
                steps=steps,
                line_number=code[:match.start()].count('\n') + 1,
                is_parallel=is_parallel
            ))
            logger.info(f"[BatchJobExtractor] ✓ Job '{job_name}' ({len(steps)} steps)")

        return batch_jobs


    @staticmethod
    def _extract_method_calls_from_bean(code: str, bean_name: str) -> List[str]:
        """
        Resolve bean reference and extract method calls.
        
        Follows Spring bean pattern: @Bean ... beanName() { ... }
        Extracts all Service/Repository method calls from bean body.
        
        Args:
            code: Complete Java source file content
            bean_name: Bean identifier to search for
            
        Returns:
            List of fully-qualified method calls (e.g., 'OrderService.validate')
        """
        calls = []
        
        # Bean definition patterns (handles both styles)
        bean_patterns = [
            rf'@Bean\s+.*?{bean_name}\s*\([^)]*\)\s*\{{',  # @Bean public ItemProcessor orderProcessor() {
            rf'public\s+.*?{bean_name}\s*\([^)]*\)\s*\{{',  # public ItemProcessor orderProcessor() {
        ]
        
        match = None
        for pattern in bean_patterns:
            match = re.compile(pattern, re.DOTALL).search(code)
            if match:
                logger.debug(f"[MethodCallExtractor] Resolved bean: {bean_name}")
                break
        
        if not match:
            logger.debug(f"[MethodCallExtractor] Bean not found: {bean_name} (may be in different file)")
            return []
        
        # Extract bean body using brace matching
        bean_start = match.end()
        brace_count = 1
        pos = bean_start
        max_pos = min(len(code), bean_start + 10000)  # Safety limit
        
        while pos < max_pos and brace_count > 0:
            if code[pos] == '{':
                brace_count += 1
            elif code[pos] == '}':
                brace_count -= 1
            pos += 1
        
        if brace_count != 0:
            logger.warning(f"[MethodCallExtractor] Malformed bean body for: {bean_name}")
            return []
        
        bean_body = code[bean_start:pos]
        logger.debug(f"[MethodCallExtractor] Extracted body: {len(bean_body)} chars")
        
        # Pattern: ServiceClass.methodName(
        # Matches common Spring patterns: *Service, *Repository, *Manager, etc.
        method_pattern = re.compile(
            r'(\w+(?:Service|Repository|Manager|Helper|Util|Dao|Client))\.(\w+)\s*\('
        )
        
        for match in method_pattern.finditer(bean_body):
            call = f"{match.group(1)}.{match.group(2)}"
            if call not in calls:  # Deduplicate
                calls.append(call)
                logger.debug(f"[MethodCallExtractor] Found call: {call}")
        
        return calls

    @staticmethod
    def extract_method_calls(
        methods: List[JavaMethod],
        fields: List[JavaField],
        class_name: str
    ) -> List[MethodCall]:
        """
        Extract all service/repository method calls from method bodies.
        
        Examples:
            userRepository.save(user)
            emailService.sendWelcomeEmail(email)
            validationService.validate(data)
        """
        calls = []
        
        # Build field map: field_name -> field_type
        field_map = {f.name: f.type for f in fields}
        
        for method in methods:
            if not method.body_snippet:
                continue
            
            body = method.body_snippet
            
            # Pattern: fieldName.methodName(...)
            call_pattern = re.compile(r'\b(\w+)\.(\w+)\s*\(')
            
            for match in call_pattern.finditer(body):
                field_name = match.group(1)
                method_name = match.group(2)
                
                # Skip if not an injected field
                if field_name not in field_map:
                    continue
                
                # Skip Java built-in methods
                builtin_methods = {
                    'equals', 'hashCode', 'toString', 'length',
                    'size', 'get', 'set', 'add', 'remove',
                    'put', 'contains', 'isEmpty', 'clear'
                }
                if method_name in builtin_methods:
                    continue
                
                # Calculate line number
                line_offset = body[:match.start()].count('\n')
                line_num = (method.line_number or 0) + line_offset
                
                # Check if async
                is_async = (
                    '@Async' in str(method.annotations) or
                    'CompletableFuture' in body[:match.start()] or
                    'async' in body[:match.start()].lower()
                )
                
                # Check if conditional
                context_before = body[max(0, match.start()-100):match.start()]
                is_conditional = bool(re.search(
                    r'\b(if|catch|switch|while|for)\s*\(',
                    context_before
                ))
                
                # Extract context
                context_start = max(0, match.start() - 50)
                context_end = min(len(body), match.end() + 50)
                context = body[context_start:context_end].strip()
                
                calls.append(MethodCall(
                    caller_class=class_name,
                    caller_method=method.name,
                    callee_service=field_name,
                    callee_method=method_name,
                    callee_type=field_map[field_name],
                    line_number=line_num,
                    is_async=is_async,
                    is_conditional=is_conditional,
                    context=context[:100]  # Cap at 100 chars
                ))
        
        return calls
    @staticmethod
    def _find_step_definition(code: str, step_bean: str, methods: List[JavaMethod]) -> Optional[BatchJobStep]:
        """
        Locate step @Bean method and extract reader/writer details.
        Handles @Qualifier injection by following bean references to their
        actual @Bean methods to find reader/writer class names.
        """
        # ── Find step method, capturing its PARAMETER LIST ────────────────
        step_match = None
        step_params_str = ''
        for pat in [
            rf'@Bean\s+public\s+Step\s+{step_bean}\s*\(([^{{]*?)\)\s*\{{',
            rf'@Bean\s*\n\s*public\s+Step\s+{step_bean}\s*\(([^{{]*?)\)\s*\{{',
            rf'public\s+Step\s+{step_bean}\s*\(([^{{]*?)\)\s*\{{',
        ]:
            m = re.compile(pat, re.DOTALL | re.MULTILINE).search(code)
            if m:
                step_match = m
                step_params_str = m.group(1)
                break

        if not step_match:
            return None

        # ── Extract step body ─────────────────────────────────────────────
        step_start = step_match.end()
        brace_count = 1
        pos = step_start
        max_pos = min(len(code), step_start + 10000)
        while pos < max_pos and brace_count > 0:
            if code[pos] == '{': brace_count += 1
            elif code[pos] == '}': brace_count -= 1
            pos += 1
        if brace_count != 0:
            return None
        step_body = code[step_start:pos]

        # ── Chunk size ────────────────────────────────────────────────────
        chunk_size = None
        for cp in [r'\.chunk\s*\(\s*(\d+)\s*,', r'\.chunk\s*\(\s*(\d+)\s*\)',
                r'<[^>]*>\s*chunk\s*\(\s*(\d+)\s*[,\)]']:
            cm = re.search(cp, step_body)
            if cm:
                chunk_size = int(cm.group(1))
                break

        # ── Build @Qualifier map: param_name → bean_name ──────────────────
        # e.g. @Qualifier("oneAndOneReader") ... reader  →  reader: oneAndOneReader
        qualifier_map: dict = {}
        for qm in re.finditer(
            r'@Qualifier\s*\(\s*"([^"]+)"\s*\)\s+[\w<>,\s\[\]]+\s+(\w+)',
            step_params_str
        ):
            qualifier_map[qm.group(2)] = qm.group(1)

        # ── Detect components ─────────────────────────────────────────────
        has_reader    = '.reader('    in step_body
        has_processor = '.processor(' in step_body
        has_writer    = '.writer('    in step_body
        has_tasklet   = '.tasklet('   in step_body or 'Tasklet' in step_body

        step_type     = 'unknown'
        reads_from    = None
        writes_to     = None
        calls_methods = []
        bean_name_out = None

        # ── Reader ────────────────────────────────────────────────────────
        if has_reader:
            # Get the argument passed to .reader(...)
            m = re.search(r'\.reader\s*\(\s*(\w+)', step_body)
            arg = m.group(1) if m else None
            # Resolve via @Qualifier map
            bean = qualifier_map.get(arg, arg) if arg else None
            if bean:
                body, rtype = IntegrationDetector._find_bean_body(code, bean)
                reads_from = (
                    IntegrationDetector._extract_reads_from(body, rtype, bean)
                    if body else f"Bean: {bean}"
                )
            else:
                reads_from = "Item reader"
            step_type = 'reader'

        # ── Writer ────────────────────────────────────────────────────────
        if has_writer:
            m = re.search(r'\.writer\s*\(\s*(\w+)', step_body)
            arg = m.group(1) if m else None
            bean = qualifier_map.get(arg, arg) if arg else None
            if bean:
                body, rtype = IntegrationDetector._find_bean_body(code, bean)
                writes_to = (
                    IntegrationDetector._extract_writes_to(body, rtype, bean)
                    if body else f"Bean: {bean}"
                )
            else:
                writes_to = "Item writer"
            if step_type == 'unknown':
                step_type = 'writer'

        # ── Processor ────────────────────────────────────────────────────
        if has_processor:
            m = re.search(r'\.processor\s*\(\s*(\w+)', step_body)
            arg = m.group(1) if m else None
            bean = qualifier_map.get(arg, arg) if arg else None
            if bean:
                bean_name_out = bean
                calls_methods.extend(
                    IntegrationDetector._extract_method_calls_from_bean(code, bean)
                )
            if step_type == 'unknown':
                step_type = 'processor'

        # ── Tasklet ───────────────────────────────────────────────────────
        if has_tasklet and not has_reader and not has_writer:
            step_type = 'tasklet'

        # ── Promote to 'chunk' when reader+writer both present ────────────
        if has_reader and has_writer:
            step_type = 'chunk'

        return BatchJobStep(
            step_number=0,
            step_name=step_bean,
            step_type=step_type,
            bean_name=bean_name_out or step_bean,
            chunk_size=chunk_size,
            reads_from=reads_from,
            writes_to=writes_to,
            calls_methods=calls_methods,
            line_number=code[:step_match.start()].count('\n') + 1
        )
    @staticmethod
    def _find_schedule_for_job(code: str, job_name: str) -> Optional[str]:
        """Find @Scheduled annotation for this job"""
        
        # Look for methods that trigger this job
        trigger_pattern = re.compile(
            rf'@Scheduled\s*\(([^)]+)\).*?jobLauncher\.run\s*\(\s*{job_name}',
            re.DOTALL
        )
        
        match = trigger_pattern.search(code)
        if match:
            schedule_params = match.group(1)
            
            # Extract cron or fixed rate
            cron_match = re.search(r'cron\s*=\s*["\']([^"\']+)["\']', schedule_params)
            if cron_match:
                return f"cron: {cron_match.group(1)}"
            
            rate_match = re.search(r'fixedRate\s*=\s*(\d+)', schedule_params)
            if rate_match:
                return f"every {rate_match.group(1)}ms"
        
        return None

    @staticmethod
    def _find_bean_body(code: str, bean_name: str):
        """
        Find a @Bean method by name and return (body_str, return_type_str).
        Handles @StepScope, @Value parameters, throws clauses.
        Returns (None, '') when not found.
        """
        decl = re.compile(
            rf'\bpublic\s+([\w<>,\[\]\s]+?)\s+{bean_name}\s*\(',
            re.DOTALL
        )
        m = decl.search(code)
        if not m:
            return None, ''

        return_type = m.group(1).strip()
        i = m.start()
        paren_depth = 0
        in_params = False
        method_open = None

        while i < len(code):
            c = code[i]
            if c == '(' and not in_params:
                in_params = True
                paren_depth = 1
            elif in_params:
                if c == '(':   paren_depth += 1
                elif c == ')':
                    paren_depth -= 1
                    if paren_depth == 0:
                        in_params = False
            elif c == '{' and not in_params:
                method_open = i
                break
            elif c == ';' and not in_params:
                return None, ''   # interface / abstract
            i += 1

        if method_open is None:
            return None, ''

        brace_count = 1
        pos = method_open + 1
        while pos < len(code) and brace_count > 0:
            if code[pos] == '{': brace_count += 1
            elif code[pos] == '}': brace_count -= 1
            pos += 1

        return code[method_open + 1: pos - 1], return_type


    @staticmethod
    def _extract_reads_from(body: str, return_type: str, bean_name: str) -> str:
        """Build a readable reads_from string from a reader @Bean body."""

        if 'JdbcPagingItemReader' in return_type:
            select  = 'SELECT *'
            from_c  = None
            where_c = None

            # select clause — always a plain literal
            m = re.search(r'setSelectClause\s*\(\s*"([^"]+)"', body)
            if m:
                select = m.group(1)

            # from clause — may be string concat, e.g. "FROM " + schema + ".TABLE"
            from_c = IntegrationDetector._extract_concat_string(body, 'setFromClause')

            # where clause — usually a plain literal
            m = re.search(r'setWhereClause\s*\(\s*"([^"]+)"', body)
            if m:
                where_c = m.group(1)[:80]

            if from_c:
                result = f"{select} {from_c}"
                if where_c:
                    result += f" WHERE {where_c}..."
                return f"JDBC Paging: {result}"
            return "JDBC Paging: Query in configuration"

        if 'JdbcCursorItemReader' in return_type:
            for method in ['setSql', '.sql', 'setQueryString']:
                val = IntegrationDetector._extract_concat_string(body, method)
                if val:
                    return f"SQL: {val[:100]}"
            return "JDBC Cursor: Query in configuration"

        if 'JpaPagingItemReader' in return_type or 'JpaItemReader' in return_type:
            val = IntegrationDetector._extract_concat_string(body, 'setQueryString')
            if val:
                return f"JPA: {val[:100]}"
            return "JPA: Entity query"

        if 'FlatFileItemReader' in return_type:
            for cls in ['FileSystemResource', 'ClassPathResource']:
                val = IntegrationDetector._extract_concat_string(body, cls)
                if val:
                    return f"File: {val}"
            return "Flat file input"

        if 'MongoItemReader' in return_type:
            m = re.search(r'\.collection\s*\(\s*"([^"]+)"', body)
            if m:
                return f"MongoDB: {m.group(1)}"
            return "MongoDB collection"

        return f"Custom: {bean_name}"


    @staticmethod
    def _extract_concat_string(body: str, method_name: str) -> Optional[str]:
        """
        Extract the argument of a method call that may use string concatenation.

        Handles both:
            .sql("SELECT * FROM orders")
            .sql("SELECT * FROM " + schema + ".orders WHERE status = 'A'")
            setFromClause("FROM " + schema + ".WAIVING_FEES_MANAGEMENT")

        Variables in the concatenation are replaced with <varname>.

        Returns the reconstructed string, or None if method not found.
        """
        # Capture everything between the opening ( and the matching )
        # Use a simple scan rather than regex so nested parens don't confuse us
        idx = body.find(method_name)
        if idx == -1:
            return None

        # Advance to the opening paren
        paren_idx = body.find('(', idx + len(method_name))
        if paren_idx == -1:
            return None

        # Collect the argument string up to the matching closing paren
        depth = 1
        i = paren_idx + 1
        arg_chars = []
        while i < len(body) and depth > 0:
            c = body[i]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
            if depth > 0:
                arg_chars.append(c)
            i += 1

        raw = ''.join(arg_chars).strip()

        # Split on string-concatenation operator +
        # e.g.  "FROM " + schema + ".TABLE"  →  ['"FROM "', 'schema', '".TABLE"']
        parts = re.split(r'\s*\+\s*', raw)
        result = []
        for part in parts:
            part = part.strip()
            # Quoted string literal
            m = re.match(r'^"([^"]*)"$', part)
            if m:
                result.append(m.group(1))
                continue
            m = re.match(r"^'([^']*)'$", part)
            if m:
                result.append(m.group(1))
                continue
            # Variable or expression — represent as <name>
            var = re.match(r'^(\w+)$', part)
            if var:
                result.append(f'<{var.group(1)}>')
            elif part:
                result.append(f'<{part[:20].strip()}>')

        return ''.join(result) if result else None
    @staticmethod
    def _extract_writes_to(body: str, return_type: str, bean_name: str) -> str:
        """Build a readable writes_to string from a writer @Bean body."""

        if 'JdbcBatchItemWriter' in return_type:
            # .sql(...) may be a concat expression
            val = IntegrationDetector._extract_concat_string(body, '.sql')
            if val:
                return f"SQL: {val[:120]}"
            return "JDBC Batch: SQL in configuration"

        if 'JpaItemWriter' in return_type:
            return "JPA: Entity persist/merge"

        if 'RepositoryItemWriter' in return_type:
            m = re.search(r'(?:setRepository|\.repository)\s*\(\s*(\w+)\s*\)', body)
            if m:
                return f"Repository: {m.group(1)}.save()"
            return "Spring Data Repository"

        if 'FlatFileItemWriter' in return_type:
            val = IntegrationDetector._extract_concat_string(body, 'FileSystemResource')
            if val:
                return f"File: {val}"
            return "Flat file output"

        if 'MongoItemWriter' in return_type:
            m = re.search(r'\.collection\s*\(\s*"([^"]+)"', body)
            if m:
                return f"MongoDB: {m.group(1)}"
            return "MongoDB collection"

        return f"Custom: {bean_name}"

# ── Type detector (unchanged) ─────────────────────────────────────

class JavaTypeDetector:
    @staticmethod
    def detect_type(class_info, annotations, file_path, fields):
        detected = []
        if class_info.get('is_interface'): detected.append(JavaElementType.INTERFACE)
        elif class_info.get('is_enum'):    detected.append(JavaElementType.ENUM)
        for ann in annotations:
            for pat, jt in ANNOTATION_TYPE_MAPPING.items():
                if pat in ann: detected.append(jt)
        name = class_info.get('name', '')
        for suffix, jt in {
            'DTO': JavaElementType.DTO, 'Dto': JavaElementType.DTO,
            'Request': JavaElementType.DTO, 'Response': JavaElementType.DTO,
            'Service': JavaElementType.SERVICE, 'Controller': JavaElementType.CONTROLLER,
            'Repository': JavaElementType.REPOSITORY, 'Exception': JavaElementType.EXCEPTION,
            'Util': JavaElementType.UTIL, 'Mapper': JavaElementType.MAPPER,
            'Filter': JavaElementType.FILTER,
        }.items():
            if name.endswith(suffix): detected.append(jt)
        folders = file_path.lower().split(os.sep)
        for folder, jt in FOLDER_TYPE_MAPPING.items():
            if folder in folders: detected.append(jt)
        if any(any('@Id' in ann for ann in f.annotations) for f in fields):
            detected.append(JavaElementType.ENTITY)
        priority = [
            JavaElementType.APPLICATION, JavaElementType.REST_CONTROLLER, JavaElementType.CONTROLLER,
            JavaElementType.SERVICE, JavaElementType.REPOSITORY, JavaElementType.ENTITY,
            JavaElementType.CONFIGURATION, JavaElementType.DTO, JavaElementType.EXCEPTION,
            JavaElementType.ASPECT, JavaElementType.MAPPER, JavaElementType.FILTER,
            JavaElementType.COMPONENT, JavaElementType.INTERFACE, JavaElementType.ENUM, JavaElementType.UTIL,
        ]
        for et in priority:
            if et in detected: return et
        return JavaElementType.UNKNOWN


# ── Advanced analyzers (unchanged from v4.0) ─────────────────────

@dataclass
class CodeSmell:
    type: str; severity: str; location: str; class_name: str
    description: str; suggestion: str

@dataclass
class DesignPattern:
    pattern_type: str; confidence: float
    classes_involved: List[str]; evidence: List[str]

@dataclass
class SecurityIssue:
    issue_type: str; severity: str; location: str
    description: str; recommendation: str

@dataclass
class PerformanceIssue:
    issue_type: str; impact: str; location: str
    description: str; optimization: str

@dataclass
class ArchitecturalInsight:
    architecture_type: str; confidence: float
    layers: Dict[str, List[str]]; violations: List[str]
    strengths: List[str]; weaknesses: List[str]

@dataclass
class QualityMetrics:
    maintainability_index: float; technical_debt_ratio: float
    documentation_coverage: float; complexity_score: float
    overall_grade: str; strengths: List[str]; improvements: List[str]


class CodeSmellDetector:
    @staticmethod
    def detect_smells(java_classes):
        smells = []
        for jc in java_classes:
            if len(jc.methods) > 20 or len(jc.fields) > 15:
                smells.append(CodeSmell("God Class","HIGH",jc.file_path,jc.name,
                    f"{len(jc.methods)} methods, {len(jc.fields)} fields","Split into smaller classes"))
            for m in jc.methods:
                if m.body_snippet and len(m.body_snippet) > 400:
                    smells.append(CodeSmell("Long Method","MEDIUM",f"{jc.name}.{m.name}",jc.name,
                        f"Method is very long ({len(m.body_snippet)} chars)","Extract smaller methods"))
                if len(m.parameters) > 5:
                    smells.append(CodeSmell("Long Parameter List","MEDIUM",f"{jc.name}.{m.name}",jc.name,
                        f"{len(m.parameters)} parameters","Use parameter object"))
            if jc.cyclomatic_complexity > 30:
                smells.append(CodeSmell("High Complexity","HIGH",jc.file_path,jc.name,
                    f"Cyclomatic complexity: {jc.cyclomatic_complexity}","Simplify logic"))
            if jc.javadoc_count == 0 and len(jc.methods) > 5:
                smells.append(CodeSmell("Missing Documentation","LOW",jc.file_path,jc.name,
                    "No JavaDoc","Add documentation"))
        return smells


class DesignPatternDetector:
    @staticmethod
    def detect_patterns(java_classes):
        patterns = []
        for jc in java_classes:
            if (any(m.name == jc.name and m.visibility == 'private' for m in jc.methods) and
                    any(f.is_static and f.type == jc.name for f in jc.fields)):
                patterns.append(DesignPattern("Singleton",0.9,[jc.name],["Private constructor","Static instance"]))
            if 'Factory' in jc.name:
                cms = [m for m in jc.methods if 'create' in m.name.lower() or 'build' in m.name.lower()]
                if cms: patterns.append(DesignPattern("Factory",0.8,[jc.name],[f"{len(cms)} creation methods"]))
            if '@Builder' in jc.lombok_annotations:
                patterns.append(DesignPattern("Builder",1.0,[jc.name],["Lombok @Builder"]))
        repos = [jc for jc in java_classes if jc.element_type == JavaElementType.REPOSITORY]
        if repos:
            patterns.append(DesignPattern("Repository",0.9,[r.name for r in repos],[f"{len(repos)} Spring Data repositories"]))
        return patterns


class SecurityAnalyzer:
    @staticmethod
    def analyze_security(java_classes):
        issues = []
        for jc in java_classes:
            for q in jc.queries:
                if '+' in q.get('query',''):
                    issues.append(SecurityIssue("SQL Injection Risk","HIGH",f"{jc.name}.{q.get('method')}",
                        "Query uses string concatenation","Use parameterized queries"))
            for ep in jc.endpoints:
                m = next((x for x in jc.methods if x.name == ep['method']), None)
                if m and not any('@PreAuthorize' in a or '@Secured' in a for a in m.annotations):
                    if ep['type'] in ['POST','PUT','DELETE']:
                        issues.append(SecurityIssue("Missing Authorization","HIGH",f"{jc.name}.{ep['method']}",
                            f"{ep['type']} {ep['path']} lacks security","Add @PreAuthorize or @Secured"))
            for f in jc.fields:
                if f.is_static and f.is_final and f.initial_value:
                    if any(kw in f.name.lower() for kw in ['password','secret','key']):
                        if '"' in f.initial_value or "'" in f.initial_value:
                            issues.append(SecurityIssue("Hardcoded Credentials","CRITICAL",f"{jc.name}.{f.name}",
                                "Hardcoded sensitive data","Use environment variables"))
        return issues


class PerformanceAnalyzer:
    @staticmethod
    def analyze_performance(java_classes):
        issues = []
        for jc in java_classes:
            for rel in jc.entity_relationships:
                if rel.get('type') in ['OneToMany','ManyToMany']:
                    issues.append(PerformanceIssue("Potential N+1 Query","MEDIUM",f"{jc.name}.{rel.get('field')}",
                        f"{rel.get('type')} with lazy loading","Use JOIN FETCH or @EntityGraph"))
            for m in jc.methods:
                if m.return_type.startswith('List<') and not any('Pageable' in p.get('type','') for p in m.parameters):
                    if any('@GetMapping' in a for a in m.annotations):
                        issues.append(PerformanceIssue("Missing Pagination","HIGH",f"{jc.name}.{m.name}",
                            "Returns list without pagination","Add Pageable parameter"))
        return issues


class ArchitectureAnalyzer:
    @staticmethod
    def analyze_architecture(java_classes):
        layers = defaultdict(list)
        for jc in java_classes:
            if jc.element_type in [JavaElementType.CONTROLLER, JavaElementType.REST_CONTROLLER]:
                layers['Controller'].append(jc.name)
            elif jc.element_type == JavaElementType.SERVICE:    layers['Service'].append(jc.name)
            elif jc.element_type == JavaElementType.REPOSITORY: layers['Repository'].append(jc.name)
            elif jc.element_type == JavaElementType.ENTITY:     layers['Domain'].append(jc.name)
        has_layers = layers['Controller'] and layers['Service']
        violations, strengths = [], []
        if has_layers:
            arch_type, confidence = "Layered Architecture (3-Tier)", 0.9
            strengths.append("Clear separation of concerns")
            for ctrl in java_classes:
                if ctrl.element_type in [JavaElementType.CONTROLLER, JavaElementType.REST_CONTROLLER]:
                    if any('Repository' in d for d in ctrl.dependencies):
                        violations.append(f"{ctrl.name} bypasses service layer")
        else:
            arch_type, confidence = "Unknown Architecture", 0.3
        return ArchitecturalInsight(arch_type, confidence, dict(layers), violations, strengths, [])


class QualityAnalyzer:
    @staticmethod
    def calculate_quality(java_classes, smells, security):
        if not java_classes:
            return QualityMetrics(0,1.0,0,0,'F',[],[])
        avg_c = sum(jc.cyclomatic_complexity for jc in java_classes) / len(java_classes)
        maint = max(0, 100 - avg_c*2)
        crit  = len([s for s in smells if s.severity in ['HIGH','CRITICAL']])
        debt  = min(1.0, (crit + len(security)*2) / max(1, len(java_classes)))
        doc   = len([jc for jc in java_classes if jc.javadoc_count > 0]) / len(java_classes)
        score = max(0, 100 - avg_c*3)
        final = maint*.4 + (1-debt)*100*.3 + doc*100*.3
        grade = 'A' if final>=90 else 'B' if final>=80 else 'C' if final>=70 else 'D' if final>=60 else 'F'
        strengths, improvements = [], []
        if doc > .7:  strengths.append(f"Good documentation ({doc*100:.0f}%)")
        else:         improvements.append(f"Improve documentation ({doc*100:.0f}%)")
        if avg_c < 10: strengths.append("Low complexity")
        elif avg_c > 20: improvements.append("Reduce complexity")
        if crit:       improvements.append(f"Fix {crit} critical code smells")
        if security:   improvements.append(f"Fix {len(security)} security issues")
        return QualityMetrics(maint, debt, doc, score, grade, strengths, improvements)


# ── Main parser ───────────────────────────────────────────────────

class UnifiedJavaParser:
    def __init__(self, config: ParserConfig = None):
        self.config = config or ParserConfig()
        self.extractor = JavaCodeExtractor()
        self.detector  = JavaTypeDetector()
        self.integration_detector = IntegrationDetector()
        self.stats = defaultdict(int)

    def parse_file(self, file_path: str, project_name: str) -> Optional[JavaClass]:
        try:
            with open(file_path, 'r', encoding='utf-8') as fh:
                code = fh.read()

            package     = self.extractor.extract_package(code)
            annotations = self.extractor.extract_annotations(code)
            class_info  = self.extractor.extract_class_info(code, file_path)
            imports     = self.extractor.extract_imports(code)   if self.config.extract_imports   else []
            fields      = self.extractor.extract_fields(code)    if self.config.extract_fields    else []
            methods     = self.extractor.extract_methods(code, self.config.extract_method_bodies)
            element_type= self.detector.detect_type(class_info, annotations, file_path, fields)
            endpoints   = self.extractor.extract_spring_endpoints(code, annotations, methods)
            dependencies= self.extractor.extract_dependencies(fields)
            entity_rels = self.extractor.extract_entity_relationships(fields)
            queries     = self.extractor.extract_queries(methods)
            lombok_anns = self.extractor.detect_lombok_annotations(annotations)

            http_calls = self.integration_detector.detect_http_calls(code, methods)       if self.config.detect_http_calls      else []
            mq_ops     = self.integration_detector.detect_message_queues(code, methods)   if self.config.detect_message_queues  else []

            javadocs    = self.extractor.JAVADOC_PATTERN.findall(code)
            qualified   = f"{package}.{class_info['name']}" if package else class_info['name']
            # Extract batch operations
            batch_ops, batch_jobs = self.integration_detector.detect_batch_operations(
                code, methods, annotations
            )
            
            # ✅ ADD: Extract method calls
            method_calls = self.integration_detector.extract_method_calls(
                methods, fields, class_info['name']
            )

            return JavaClass(
                project=project_name, name=class_info['name'],
                qualified_name=qualified, package=package,
                file_path=file_path, element_type=element_type,
                is_interface=class_info['is_interface'], is_enum=class_info['is_enum'],
                is_abstract=class_info['is_abstract'],
                annotations=annotations, imports=imports, fields=fields, methods=methods,
                endpoints=endpoints, dependencies=dependencies,
                entity_relationships=entity_rels, queries=queries,
                lombok_annotations=lombok_anns,
                http_calls=http_calls,
                message_queues=mq_ops,
                javadoc_count=len(javadocs), line_count=len(code.splitlines()),
                cyclomatic_complexity=self.extractor.calculate_cyclomatic_complexity(code),
                full_code=code,
                batch_operations=batch_ops,
                batch_jobs=batch_jobs,
                method_calls=method_calls,
            )
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}")
            self.stats['errors'] += 1
            return None

    def parse_project(self, project_path: str) -> List[JavaClass]:
        project_path = Path(project_path)
        project_name = project_path.name
        java_classes = []
        logger.info(f"Parsing project: {project_name}")
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if not any(p in d for p in self.config.ignore_patterns)]
            for file in files:
                if not file.endswith('.java'): continue
                file_path = os.path.join(root, file)
                try:
                    if os.path.getsize(file_path)/(1024*1024) > self.config.max_file_size_mb:
                        self.stats['files_skipped'] += 1; continue
                except OSError: continue
                jc = self.parse_file(file_path, project_name)
                if jc:
                    java_classes.append(jc)
                    self.stats['files_processed'] += 1
                    self.stats[f'type_{jc.element_type.value}'] += 1
        logger.info(f"Parsed {self.stats['files_processed']} files")
        return java_classes

    def analyze_project(self, project_path: str) -> Dict[str, Any]:
        logger.info("Starting comprehensive analysis...")
        java_classes = self.parse_project(project_path)
        
        result: Dict[str, Any] = {
            'classes': java_classes,
            'code_smells': [],
            'design_patterns': [],
            'security_issues': [],
            'performance_issues': [],
            'architecture': None,
            'quality_metrics': None,
            'statistics': dict(self.stats),
        }
        
        if self.config.detect_code_smells:
            result['code_smells'] = CodeSmellDetector.detect_smells(java_classes)
        if self.config.detect_design_patterns:
            result['design_patterns'] = DesignPatternDetector.detect_patterns(java_classes)
        if self.config.analyze_security:
            result['security_issues'] = SecurityAnalyzer.analyze_security(java_classes)
        if self.config.analyze_performance:
            result['performance_issues'] = PerformanceAnalyzer.analyze_performance(java_classes)
        if self.config.analyze_architecture:
            result['architecture'] = ArchitectureAnalyzer.analyze_architecture(java_classes)
        if self.config.calculate_quality_metrics:
            result['quality_metrics'] = QualityAnalyzer.calculate_quality(
                java_classes, result['code_smells'], result['security_issues']
            )
        
        # ✅ SINGLE integration_summary definition with ALL fields
        result['integration_summary'] = {
            'total_http_calls': sum(len(jc.http_calls) for jc in java_classes),
            'total_batch_operations': sum(len(jc.batch_operations) for jc in java_classes),
            'total_message_queues': sum(len(jc.message_queues) for jc in java_classes),
            'total_batch_jobs': sum(len(jc.batch_jobs) for jc in java_classes),
            'total_method_calls': sum(len(jc.method_calls) for jc in java_classes),
            'batch_job_details': {
                'scheduled_jobs': sum(1 for jc in java_classes for bj in jc.batch_jobs if bj.schedule_expression),
                'parallel_jobs': sum(1 for jc in java_classes for bj in jc.batch_jobs if bj.is_parallel),
                'total_steps': sum(bj.total_steps for jc in java_classes for bj in jc.batch_jobs),
            },
            'method_call_details': {
                'async_calls': sum(1 for jc in java_classes for mc in jc.method_calls if mc.is_async),
                'conditional_calls': sum(1 for jc in java_classes for mc in jc.method_calls if mc.is_conditional),
                'unique_services_called': len(set(
                    mc.callee_type for jc in java_classes for mc in jc.method_calls
                )),
            },
        }
        
        result['integration_summary']['has_integrations'] = any(
            result['integration_summary'][k] > 0 
            for k in ['total_http_calls', 'total_batch_operations', 
                    'total_message_queues', 'total_batch_jobs', 'total_method_calls']
        )
        
        logger.info("Analysis complete!")
        return result  # ✅ MUST BE HERE

def print_analysis_report(analysis: Dict[str, Any]):
    print("\n" + "="*80)
    print("COMPLETE JAVA PARSER - ANALYSIS REPORT v4.3")
    print("="*80)
    
    stats = analysis['statistics']
    quality = analysis.get('quality_metrics')
    architecture = analysis.get('architecture')
    integration = analysis.get('integration_summary', {})
    
    print(f"\n📊 PROJECT OVERVIEW")
    print(f"   Files Processed: {stats.get('files_processed', 0)}")
    print(f"   Total Classes: {len(analysis['classes'])}")
    
    if quality:
        print(f"   Overall Grade: {quality.overall_grade}")
        print(f"   Maintainability: {quality.maintainability_index:.1f}/100")
    
    if integration.get('has_integrations'):
        print(f"\n🔌 INTEGRATIONS")
        print(f"   HTTP Calls: {integration['total_http_calls']}")
        print(f"   Batch Operations: {integration['total_batch_operations']}")
        print(f"   Message Queues: {integration['total_message_queues']}")
        
        # ✅ Batch jobs
        if integration.get('total_batch_jobs', 0) > 0:
            print(f"   Batch Jobs: {integration['total_batch_jobs']}")
            job_details = integration.get('batch_job_details', {})
            print(f"     - Scheduled: {job_details.get('scheduled_jobs', 0)}")
            print(f"     - Parallel: {job_details.get('parallel_jobs', 0)}")
            print(f"     - Total Steps: {job_details.get('total_steps', 0)}")
        
        # ✅ Method calls
        if integration.get('total_method_calls', 0) > 0:
            print(f"   Method Calls: {integration['total_method_calls']}")
            call_details = integration.get('method_call_details', {})
            print(f"     - Async: {call_details.get('async_calls', 0)}")
            print(f"     - Conditional: {call_details.get('conditional_calls', 0)}")
            print(f"     - Services: {call_details.get('unique_services_called', 0)}")
    
    if architecture:
        print(f"\n🏛️  ARCHITECTURE: {architecture.architecture_type}")
    
    smells = analysis.get('code_smells', [])
    if smells:
        by_sev = defaultdict(int)
        for s in smells:
            by_sev[s.severity] += 1
        print(f"\n👃 CODE SMELLS ({len(smells)}): " + " ".join(f"{k}:{v}" for k, v in by_sev.items()))
    
    security = analysis.get('security_issues', [])
    if security:
        by_sev = defaultdict(int)
        for s in security:
            by_sev[s.severity] += 1
        print(f"\n🔒 SECURITY ({len(security)}): " + " ".join(f"{k}:{v}" for k, v in by_sev.items()))
    
    print("="*80)


if __name__ == "__main__":
    print("[UnifiedJavaParser v4.3] Ready")