"""
Configuration and Data Files Parser

Comprehensive parser for configuration files including:
- YAML (.yml, .yaml)
- JSON (.json)
- XML (.xml)
- Properties (.properties)
- Environment files (.env)
- TOML (.toml)
- INI (.ini, .cfg)
- Application configurations
- Build configurations (Maven, Gradle)
"""

import os
import re
import json
import logging
from typing import List, Dict, Any, Optional, Set, Tuple, Union
from pathlib import Path
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict
from datetime import datetime
import xml.etree.ElementTree as ET

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# -----------------------------
# Configuration
# -----------------------------
@dataclass
class ConfigParserConfig:
    """Configuration for config file parser"""
    include_full_content: bool = False
    max_file_size_mb: float = 10.0
    ignore_patterns: List[str] = field(default_factory=lambda: [
        "node_modules", ".git", "target", "build"
    ])
    parse_nested_structures: bool = True
    extract_secrets_info: bool = True
    verbose: bool = False


# -----------------------------
# Enums
# -----------------------------
class ConfigType(Enum):
    """Configuration file types"""
    YAML = "yaml"
    JSON = "json"
    XML = "xml"
    PROPERTIES = "properties"
    ENV = "environment"
    TOML = "toml"
    INI = "ini"
    MAVEN_POM = "maven_pom"
    GRADLE = "gradle"
    PACKAGE_JSON = "package_json"
    APPLICATION_CONFIG = "application_config"
    DOCKER_COMPOSE = "docker_compose"
    KUBERNETES = "kubernetes"
    TERRAFORM = "terraform"
    UNKNOWN = "unknown"


class SecretType(Enum):
    """Types of secrets or sensitive data"""
    PASSWORD = "password"
    API_KEY = "api_key"
    TOKEN = "token"
    SECRET = "secret"
    PRIVATE_KEY = "private_key"
    CONNECTION_STRING = "connection_string"
    CREDENTIAL = "credential"


# -----------------------------
# Data Classes
# -----------------------------
@dataclass
class ConfigProperty:
    """Represents a configuration property"""
    key: str
    value: Any
    value_type: str
    line_number: Optional[int] = None
    is_secret: bool = False
    secret_type: Optional[SecretType] = None
    is_reference: bool = False  # e.g., ${VAR_NAME}
    reference_value: Optional[str] = None
    comment: Optional[str] = None


@dataclass
class SecretReference:
    """Represents a potential secret or sensitive value"""
    key: str
    secret_type: SecretType
    line_number: int
    is_hardcoded: bool = False
    is_externalized: bool = False  # via env var or reference


@dataclass
class Dependency:
    """Represents a dependency in build configs"""
    group_id: Optional[str] = None
    artifact_id: Optional[str] = None
    version: Optional[str] = None
    scope: Optional[str] = None
    name: Optional[str] = None  # For npm/yarn
    version_range: Optional[str] = None


@dataclass
class ConfigurationFile:
    """Represents a parsed configuration file"""
    project: str
    file_name: str
    file_path: str
    config_type: ConfigType
    
    # Content structure
    properties: List[ConfigProperty] = field(default_factory=list)
    nested_structure: Dict[str, Any] = field(default_factory=dict)
    
    # Security analysis
    secrets: List[SecretReference] = field(default_factory=list)
    environment_variables: Set[str] = field(default_factory=set)
    external_references: Set[str] = field(default_factory=set)
    
    # Dependencies (for build files)
    dependencies: List[Dependency] = field(default_factory=list)
    
    # Metadata
    line_count: int = 0
    property_count: int = 0
    
    # Specific config info
    profiles: List[str] = field(default_factory=list)  # Spring profiles, etc.
    ports: List[int] = field(default_factory=list)
    hosts: List[str] = field(default_factory=list)
    databases: List[str] = field(default_factory=list)
    
    # Raw content (optional)
    content: Optional[str] = None
    content_preview: str = ""
    
    # Validation
    is_valid: bool = True
    validation_errors: List[str] = field(default_factory=list)
    
    # Timestamps
    created_at: Optional[datetime] = None
    modified_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        result['config_type'] = self.config_type.value
        result['environment_variables'] = list(self.environment_variables)
        result['external_references'] = list(self.external_references)
        return result


# -----------------------------
# Extraction Functions
# -----------------------------
class ConfigExtractor:
    """Handles extraction of configuration elements"""
    SAFE_VALUE_PATTERNS = [
        r'^jdbc:',                    # JDBC connection URLs
        r'^\$\{[^}]+\}$',            # Spring placeholders: ${DB_PASSWORD}
        r'^localhost$',               # Localhost
        r'^127\.0\.0\.1$',           # Loopback IP
        r'^0\.0\.0\.0$',             # All interfaces
        r'^::\d+$',                  # IPv6 localhost with port
        r'^classpath:',              # Classpath resources
        r'^file:',                   # File paths
        r'^http://localhost',        # Local HTTP
        r'^https://localhost',       # Local HTTPS
        r'^.*\.local$',              # .local domains
        r'^(true|false)$',           # Boolean values
        r'^\d+$',                    # Pure numbers
        r'^[a-zA-Z0-9_-]{1,20}$',   # Short identifiers (likely not secrets)
    ]
    
    # Patterns for keys that should NEVER be flagged (even if value looks suspicious)
    SAFE_KEY_PATTERNS = [
        r'\.url$',                   # URLs (spring.datasource.url)
        r'\.uri$',                   # URIs
        r'\.host$',                  # Hostnames
        r'\.port$',                  # Port numbers
        r'\.name$',                  # Names
        r'\.driver',                 # Driver class names
        r'\.dialect$',               # Database dialects
        r'username$',                # Usernames alone are not secrets
    ]
    
    # NOW the secret patterns (existing code)
    SECRET_PATTERNS = {
        SecretType.PASSWORD: r'password|passwd|pwd',
        SecretType.API_KEY: r'api[_-]?key|apikey',
        SecretType.TOKEN: r'token|auth',
        SecretType.SECRET: r'secret|private',
        SecretType.PRIVATE_KEY: r'private[_-]?key|privatekey',
        SecretType.CONNECTION_STRING: r'connection[_-]?string',
        SecretType.CREDENTIAL: r'credential|creds',
    }
    
    # Environment variable pattern
    ENV_VAR_PATTERN = re.compile(r'\$\{([^}]+)\}|\$([A-Z_][A-Z0-9_]*)')
    
    # Property patterns
    PROPERTIES_LINE_PATTERN = re.compile(r'^([^#!][^=:]+)[=:](.*)$')
    @staticmethod
    def is_safe_value(value: Any) -> bool:
        """Check if a value is safe/non-sensitive"""
        if value is None:
            return True
        
        value_str = str(value).strip()
        
        # Empty or placeholder values are safe
        if not value_str or value_str in ['null', 'none', 'undefined', '']:
            return True
        
        # Check against safe patterns
        for pattern in ConfigExtractor.SAFE_VALUE_PATTERNS:
            if re.match(pattern, value_str, re.IGNORECASE):
                return True
        
        return False
    
    @staticmethod
    def is_safe_key(key: str) -> bool:
        """Check if a key should never be flagged as secret"""
        key_lower = key.lower()
        
        for pattern in ConfigExtractor.SAFE_KEY_PATTERNS:
            if re.search(pattern, key_lower):
                return True
        
        return False
    
    @staticmethod
    def parse_yaml(content: str) -> Dict[str, Any]:
        """Parse YAML content (simple implementation)"""
        result = {}
        lines = content.splitlines()
        
        current_indent = 0
        stack = [result]
        key_stack = []
        
        for line in lines:
            stripped = line.lstrip()
            if not stripped or stripped.startswith('#'):
                continue
            
            indent = len(line) - len(stripped)
            
            # Handle key-value pairs
            if ':' in stripped:
                parts = stripped.split(':', 1)
                key = parts[0].strip()
                value = parts[1].strip() if len(parts) > 1 else None
                
                # Adjust stack based on indentation
                while len(key_stack) > 0 and indent <= key_stack[-1][1]:
                    key_stack.pop()
                    stack.pop()
                
                if value:
                    # Simple value
                    if value.startswith('{') or value.startswith('['):
                        # Inline JSON-like structure
                        try:
                            parsed_value = json.loads(value)
                            stack[-1][key] = parsed_value
                        except:
                            stack[-1][key] = value
                    else:
                        # Convert types
                        if value.lower() == 'true':
                            stack[-1][key] = True
                        elif value.lower() == 'false':
                            stack[-1][key] = False
                        elif value.isdigit():
                            stack[-1][key] = int(value)
                        else:
                            stack[-1][key] = value
                else:
                    # Nested object
                    stack[-1][key] = {}
                    stack.append(stack[-1][key])
                    key_stack.append((key, indent))
            
            # Handle list items
            elif stripped.startswith('- '):
                item = stripped[2:].strip()
                if not isinstance(stack[-1], list):
                    # Convert current dict value to list
                    if key_stack:
                        parent_key = key_stack[-1][0]
                        stack[-2][parent_key] = []
                        stack[-1] = stack[-2][parent_key]
                
                if isinstance(stack[-1], list):
                    stack[-1].append(item)
        
        return result
    
    @staticmethod
    def parse_json(content: str) -> Dict[str, Any]:
        """Parse JSON content"""
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}")
            return {}
    
    @staticmethod
    def parse_xml(content: str) -> Dict[str, Any]:
        """Parse XML content"""
        try:
            root = ET.fromstring(content)
            return ConfigExtractor._xml_to_dict(root)
        except ET.ParseError as e:
            logger.error(f"XML parsing error: {e}")
            return {}
    
    @staticmethod
    def _xml_to_dict(element: ET.Element) -> Dict[str, Any]:
        """Convert XML element to dictionary"""
        result = {}
        
        # Add attributes
        if element.attrib:
            result['@attributes'] = element.attrib
        
        # Add text content
        if element.text and element.text.strip():
            result['@text'] = element.text.strip()
        
        # Add children
        for child in element:
            child_data = ConfigExtractor._xml_to_dict(child)
            
            if child.tag in result:
                # Multiple children with same tag - make it a list
                if not isinstance(result[child.tag], list):
                    result[child.tag] = [result[child.tag]]
                result[child.tag].append(child_data)
            else:
                result[child.tag] = child_data
        
        return {element.tag: result} if result else {element.tag: element.text}
    
    @staticmethod
    def parse_properties(content: str) -> Dict[str, str]:
        """Parse .properties file"""
        result = {}
        lines = content.splitlines()
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#') or line.startswith('!'):
                continue
            
            match = ConfigExtractor.PROPERTIES_LINE_PATTERN.match(line)
            if match:
                key = match.group(1).strip()
                value = match.group(2).strip()
                result[key] = value
        
        return result
    
    @staticmethod
    def parse_env(content: str) -> Dict[str, str]:
        """Parse .env file"""
        result = {}
        lines = content.splitlines()
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            if '=' in line:
                key, value = line.split('=', 1)
                result[key.strip()] = value.strip().strip('"\'')
        
        return result
    
    @staticmethod
    def parse_toml(content: str) -> Dict[str, Any]:
        """Parse TOML content (simplified)"""
        result = {}
        current_section = result
        lines = content.splitlines()
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # Section headers
            if line.startswith('[') and line.endswith(']'):
                section_name = line[1:-1].strip()
                current_section = {}
                result[section_name] = current_section
            elif '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip().strip('"\'')
                
                # Type conversion
                if value.lower() == 'true':
                    value = True
                elif value.lower() == 'false':
                    value = False
                elif value.isdigit():
                    value = int(value)
                
                current_section[key] = value
        
        return result
    
    @staticmethod
    def parse_ini(content: str) -> Dict[str, Any]:
        """Parse INI/CFG file"""
        # Similar to TOML for our purposes
        return ConfigExtractor.parse_toml(content)
    
    @staticmethod
    def flatten_dict(d: Dict[str, Any], parent_key: str = '', sep: str = '.') -> List[ConfigProperty]:
        """Flatten nested dictionary to list of properties"""
        properties = []
        
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            
            if isinstance(v, dict):
                properties.extend(ConfigExtractor.flatten_dict(v, new_key, sep))
            elif isinstance(v, list):
                # Handle lists
                for i, item in enumerate(v):
                    if isinstance(item, dict):
                        properties.extend(ConfigExtractor.flatten_dict(item, f"{new_key}[{i}]", sep))
                    else:
                        properties.append(ConfigProperty(
                            key=f"{new_key}[{i}]",
                            value=item,
                            value_type=type(item).__name__
                        ))
            else:
                properties.append(ConfigProperty(
                    key=new_key,
                    value=v,
                    value_type=type(v).__name__
                ))
        
        return properties
    
    @staticmethod
    def detect_secrets(properties: List[ConfigProperty]) -> List[SecretReference]:
        """Detect potential secrets in configuration"""
        secrets = []
        
        for prop in properties:
            key_lower = prop.key.lower()
            
            # ✅ SKIP if key is known to be safe
            if ConfigExtractor.is_safe_key(prop.key):
                continue
            
            # Check against secret patterns
            for secret_type, pattern in ConfigExtractor.SECRET_PATTERNS.items():
                if re.search(pattern, key_lower, re.IGNORECASE):
                    # Check if value is hardcoded or externalized
                    value_str = str(prop.value)
                    is_externalized = bool(ConfigExtractor.ENV_VAR_PATTERN.search(value_str))
                    
                    # ✅ SKIP if value is safe (JDBC URLs, localhost, placeholders, etc.)
                    if ConfigExtractor.is_safe_value(prop.value):
                        continue
                    
                    is_hardcoded = not is_externalized and value_str and value_str != 'null'
                    
                    # ✅ Only add if actually looks like a secret
                    if is_hardcoded or is_externalized:
                        secrets.append(SecretReference(
                            key=prop.key,
                            secret_type=secret_type,
                            line_number=prop.line_number or 0,
                            is_hardcoded=is_hardcoded,
                            is_externalized=is_externalized
                        ))
                        
                        # Mark property as secret
                        prop.is_secret = True
                        prop.secret_type = secret_type
                    
                    break  # Only match first pattern
        
        return secrets
    
    @staticmethod
    def extract_environment_variables(content: str) -> Set[str]:
        """Extract environment variable references"""
        env_vars = set()
        
        for match in ConfigExtractor.ENV_VAR_PATTERN.finditer(content):
            var_name = match.group(1) or match.group(2)
            if var_name:
                env_vars.add(var_name)
        
        return env_vars
    
    @staticmethod
    def extract_maven_dependencies(xml_dict: Dict[str, Any]) -> List[Dependency]:
        """Extract dependencies from Maven POM"""
        dependencies = []
        
        try:
            project = xml_dict.get('project', {})
            deps_section = project.get('dependencies', {})
            dep_list = deps_section.get('dependency', [])
            
            if not isinstance(dep_list, list):
                dep_list = [dep_list]
            
            for dep in dep_list:
                if isinstance(dep, dict):
                    dependencies.append(Dependency(
                        group_id=dep.get('groupId', {}).get('@text'),
                        artifact_id=dep.get('artifactId', {}).get('@text'),
                        version=dep.get('version', {}).get('@text'),
                        scope=dep.get('scope', {}).get('@text')
                    ))
        except Exception as e:
            logger.warning(f"Error extracting Maven dependencies: {e}")
        
        return dependencies
    
    @staticmethod
    def extract_npm_dependencies(json_dict: Dict[str, Any]) -> List[Dependency]:
        """Extract dependencies from package.json"""
        dependencies = []
        
        for dep_type in ['dependencies', 'devDependencies', 'peerDependencies']:
            deps = json_dict.get(dep_type, {})
            for name, version in deps.items():
                dependencies.append(Dependency(
                    name=name,
                    version_range=version,
                    scope=dep_type
                ))
        
        return dependencies
    
    @staticmethod
    def extract_ports(content: str) -> List[int]:
        """Extract port numbers from configuration"""
        port_pattern = r'port["\s:=]+(\d{2,5})'
        matches = re.findall(port_pattern, content, re.IGNORECASE)
        return [int(port) for port in matches if 0 <= int(port) <= 65535]
    
    @staticmethod
    def extract_hosts(content: str) -> List[str]:
        """Extract host/server references"""
        host_pattern = r'(?:host|server|url)["\s:=]+([a-zA-Z0-9.-]+(?:\.[a-zA-Z]{2,})?)'
        matches = re.findall(host_pattern, content, re.IGNORECASE)
        return list(set(matches))
    
    @staticmethod
    def extract_databases(content: str) -> List[str]:
        """Extract database references"""
        db_pattern = r'(?:database|db-name|schema)["\s:=]+([a-zA-Z0-9_-]+)'
        matches = re.findall(db_pattern, content, re.IGNORECASE)
        return list(set(matches))


# -----------------------------
# Type Detection
# -----------------------------
class ConfigTypeDetector:
    """Determines the type of configuration file"""
    
    EXTENSION_MAPPING = {
        '.yml': ConfigType.YAML,
        '.yaml': ConfigType.YAML,
        '.json': ConfigType.JSON,
        '.xml': ConfigType.XML,
        '.properties': ConfigType.PROPERTIES,
        '.env': ConfigType.ENV,
        '.toml': ConfigType.TOML,
        '.ini': ConfigType.INI,
        '.cfg': ConfigType.INI,
        '.gradle': ConfigType.GRADLE,
    }
    
    FILE_NAME_MAPPING = {
        'pom.xml': ConfigType.MAVEN_POM,
        'package.json': ConfigType.PACKAGE_JSON,
        'docker-compose': ConfigType.DOCKER_COMPOSE,
        'application': ConfigType.APPLICATION_CONFIG,
    }
    
    @staticmethod
    def detect_type(file_path: str) -> ConfigType:
        """Detect configuration file type"""
        path = Path(file_path)
        file_name = path.name.lower()
        extension = path.suffix.lower()
        
        # Check file name patterns
        for pattern, config_type in ConfigTypeDetector.FILE_NAME_MAPPING.items():
            if pattern in file_name:
                return config_type
        
        # Check extension
        return ConfigTypeDetector.EXTENSION_MAPPING.get(extension, ConfigType.UNKNOWN)


# -----------------------------
# Main Parser
# -----------------------------
class ConfigurationParser:
    """Main parser for configuration files"""
    
    def __init__(self, config: Optional[ConfigParserConfig] = None):
        self.config = config or ConfigParserConfig()
        self.extractor = ConfigExtractor()
        self.detector = ConfigTypeDetector()
        self.stats = {
            'files_processed': 0,
            'files_skipped': 0,
            'errors': 0,
            'types_found': defaultdict(int),
            'secrets_found': 0
        }
    
    def should_skip_file(self, file_path: str) -> Tuple[bool, str]:
        """Determine if file should be skipped"""
        for pattern in self.config.ignore_patterns:
            if pattern in file_path:
                return True, f"Matches ignore pattern: {pattern}"
        
        try:
            size_mb = os.path.getsize(file_path) / (1024 * 1024)
            if size_mb > self.config.max_file_size_mb:
                return True, f"File too large: {size_mb:.2f}MB"
        except OSError as e:
            return True, f"Cannot access file: {e}"
        
        return False, ""
    
    def parse_file(self, file_path: str, project_name: str) -> Optional[ConfigurationFile]:
        """Parse a single configuration file"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Detect type
            config_type = self.detector.detect_type(file_path)
            
            # Parse based on type
            nested_structure = {}
            is_valid = True
            validation_errors = []
            
            try:
                if config_type == ConfigType.YAML or config_type == ConfigType.APPLICATION_CONFIG:
                    nested_structure = self.extractor.parse_yaml(content)
                elif config_type == ConfigType.JSON or config_type == ConfigType.PACKAGE_JSON:
                    nested_structure = self.extractor.parse_json(content)
                elif config_type == ConfigType.XML or config_type == ConfigType.MAVEN_POM:
                    nested_structure = self.extractor.parse_xml(content)
                elif config_type == ConfigType.PROPERTIES:
                    nested_structure = self.extractor.parse_properties(content)
                elif config_type == ConfigType.ENV:
                    nested_structure = self.extractor.parse_env(content)
                elif config_type == ConfigType.TOML:
                    nested_structure = self.extractor.parse_toml(content)
                elif config_type == ConfigType.INI:
                    nested_structure = self.extractor.parse_ini(content)
            except Exception as e:
                is_valid = False
                validation_errors.append(str(e))
                logger.warning(f"Error parsing {file_path}: {e}")
            
            # Flatten to properties
            properties = self.extractor.flatten_dict(nested_structure)
            
            # Detect secrets
            secrets = []
            if self.config.extract_secrets_info:
                secrets = self.extractor.detect_secrets(properties)
                self.stats['secrets_found'] += len(secrets)
            
            # Extract environment variables
            env_vars = self.extractor.extract_environment_variables(content)
            
            # Extract dependencies
            dependencies = []
            if config_type == ConfigType.MAVEN_POM:
                dependencies = self.extractor.extract_maven_dependencies(nested_structure)
            elif config_type == ConfigType.PACKAGE_JSON:
                dependencies = self.extractor.extract_npm_dependencies(nested_structure)
            
            # Extract infrastructure info
            ports = self.extractor.extract_ports(content)
            hosts = self.extractor.extract_hosts(content)
            databases = self.extractor.extract_databases(content)
            
            # Create content preview
            content_preview = content[:500] + "..." if len(content) > 500 else content
            
            # Get file timestamps
            path_obj = Path(file_path)
            created_at = datetime.fromtimestamp(path_obj.stat().st_ctime)
            modified_at = datetime.fromtimestamp(path_obj.stat().st_mtime)
            
            # Create ConfigurationFile object
            config_file = ConfigurationFile(
                project=project_name,
                file_name=path_obj.name,
                file_path=file_path,
                config_type=config_type,
                properties=properties,
                nested_structure=nested_structure if self.config.parse_nested_structures else {},
                secrets=secrets,
                environment_variables=env_vars,
                dependencies=dependencies,
                line_count=len(content.splitlines()),
                property_count=len(properties),
                ports=ports,
                hosts=hosts,
                databases=databases,
                content=content if self.config.include_full_content else None,
                content_preview=content_preview,
                is_valid=is_valid,
                validation_errors=validation_errors,
                created_at=created_at,
                modified_at=modified_at
            )
            
            return config_file
            
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}", exc_info=self.config.verbose)
            self.stats['errors'] += 1
            return None
    
    def parse_project(self, project_path: str) -> List[ConfigurationFile]:
        """Parse all configuration files in a project"""
        project_path = Path(project_path)
        
        if not project_path.exists():
            raise ValueError(f"Project path does not exist: {project_path}")
        
        project_name = project_path.name
        config_files = []
        
        # Config file extensions
        config_extensions = [
            '.yml', '.yaml', '.json', '.xml', '.properties',
            '.env', '.toml', '.ini', '.cfg', '.gradle'
        ]
        
        logger.info(f"Starting parse of configuration files in: {project_name}")
        
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if not any(
                pattern in d for pattern in self.config.ignore_patterns
            )]
            
            for file in files:
                # Check extension or specific file names
                if not (any(file.endswith(ext) for ext in config_extensions) or 
                       file.lower() in ['dockerfile', 'makefile', 'pom.xml', 'package.json']):
                    continue
                
                file_path = os.path.join(root, file)
                
                should_skip, reason = self.should_skip_file(file_path)
                if should_skip:
                    if self.config.verbose:
                        logger.debug(f"Skipping {file_path}: {reason}")
                    self.stats['files_skipped'] += 1
                    continue
                
                config_file = self.parse_file(file_path, project_name)
                
                if config_file:
                    config_files.append(config_file)
                    self.stats['files_processed'] += 1
                    self.stats['types_found'][config_file.config_type.value] += 1
                    
                    if self.config.verbose:
                        logger.debug(f"Parsed {config_file.file_name} ({config_file.config_type.value})")
        
        logger.info(f"Parsing complete. Processed: {self.stats['files_processed']}, "
                   f"Skipped: {self.stats['files_skipped']}, Errors: {self.stats['errors']}, "
                   f"Secrets: {self.stats['secrets_found']}")
        
        return config_files
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get parsing statistics"""
        return dict(self.stats)


# -----------------------------
# Alias for Compatibility
# -----------------------------
# Alias for backwards compatibility and ingestion service integration
ConfigParser = ConfigurationParser


# -----------------------------
# Utility Functions
# -----------------------------
def analyze_configuration(config_files: List[ConfigurationFile]) -> Dict[str, Any]:
    """Analyze configuration across project"""
    analysis = {
        'total_files': len(config_files),
        'by_type': defaultdict(int),
        'total_properties': 0,
        'total_secrets': 0,
        'hardcoded_secrets': 0,
        'externalized_secrets': 0,
        'total_dependencies': 0,
        'environment_variables': set(),
        'exposed_ports': set(),
        'external_hosts': set(),
        'databases': set(),
        'invalid_files': []
    }
    
    for config in config_files:
        analysis['by_type'][config.config_type.value] += 1
        analysis['total_properties'] += config.property_count
        analysis['total_secrets'] += len(config.secrets)
        analysis['total_dependencies'] += len(config.dependencies)
        
        for secret in config.secrets:
            if secret.is_hardcoded:
                analysis['hardcoded_secrets'] += 1
            if secret.is_externalized:
                analysis['externalized_secrets'] += 1
        
        analysis['environment_variables'].update(config.environment_variables)
        analysis['exposed_ports'].update(config.ports)
        analysis['external_hosts'].update(config.hosts)
        analysis['databases'].update(config.databases)
        
        if not config.is_valid:
            analysis['invalid_files'].append({
                'file': config.file_name,
                'errors': config.validation_errors
            })
    
    analysis['environment_variables'] = list(analysis['environment_variables'])
    analysis['exposed_ports'] = sorted(list(analysis['exposed_ports']))
    analysis['external_hosts'] = list(analysis['external_hosts'])
    analysis['databases'] = list(analysis['databases'])
    
    return dict(analysis)


def export_to_json(config_files: List[ConfigurationFile], output_path: str):
    """Export parsed configuration to JSON"""
    data = [c.to_dict() for c in config_files]
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=str)
    
    logger.info(f"Exported {len(data)} configuration files to {output_path}")


# -----------------------------
# Alias for Compatibility
# -----------------------------
# Alias for backwards compatibility and ingestion service integration
ConfigParser = ConfigurationParser


if __name__ == "__main__":
    print("Configuration Files Parser")
    print("Supports: YAML, JSON, XML, Properties, ENV, TOML, INI, Maven, NPM")
    print("\nExample usage:")
    print("  config = ConfigParserConfig(extract_secrets_info=True, verbose=True)")
    print("  parser = ConfigurationParser(config)")
    print("  configs = parser.parse_project('/path/to/project')")
    print("  analysis = analyze_configuration(configs)")
    print("\nOr using alias:")
    print("  parser = ConfigParser(config)")
    print("  configs = parser.parse_project('/path/to/project')")