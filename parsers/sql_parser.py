"""
SQL and Database Schema Parser

Comprehensive parser for database-related files including:
- SQL scripts (.sql)
- Database migrations (Flyway, Liquibase)
- Schema definitions
- DDL statements (CREATE, ALTER, DROP)
- DML statements (INSERT, UPDATE, DELETE)
- Stored procedures and functions
- Triggers and views
- Indexes and constraints
"""

import os
import re
import logging
from typing import List, Dict, Any, Optional, Set, Tuple
from pathlib import Path
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# -----------------------------
# Configuration
# -----------------------------
@dataclass
class SQLParserConfig:
    """Configuration for SQL parser"""
    include_full_content: bool = False
    max_file_size_mb: float = 20.0
    ignore_patterns: List[str] = field(default_factory=lambda: [
        "node_modules", ".git", "target", "build"
    ])
    extract_queries: bool = True
    analyze_complexity: bool = True
    detect_anti_patterns: bool = True
    verbose: bool = False


# -----------------------------
# Enums
# -----------------------------
class SQLFileType(Enum):
    """SQL file types"""
    MIGRATION = "migration"
    SCHEMA = "schema"
    SEED = "seed_data"
    PROCEDURE = "stored_procedure"
    FUNCTION = "function"
    TRIGGER = "trigger"
    VIEW = "view"
    SCRIPT = "script"
    FLYWAY = "flyway_migration"
    LIQUIBASE = "liquibase_changelog"
    UNKNOWN = "unknown"


class StatementType(Enum):
    """SQL statement types"""
    CREATE_TABLE = "create_table"
    CREATE_INDEX = "create_index"
    CREATE_VIEW = "create_view"
    CREATE_PROCEDURE = "create_procedure"
    CREATE_FUNCTION = "create_function"
    CREATE_TRIGGER = "create_trigger"
    ALTER_TABLE = "alter_table"
    DROP_TABLE = "drop_table"
    SELECT = "select"
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    GRANT = "grant"
    REVOKE = "revoke"
    COMMENT = "comment"
    UNKNOWN = "unknown"


class DatabaseType(Enum):
    """Database types"""
    MYSQL = "mysql"
    POSTGRESQL = "postgresql"
    ORACLE = "oracle"
    SQL_SERVER = "sql_server"
    SQLITE = "sqlite"
    GENERIC = "generic"


# -----------------------------
# Data Classes
# -----------------------------
@dataclass
class Column:
    """Represents a database column"""
    name: str
    data_type: str
    is_nullable: bool = True
    is_primary_key: bool = False
    is_foreign_key: bool = False
    default_value: Optional[str] = None
    auto_increment: bool = False
    foreign_key_ref: Optional[str] = None
    constraints: List[str] = field(default_factory=list)


@dataclass
class Index:
    """Represents a database index"""
    name: str
    columns: List[str]
    is_unique: bool = False
    is_primary: bool = False
    index_type: Optional[str] = None


@dataclass
class Table:
    """Represents a database table"""
    name: str
    schema: Optional[str] = None
    columns: List[Column] = field(default_factory=list)
    indexes: List[Index] = field(default_factory=list)
    primary_key: List[str] = field(default_factory=list)
    foreign_keys: List[Dict[str, str]] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    comment: Optional[str] = None


@dataclass
class SQLStatement:
    """Represents a parsed SQL statement"""
    statement_type: StatementType
    statement_text: str
    line_number: int
    affected_tables: List[str] = field(default_factory=list)
    affected_columns: List[str] = field(default_factory=list)
    has_join: bool = False
    has_subquery: bool = False
    has_aggregate: bool = False
    complexity_score: int = 0


@dataclass
class StoredProcedure:
    """Represents a stored procedure or function"""
    name: str
    procedure_type: str  # 'PROCEDURE' or 'FUNCTION'
    parameters: List[Dict[str, str]] = field(default_factory=list)
    return_type: Optional[str] = None
    body: str = ""
    line_number: int = 0


@dataclass
class Migration:
    """Represents a database migration"""
    version: str
    description: str
    migration_type: str  # 'up' or 'down' or 'versioned'
    checksum: Optional[str] = None
    statements: List[SQLStatement] = field(default_factory=list)


@dataclass
class AntiPattern:
    """Represents a detected SQL anti-pattern"""
    pattern_name: str
    description: str
    line_number: int
    severity: str  # 'low', 'medium', 'high'
    recommendation: str = ""


@dataclass
class SQLFile:
    """Represents a parsed SQL file"""
    project: str
    file_name: str
    file_path: str
    sql_file_type: SQLFileType
    database_type: DatabaseType
    
    # Schema elements
    tables: List[Table] = field(default_factory=list)
    views: List[str] = field(default_factory=list)
    procedures: List[StoredProcedure] = field(default_factory=list)
    functions: List[StoredProcedure] = field(default_factory=list)
    triggers: List[str] = field(default_factory=list)
    
    # Statements
    statements: List[SQLStatement] = field(default_factory=list)
    
    # Migration info
    migration_info: Optional[Migration] = None
    
    # Analysis
    anti_patterns: List[AntiPattern] = field(default_factory=list)
    complexity_metrics: Dict[str, int] = field(default_factory=dict)
    
    # Statistics
    line_count: int = 0
    statement_count: int = 0
    table_count: int = 0
    
    # References
    referenced_tables: Set[str] = field(default_factory=set)
    referenced_schemas: Set[str] = field(default_factory=set)
    
    # Raw content (optional)
    content: Optional[str] = None
    content_preview: str = ""
    
    # Timestamps
    created_at: Optional[datetime] = None
    modified_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with safe serialization"""
        
        # Manually serialize tables to avoid asdict() issues
        serialized_tables = []
        for table in self.tables:
            if isinstance(table, dict):
                serialized_tables.append(table)
            else:
                # Serialize Table dataclass manually
                table_dict = {
                    'name': table.name,
                    'schema': table.schema,
                    'columns': [
                        {
                            'name': c.name,
                            'data_type': c.data_type,
                            'is_nullable': c.is_nullable,
                            'is_primary_key': c.is_primary_key,
                            'is_foreign_key': c.is_foreign_key,
                            'default_value': c.default_value,
                            'auto_increment': c.auto_increment,
                            'foreign_key_ref': c.foreign_key_ref,
                            'constraints': list(c.constraints) if hasattr(c, 'constraints') else []
                        }
                        for c in (table.columns if hasattr(table, 'columns') else [])
                    ],
                    'indexes': [
                        {
                            'name': idx.name,
                            'columns': list(idx.columns),
                            'is_unique': idx.is_unique,
                            'is_primary': idx.is_primary,
                            'index_type': idx.index_type
                        }
                        for idx in (table.indexes if hasattr(table, 'indexes') else [])
                    ],
                    'primary_key': list(table.primary_key) if hasattr(table, 'primary_key') else [],
                    'foreign_keys': list(table.foreign_keys) if hasattr(table, 'foreign_keys') else [],
                    'constraints': list(table.constraints) if hasattr(table, 'constraints') else [],
                    'comment': table.comment if hasattr(table, 'comment') else None
                }
                serialized_tables.append(table_dict)
        
        # Serialize statements
        serialized_statements = []
        for stmt in self.statements:
            if isinstance(stmt, dict):
                serialized_statements.append(stmt)
            else:
                serialized_statements.append({
                    'statement_type': stmt.statement_type.value if hasattr(stmt.statement_type, 'value') else str(stmt.statement_type),
                    'statement_text': stmt.statement_text[:500] if hasattr(stmt, 'statement_text') else '',
                    'line_number': stmt.line_number if hasattr(stmt, 'line_number') else 0,
                    'affected_tables': list(stmt.affected_tables) if hasattr(stmt, 'affected_tables') else [],
                    'affected_columns': list(stmt.affected_columns) if hasattr(stmt, 'affected_columns') else [],
                    'has_join': stmt.has_join if hasattr(stmt, 'has_join') else False,
                    'has_subquery': stmt.has_subquery if hasattr(stmt, 'has_subquery') else False,
                    'has_aggregate': stmt.has_aggregate if hasattr(stmt, 'has_aggregate') else False,
                    'complexity_score': stmt.complexity_score if hasattr(stmt, 'complexity_score') else 0
                })
        
        # Serialize procedures
        serialized_procedures = []
        for proc in self.procedures:
            if isinstance(proc, dict):
                serialized_procedures.append(proc)
            else:
                serialized_procedures.append({
                    'name': proc.name,
                    'procedure_type': proc.procedure_type,
                    'parameters': list(proc.parameters) if hasattr(proc, 'parameters') else [],
                    'return_type': proc.return_type if hasattr(proc, 'return_type') else None,
                    'body': proc.body if hasattr(proc, 'body') else '',
                    'line_number': proc.line_number if hasattr(proc, 'line_number') else 0
                })
        
        # Serialize anti-patterns
        serialized_anti_patterns = []
        for ap in self.anti_patterns:
            if isinstance(ap, dict):
                serialized_anti_patterns.append(ap)
            else:
                serialized_anti_patterns.append({
                    'pattern_name': ap.pattern_name,
                    'description': ap.description,
                    'line_number': ap.line_number,
                    'severity': ap.severity,
                    'recommendation': ap.recommendation if hasattr(ap, 'recommendation') else ''
                })
        
        # Build result dictionary
        return {
            'project': self.project,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'sql_file_type': self.sql_file_type.value,
            'database_type': self.database_type.value,
            
            'tables': serialized_tables,
            'views': list(self.views),
            'procedures': serialized_procedures,
            'functions': serialized_procedures,  # Same structure as procedures
            'triggers': list(self.triggers),
            'statements': serialized_statements,
            
            'migration_info': {
                'version': self.migration_info.version,
                'description': self.migration_info.description,
                'migration_type': self.migration_info.migration_type,
                'checksum': self.migration_info.checksum
            } if self.migration_info else None,
            
            'anti_patterns': serialized_anti_patterns,
            'complexity_metrics': dict(self.complexity_metrics),
            'line_count': self.line_count,
            'statement_count': self.statement_count,
            'table_count': self.table_count,
            
            'referenced_tables': sorted(list(self.referenced_tables)),
            'referenced_schemas': sorted(list(self.referenced_schemas)),
            
            'content': self.content,
            'content_preview': self.content_preview,
            
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'modified_at': self.modified_at.isoformat() if self.modified_at else None
        }
# -----------------------------
# Extraction Functions
# -----------------------------
class SQLExtractor:
    """Handles extraction of SQL elements"""
    
    # Statement patterns
    CREATE_TABLE_PATTERN = re.compile(
        r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:(\w+)\.)?(\w+)',
        re.IGNORECASE
    )
    
    CREATE_INDEX_PATTERN = re.compile(
        r'CREATE\s+(UNIQUE\s+)?INDEX\s+(\w+)\s+ON\s+(\w+)',
        re.IGNORECASE
    )
    
    ALTER_TABLE_PATTERN = re.compile(
        r'ALTER\s+TABLE\s+(?:(\w+)\.)?(\w+)',
        re.IGNORECASE
    )
    
    INSERT_PATTERN = re.compile(
        r'INSERT\s+INTO\s+(?:(\w+)\.)?(\w+)',
        re.IGNORECASE
    )
    
    UPDATE_PATTERN = re.compile(
        r'UPDATE\s+(?:(\w+)\.)?(\w+)',
        re.IGNORECASE
    )
    
    DELETE_PATTERN = re.compile(
        r'DELETE\s+FROM\s+(?:(\w+)\.)?(\w+)',
        re.IGNORECASE
    )
    
    SELECT_PATTERN = re.compile(
        r'SELECT\s+.*?\s+FROM\s+(?:(\w+)\.)?(\w+)',
        re.IGNORECASE | re.DOTALL
    )
    
    # Column definition pattern
    COLUMN_PATTERN = re.compile(
        r'(\w+)\s+([\w\(\),\s]+?)(?:\s+(NOT\s+NULL|NULL|PRIMARY\s+KEY|AUTO_INCREMENT|DEFAULT\s+\S+|REFERENCES\s+\S+))*',
        re.IGNORECASE
    )
    
    # Stored procedure pattern
    PROCEDURE_PATTERN = re.compile(
        r'CREATE\s+(PROCEDURE|FUNCTION)\s+(\w+)\s*\((.*?)\)',
        re.IGNORECASE | re.DOTALL
    )
    
    # Flyway version pattern
    FLYWAY_VERSION_PATTERN = re.compile(r'V(\d+(?:_\d+)*)__(.+)\.sql')
    
    @staticmethod
    def detect_database_type(content: str, file_path: str) -> DatabaseType:
        """Detect database type from SQL syntax"""
        content_lower = content.lower()
        
        # PostgreSQL indicators
        if any(keyword in content_lower for keyword in ['serial', 'returning', 'generate_series', 'pg_']):
            return DatabaseType.POSTGRESQL
        
        # MySQL indicators
        if any(keyword in content_lower for keyword in ['auto_increment', 'engine=innodb', 'show tables']):
            return DatabaseType.MYSQL
        
        # SQL Server indicators
        if any(keyword in content_lower for keyword in ['identity(', 'getdate()', 'sysobjects']):
            return DatabaseType.SQL_SERVER
        
        # Oracle indicators
        if any(keyword in content_lower for keyword in ['number(', 'sysdate', 'dual', 'sequence']):
            return DatabaseType.ORACLE
        
        return DatabaseType.GENERIC
    
    @staticmethod
    def split_statements(content: str) -> List[Tuple[str, int]]:
        """Split SQL content into individual statements"""
        statements = []
        lines = content.splitlines()
        
        current_statement = []
        start_line = 1
        in_block = False
        block_keywords = ['begin', 'case', 'loop', 'procedure', 'function']
        
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            # Skip comments
            if stripped.startswith('--') or stripped.startswith('#'):
                continue
            
            # Check for block start
            if any(stripped.lower().startswith(kw) for kw in block_keywords):
                in_block = True
            
            current_statement.append(line)
            
            # Check for statement end
            if ';' in stripped and not in_block:
                statement_text = '\n'.join(current_statement).strip()
                if statement_text:
                    statements.append((statement_text, start_line))
                current_statement = []
                start_line = i + 1
            
            # Check for block end
            if in_block and 'end' in stripped.lower():
                in_block = False
        
        # Add remaining statement
        if current_statement:
            statement_text = '\n'.join(current_statement).strip()
            if statement_text:
                statements.append((statement_text, start_line))
        
        return statements
    
    @staticmethod
    def parse_statement_type(statement: str) -> StatementType:
        """Determine SQL statement type"""
        statement_upper = statement.upper().strip()
        
        if statement_upper.startswith('CREATE TABLE'):
            return StatementType.CREATE_TABLE
        elif statement_upper.startswith('CREATE INDEX') or statement_upper.startswith('CREATE UNIQUE INDEX'):
            return StatementType.CREATE_INDEX
        elif statement_upper.startswith('CREATE VIEW'):
            return StatementType.CREATE_VIEW
        elif statement_upper.startswith('CREATE PROCEDURE'):
            return StatementType.CREATE_PROCEDURE
        elif statement_upper.startswith('CREATE FUNCTION'):
            return StatementType.CREATE_FUNCTION
        elif statement_upper.startswith('CREATE TRIGGER'):
            return StatementType.CREATE_TRIGGER
        elif statement_upper.startswith('ALTER TABLE'):
            return StatementType.ALTER_TABLE
        elif statement_upper.startswith('DROP TABLE'):
            return StatementType.DROP_TABLE
        elif statement_upper.startswith('SELECT'):
            return StatementType.SELECT
        elif statement_upper.startswith('INSERT'):
            return StatementType.INSERT
        elif statement_upper.startswith('UPDATE'):
            return StatementType.UPDATE
        elif statement_upper.startswith('DELETE'):
            return StatementType.DELETE
        elif statement_upper.startswith('GRANT'):
            return StatementType.GRANT
        elif statement_upper.startswith('REVOKE'):
            return StatementType.REVOKE
        elif statement_upper.startswith('COMMENT'):
            return StatementType.COMMENT
        
        return StatementType.UNKNOWN
    
    @staticmethod
    def extract_table_from_create(statement: str) -> Optional[Table]:
        """Extract table definition from CREATE TABLE statement"""
        match = SQLExtractor.CREATE_TABLE_PATTERN.search(statement)
        if not match:
            return None
        
        schema = match.group(1)
        table_name = match.group(2)
        
        # Extract column definitions
        columns = []
        
        # Find column definitions between parentheses
        paren_start = statement.find('(')
        paren_end = statement.rfind(')')
        
        if paren_start != -1 and paren_end != -1:
            columns_block = statement[paren_start + 1:paren_end]
            
            # Split by comma (simplified - doesn't handle nested parens perfectly)
            for col_def in columns_block.split(','):
                col_def = col_def.strip()
                if not col_def or col_def.upper().startswith(('PRIMARY', 'FOREIGN', 'UNIQUE', 'CHECK', 'CONSTRAINT')):
                    continue
                
                parts = col_def.split()
                if len(parts) >= 2:
                    col_name = parts[0]
                    col_type = parts[1]
                    
                    # Determine properties
                    is_nullable = 'NOT NULL' not in col_def.upper()
                    is_primary = 'PRIMARY KEY' in col_def.upper()
                    auto_increment = 'AUTO_INCREMENT' in col_def.upper() or 'SERIAL' in col_def.upper()
                    
                    # Extract default value
                    default_match = re.search(r'DEFAULT\s+([^\s,]+)', col_def, re.IGNORECASE)
                    default_value = default_match.group(1) if default_match else None
                    
                    columns.append(Column(
                        name=col_name,
                        data_type=col_type,
                        is_nullable=is_nullable,
                        is_primary_key=is_primary,
                        auto_increment=auto_increment,
                        default_value=default_value
                    ))
        
        return Table(
            name=table_name,
            schema=schema,
            columns=columns
        )
    
    @staticmethod
    def extract_affected_tables(statement: str, statement_type: StatementType) -> List[str]:
        """Extract table names affected by statement"""
        tables = []
        
        if statement_type == StatementType.CREATE_TABLE:
            match = SQLExtractor.CREATE_TABLE_PATTERN.search(statement)
            if match:
                tables.append(match.group(2))
        
        elif statement_type == StatementType.ALTER_TABLE:
            match = SQLExtractor.ALTER_TABLE_PATTERN.search(statement)
            if match:
                tables.append(match.group(2))
        
        elif statement_type == StatementType.INSERT:
            match = SQLExtractor.INSERT_PATTERN.search(statement)
            if match:
                tables.append(match.group(2))
        
        elif statement_type == StatementType.UPDATE:
            match = SQLExtractor.UPDATE_PATTERN.search(statement)
            if match:
                tables.append(match.group(2))
        
        elif statement_type == StatementType.DELETE:
            match = SQLExtractor.DELETE_PATTERN.search(statement)
            if match:
                tables.append(match.group(2))
        
        elif statement_type == StatementType.SELECT:
            # Extract all table names from FROM and JOIN clauses
            from_pattern = re.compile(r'(?:FROM|JOIN)\s+(?:(\w+)\.)?(\w+)', re.IGNORECASE)
            for match in from_pattern.finditer(statement):
                tables.append(match.group(2))
        
        return tables
    
    @staticmethod
    def analyze_statement_complexity(statement: str, statement_type: StatementType) -> Dict[str, Any]:
        """Analyze statement complexity"""
        complexity = {
            'score': 1,
            'has_join': False,
            'has_subquery': False,
            'has_aggregate': False,
            'join_count': 0,
            'subquery_count': 0
        }
        
        statement_upper = statement.upper()
        
        # Check for JOINs
        join_keywords = ['INNER JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'FULL JOIN', 'CROSS JOIN', 'JOIN']
        for join_kw in join_keywords:
            count = statement_upper.count(join_kw)
            if count > 0:
                complexity['has_join'] = True
                complexity['join_count'] += count
                complexity['score'] += count
        
        # Check for subqueries
        if '(SELECT' in statement_upper:
            complexity['has_subquery'] = True
            complexity['subquery_count'] = statement_upper.count('(SELECT')
            complexity['score'] += complexity['subquery_count'] * 2
        
        # Check for aggregates
        aggregates = ['COUNT(', 'SUM(', 'AVG(', 'MIN(', 'MAX(', 'GROUP BY', 'HAVING']
        if any(agg in statement_upper for agg in aggregates):
            complexity['has_aggregate'] = True
            complexity['score'] += 1
        
        # Check for UNION
        if 'UNION' in statement_upper:
            complexity['score'] += 2
        
        return complexity
    
    @staticmethod
    def detect_anti_patterns(statement: str, line_number: int) -> List[AntiPattern]:
        """Detect SQL anti-patterns"""
        anti_patterns = []
        statement_upper = statement.upper()
        
        # SELECT *
        if 'SELECT *' in statement_upper or 'SELECT  *' in statement_upper:
            anti_patterns.append(AntiPattern(
                pattern_name="SELECT_STAR",
                description="Using SELECT * instead of explicit column names",
                line_number=line_number,
                severity="low",
                recommendation="Specify explicit column names for better performance and maintainability"
            ))
        
        # Missing WHERE in UPDATE/DELETE
        if ('UPDATE ' in statement_upper or 'DELETE FROM' in statement_upper) and 'WHERE' not in statement_upper:
            anti_patterns.append(AntiPattern(
                pattern_name="MISSING_WHERE_CLAUSE",
                description="UPDATE or DELETE without WHERE clause",
                line_number=line_number,
                severity="high",
                recommendation="Always use WHERE clause to prevent accidental mass updates/deletes"
            ))
        
        # NOT IN with NULL
        if 'NOT IN' in statement_upper and 'NULL' in statement_upper:
            anti_patterns.append(AntiPattern(
                pattern_name="NOT_IN_WITH_NULL",
                description="Using NOT IN with potentially NULL values",
                line_number=line_number,
                severity="medium",
                recommendation="Use NOT EXISTS or LEFT JOIN with NULL check instead"
            ))
        
        # LIKE with leading wildcard
        if re.search(r"LIKE\s+['\"]%", statement, re.IGNORECASE):
            anti_patterns.append(AntiPattern(
                pattern_name="LEADING_WILDCARD",
                description="LIKE with leading wildcard prevents index usage",
                line_number=line_number,
                severity="medium",
                recommendation="Avoid leading wildcards or consider full-text search"
            ))
        
        return anti_patterns
    
    @staticmethod
    def extract_procedures(content: str) -> List[StoredProcedure]:
        """Extract stored procedures and functions"""
        procedures = []
        
        for match in SQLExtractor.PROCEDURE_PATTERN.finditer(content):
            proc_type = match.group(1).upper()
            name = match.group(2)
            params_str = match.group(3)
            
            # Parse parameters
            parameters = []
            if params_str.strip():
                for param in params_str.split(','):
                    param = param.strip()
                    if param:
                        parts = param.split()
                        if len(parts) >= 2:
                            parameters.append({
                                'name': parts[0],
                                'type': parts[1]
                            })
            
            line_number = content[:match.start()].count('\n') + 1
            
            procedures.append(StoredProcedure(
                name=name,
                procedure_type=proc_type,
                parameters=parameters,
                line_number=line_number
            ))
        
        return procedures


# -----------------------------
# Type Detection
# -----------------------------
class SQLFileTypeDetector:
    """Determines SQL file type"""
    
    @staticmethod
    def detect_type(file_path: str, content: str) -> SQLFileType:
        """Detect SQL file type"""
        file_name = Path(file_path).name.lower()
        
        # Flyway migration
        if SQLExtractor.FLYWAY_VERSION_PATTERN.match(file_name):
            return SQLFileType.FLYWAY
        
        # Liquibase
        if 'liquibase' in file_name or 'changelog' in file_name:
            return SQLFileType.LIQUIBASE
        
        # Check content
        content_upper = content.upper()
        
        if 'CREATE PROCEDURE' in content_upper or 'CREATE FUNCTION' in content_upper:
            return SQLFileType.PROCEDURE
        
        if 'CREATE TRIGGER' in content_upper:
            return SQLFileType.TRIGGER
        
        if 'CREATE VIEW' in content_upper:
            return SQLFileType.VIEW
        
        if 'CREATE TABLE' in content_upper:
            if 'INSERT INTO' in content_upper:
                return SQLFileType.SEED
            return SQLFileType.SCHEMA
        
        # Check file name patterns
        if 'migration' in file_name or 'migrate' in file_name:
            return SQLFileType.MIGRATION
        if 'schema' in file_name or 'ddl' in file_name:
            return SQLFileType.SCHEMA
        if 'seed' in file_name or 'data' in file_name:
            return SQLFileType.SEED
        
        return SQLFileType.SCRIPT


# -----------------------------
# Main Parser
# -----------------------------
class SQLParser:
    """Main parser for SQL files"""
    
    def __init__(self, config: Optional[SQLParserConfig] = None):
        self.config = config or SQLParserConfig()
        self.extractor = SQLExtractor()
        self.detector = SQLFileTypeDetector()
        self.stats = {
            'files_processed': 0,
            'files_skipped': 0,
            'errors': 0,
            'types_found': defaultdict(int),
            'anti_patterns_found': 0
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
    
    def parse_file(self, file_path: str, project_name: str) -> Optional[SQLFile]:
        """Parse a single SQL file"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Detect types
            sql_file_type = self.detector.detect_type(file_path, content)
            database_type = self.extractor.detect_database_type(content, file_path)
            
            # Split into statements
            statement_list = self.extractor.split_statements(content)
            
            # Parse statements
            statements = []
            tables = []
            procedures = []
            functions = []
            anti_patterns = []
            referenced_tables = set()
            
            for stmt_text, line_num in statement_list:
                stmt_type = self.extractor.parse_statement_type(stmt_text)
                
                # Extract affected tables
                affected_tables = self.extractor.extract_affected_tables(stmt_text, stmt_type)
                referenced_tables.update(affected_tables)
                
                # Analyze complexity
                complexity = self.extractor.analyze_statement_complexity(stmt_text, stmt_type)
                
                # Detect anti-patterns
                if self.config.detect_anti_patterns:
                    stmt_anti_patterns = self.extractor.detect_anti_patterns(stmt_text, line_num)
                    anti_patterns.extend(stmt_anti_patterns)
                
                statements.append(SQLStatement(
                    statement_type=stmt_type,
                    statement_text=stmt_text[:500],  # Truncate long statements
                    line_number=line_num,
                    affected_tables=affected_tables,
                    has_join=complexity['has_join'],
                    has_subquery=complexity['has_subquery'],
                    has_aggregate=complexity['has_aggregate'],
                    complexity_score=complexity['score']
                ))
                
                # Extract table definitions
                if stmt_type == StatementType.CREATE_TABLE:
                    table = self.extractor.extract_table_from_create(stmt_text)
                    if table:
                        tables.append(table)
            
            # Extract procedures and functions
            procs = self.extractor.extract_procedures(content)
            for proc in procs:
                if proc.procedure_type == 'PROCEDURE':
                    procedures.append(proc)
                else:
                    functions.append(proc)
            
            self.stats['anti_patterns_found'] += len(anti_patterns)
            
            # Calculate complexity metrics
            complexity_metrics = {
                'total_statements': len(statements),
                'avg_complexity': sum(s.complexity_score for s in statements) // len(statements) if statements else 0,
                'max_complexity': max((s.complexity_score for s in statements), default=0),
                'statements_with_joins': sum(1 for s in statements if s.has_join),
                'statements_with_subqueries': sum(1 for s in statements if s.has_subquery)
            }
            
            # Extract migration info if Flyway
            migration_info = None
            if sql_file_type == SQLFileType.FLYWAY:
                match = SQLExtractor.FLYWAY_VERSION_PATTERN.match(Path(file_path).name)
                if match:
                    migration_info = Migration(
                        version=match.group(1).replace('_', '.'),
                        description=match.group(2).replace('_', ' '),
                        migration_type='versioned',
                        statements=statements
                    )
            
            # Create content preview
            content_preview = content[:500] + "..." if len(content) > 500 else content
            
            # Get file timestamps
            path_obj = Path(file_path)
            created_at = datetime.fromtimestamp(path_obj.stat().st_ctime)
            modified_at = datetime.fromtimestamp(path_obj.stat().st_mtime)
            
            # Create SQLFile object
            sql_file = SQLFile(
                project=project_name,
                file_name=path_obj.name,
                file_path=file_path,
                sql_file_type=sql_file_type,
                database_type=database_type,
                tables=tables,
                procedures=procedures,
                functions=functions,
                statements=statements,
                migration_info=migration_info,
                anti_patterns=anti_patterns,
                complexity_metrics=complexity_metrics,
                line_count=len(content.splitlines()),
                statement_count=len(statements),
                table_count=len(tables),
                referenced_tables=referenced_tables,
                content=content if self.config.include_full_content else None,
                content_preview=content_preview,
                created_at=created_at,
                modified_at=modified_at
            )
            
            return sql_file
            
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}", exc_info=self.config.verbose)
            self.stats['errors'] += 1
            return None
    
    def parse_project(self, project_path: str) -> List[SQLFile]:
        """Parse all SQL files in a project"""
        project_path = Path(project_path)
        
        if not project_path.exists():
            raise ValueError(f"Project path does not exist: {project_path}")
        
        project_name = project_path.name
        sql_files = []
        
        logger.info(f"Starting parse of SQL files in: {project_name}")
        
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if not any(
                pattern in d for pattern in self.config.ignore_patterns
            )]
            
            for file in files:
                if not file.endswith('.sql'):
                    continue
                
                file_path = os.path.join(root, file)
                
                should_skip, reason = self.should_skip_file(file_path)
                if should_skip:
                    if self.config.verbose:
                        logger.debug(f"Skipping {file_path}: {reason}")
                    self.stats['files_skipped'] += 1
                    continue
                
                sql_file = self.parse_file(file_path, project_name)
                
                if sql_file:
                    sql_files.append(sql_file)
                    self.stats['files_processed'] += 1
                    self.stats['types_found'][sql_file.sql_file_type.value] += 1
                    
                    if self.config.verbose:
                        logger.debug(f"Parsed {sql_file.file_name} ({sql_file.sql_file_type.value})")
        
        logger.info(f"Parsing complete. Processed: {self.stats['files_processed']}, "
                   f"Skipped: {self.stats['files_skipped']}, Errors: {self.stats['errors']}, "
                   f"Anti-patterns: {self.stats['anti_patterns_found']}")
        
        return sql_files
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get parsing statistics"""
        return dict(self.stats)


# -----------------------------
# Utility Functions
# -----------------------------
def analyze_database_schema(sql_files: List[SQLFile]) -> Dict[str, Any]:
    """Analyze database schema across project"""
    analysis = {
        'total_files': len(sql_files),
        'by_type': defaultdict(int),
        'by_database': defaultdict(int),
        'total_tables': 0,
        'total_procedures': 0,
        'total_functions': 0,
        'total_statements': 0,
        'anti_patterns': defaultdict(int),
        'all_tables': set(),
        'migrations': [],
        'complexity_distribution': {'low': 0, 'medium': 0, 'high': 0}
    }
    
    for sql_file in sql_files:
        analysis['by_type'][sql_file.sql_file_type.value] += 1
        analysis['by_database'][sql_file.database_type.value] += 1
        analysis['total_tables'] += sql_file.table_count
        analysis['total_procedures'] += len(sql_file.procedures)
        analysis['total_functions'] += len(sql_file.functions)
        analysis['total_statements'] += sql_file.statement_count
        
        for table in sql_file.tables:
            analysis['all_tables'].add(table.name)
        
        for ap in sql_file.anti_patterns:
            analysis['anti_patterns'][ap.pattern_name] += 1
        
        if sql_file.migration_info:
            analysis['migrations'].append({
                'version': sql_file.migration_info.version,
                'description': sql_file.migration_info.description,
                'file': sql_file.file_name
            })
        
        # Complexity distribution
        avg_complexity = sql_file.complexity_metrics.get('avg_complexity', 0)
        if avg_complexity <= 2:
            analysis['complexity_distribution']['low'] += 1
        elif avg_complexity <= 5:
            analysis['complexity_distribution']['medium'] += 1
        else:
            analysis['complexity_distribution']['high'] += 1
    
    analysis['all_tables'] = sorted(list(analysis['all_tables']))
    
    return dict(analysis)


def export_to_json(sql_files: List[SQLFile], output_path: str):
    """Export parsed SQL files to JSON"""
    import json
    
    data = [s.to_dict() for s in sql_files]
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=str)
    
    logger.info(f"Exported {len(data)} SQL files to {output_path}")


if __name__ == "__main__":
    print("SQL and Database Schema Parser")
    print("Supports: SQL scripts, migrations, schema, procedures, functions")
    print("\nExample usage:")
    print("  config = SQLParserConfig(detect_anti_patterns=True, verbose=True)")
    print("  parser = SQLParser(config)")
    print("  sql_files = parser.parse_project('/path/to/project')")
    print("  analysis = analyze_database_schema(sql_files)")