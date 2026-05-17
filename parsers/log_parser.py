"""
Unified Log Parser v1.0
Comprehensive log parsing for Java applications

Features:
- Application logs (Log4j, Logback, SLF4J)
- Access logs (Apache, Nginx, Tomcat)
- Error/Exception extraction
- Performance metrics
- Pattern detection
- Anomaly detection
- Stack trace parsing
- Request/Response tracking

Supported Formats:
- Standard Java logging (timestamp, level, logger, message)
- Apache/Nginx access logs
- Spring Boot logs
- Custom formats via regex

Version: 1.0
"""

import os
import re
import logging
from typing import List, Dict, Any, Optional, Set, Tuple
from pathlib import Path
from dataclasses import dataclass, field, asdict
from datetime import datetime
from collections import defaultdict, Counter
from enum import Enum

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ========================================================================
# ENUMS & CONSTANTS
# ========================================================================

class LogLevel(Enum):
    """Log severity levels"""
    TRACE = "TRACE"
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    FATAL = "FATAL"


class LogFormat(Enum):
    """Supported log formats"""
    JAVA_STANDARD = "java_standard"
    SPRING_BOOT = "spring_boot"
    LOG4J = "log4j"
    LOGBACK = "logback"
    APACHE_ACCESS = "apache_access"
    NGINX_ACCESS = "nginx_access"
    TOMCAT_ACCESS = "tomcat_access"
    CUSTOM = "custom"


# ========================================================================
# DATA CLASSES
# ========================================================================

@dataclass
class LogEntry:
    """Represents a single log entry"""
    timestamp: Optional[datetime] = None
    level: Optional[str] = None
    logger: Optional[str] = None
    thread: Optional[str] = None
    message: str = ""
    exception_type: Optional[str] = None
    exception_message: Optional[str] = None
    stack_trace: List[str] = field(default_factory=list)
    line_number: int = 0
    raw_line: str = ""
    
    # For access logs
    ip_address: Optional[str] = None
    method: Optional[str] = None
    url: Optional[str] = None
    status_code: Optional[int] = None
    response_time: Optional[float] = None
    user_agent: Optional[str] = None
    referer: Optional[str] = None
    
    # Metadata
    file_path: str = ""
    log_format: str = LogFormat.JAVA_STANDARD.value
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        if self.timestamp:
            result['timestamp'] = self.timestamp.isoformat()
        return result


@dataclass
class ErrorPattern:
    """Detected error pattern"""
    exception_type: str
    count: int
    sample_messages: List[str] = field(default_factory=list)
    affected_classes: Set[str] = field(default_factory=set)
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    stack_trace_patterns: List[str] = field(default_factory=list)


@dataclass
class PerformanceMetric:
    """Performance metric from logs"""
    operation: str
    avg_time: float
    min_time: float
    max_time: float
    count: int
    percentile_95: float = 0.0
    percentile_99: float = 0.0


@dataclass
class LogAnalysis:
    """Complete log analysis results"""
    file_path: str
    total_lines: int
    log_format: str
    
    # Counts
    log_levels: Dict[str, int] = field(default_factory=dict)
    unique_loggers: Set[str] = field(default_factory=set)
    unique_threads: Set[str] = field(default_factory=set)
    
    # Errors
    error_count: int = 0
    warning_count: int = 0
    error_patterns: List[ErrorPattern] = field(default_factory=list)
    
    # Performance
    performance_metrics: List[PerformanceMetric] = field(default_factory=list)
    slow_operations: List[Dict[str, Any]] = field(default_factory=list)
    
    # Timeframe
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    
    # Anomalies
    anomalies: List[Dict[str, Any]] = field(default_factory=list)
    
    # Access log specific
    top_urls: List[Tuple[str, int]] = field(default_factory=list)
    status_codes: Dict[int, int] = field(default_factory=dict)
    top_ips: List[Tuple[str, int]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        result['unique_loggers'] = list(self.unique_loggers)
        result['unique_threads'] = list(self.unique_threads)
        if self.start_time:
            result['start_time'] = self.start_time.isoformat()
        if self.end_time:
            result['end_time'] = self.end_time.isoformat()
        return result


# ========================================================================
# LOG PATTERNS
# ========================================================================

class LogPatterns:
    """Regex patterns for different log formats"""
    
    # Java Standard: 2024-01-15 10:30:45.123 [main] INFO  com.example.MyClass - Message
    JAVA_STANDARD = re.compile(
        r'(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[.,]\d{3})\s+'
        r'\[?(?P<thread>[^\]]+)\]?\s+'
        r'(?P<level>TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\s+'
        r'(?P<logger>[\w\.]+)\s*-\s*'
        r'(?P<message>.+)'
    )
    
    # Spring Boot: 2024-01-15 10:30:45.123  INFO 12345 --- [  main] com.example.MyClass : Message
    SPRING_BOOT = re.compile(
        r'(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[.,]\d{3})\s+'
        r'(?P<level>TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\s+'
        r'(?P<pid>\d+)\s+---\s+'
        r'\[\s*(?P<thread>[^\]]+)\]\s+'
        r'(?P<logger>[\w\.]+)\s*:\s*'
        r'(?P<message>.+)'
    )
    
    # Log4j: [2024-01-15 10:30:45,123] INFO  [main] com.example.MyClass - Message
    LOG4J = re.compile(
        r'\[(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[.,]\d{3})\]\s+'
        r'(?P<level>TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\s+'
        r'\[(?P<thread>[^\]]+)\]\s+'
        r'(?P<logger>[\w\.]+)\s*-\s*'
        r'(?P<message>.+)'
    )
    
    # Apache Access: 192.168.1.1 - - [15/Jan/2024:10:30:45 +0000] "GET /api/users HTTP/1.1" 200 1234
    APACHE_ACCESS = re.compile(
        r'(?P<ip>[\d\.]+)\s+-\s+-\s+'
        r'\[(?P<timestamp>[^\]]+)\]\s+'
        r'"(?P<method>\w+)\s+(?P<url>[^\s]+)\s+HTTP/[\d\.]+"\s+'
        r'(?P<status>\d+)\s+'
        r'(?P<size>\d+|-)\s*'
        r'("(?P<referer>[^"]*)"\s+"(?P<user_agent>[^"]*)")?'
    )
    
    # Nginx Access: 192.168.1.1 - - [15/Jan/2024:10:30:45 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla/5.0..."
    NGINX_ACCESS = APACHE_ACCESS  # Same format
    
    # Tomcat Access: 192.168.1.1 - - [15/Jan/2024:10:30:45 +0000] "GET /api/users HTTP/1.1" 200 1234 0.123
    TOMCAT_ACCESS = re.compile(
        r'(?P<ip>[\d\.]+)\s+-\s+-\s+'
        r'\[(?P<timestamp>[^\]]+)\]\s+'
        r'"(?P<method>\w+)\s+(?P<url>[^\s]+)\s+HTTP/[\d\.]+"\s+'
        r'(?P<status>\d+)\s+'
        r'(?P<size>\d+|-)\s+'
        r'(?P<response_time>[\d\.]+)'
    )
    
    # Exception patterns
    EXCEPTION = re.compile(
        r'(?P<exception_type>[\w\.]+Exception|[\w\.]+Error):\s*(?P<message>.+)'
    )
    
    # Stack trace line
    STACK_TRACE = re.compile(
        r'^\s+at\s+(?P<class>[\w\.$]+)\.(?P<method>[\w<>]+)\((?P<file>[\w\.]+):(?P<line>\d+)\)'
    )
    
    # Performance metrics: "Operation completed in 123ms"
    PERFORMANCE = re.compile(
        r'(?P<operation>[\w\s]+)\s+(?:completed|took|elapsed|duration)\s+(?:in\s+)?(?P<time>[\d\.]+)\s*(?P<unit>ms|milliseconds|s|seconds)',
        re.IGNORECASE
    )
    
    # SQL query
    SQL_QUERY = re.compile(
        r'(SELECT|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER)\s+.+',
        re.IGNORECASE
    )
    FLEXIBLE_ERROR = re.compile(
        r'(?:'
        r'^\s*\[?(ERROR|FATAL|CRITICAL)\]?[\s:]|'      # [ERROR] or ERROR: or ERROR
        r'^\s*\d{4}-\d{2}-\d{2}.*?(ERROR|FATAL|CRITICAL)|'  # Timestamped errors
        r'\bLevel\s*[:=]\s*(ERROR|FATAL|CRITICAL)\b|'   # Level: ERROR format
        r'^\s*(ERROR|FATAL|CRITICAL)\s*[:\-\|]|'        # ERROR - message or ERROR | message
        r'\b(ERROR|FATAL|CRITICAL)\b.*?\bat\s+[\w\.]+\.[\w<>]+\(|'  # Stack traces
        r'Exception\s*:|Error\s*:'                       # Exception: or Error:
        r')',
        re.IGNORECASE | re.MULTILINE
    )
    
    # Flexible WARNING pattern - matches multiple formats
    FLEXIBLE_WARNING = re.compile(
        r'(?:'
        r'^\s*\[?WARN(ING)?\]?[\s:]|'                   # [WARN] or WARN: or WARNING:
        r'^\s*\d{4}-\d{2}-\d{2}.*?WARN(ING)?|'         # Timestamped warnings
        r'\bLevel\s*[:=]\s*WARN(ING)?\b|'              # Level: WARN format
        r'^\s*WARN(ING)?\s*[:\-\|]'                    # WARN - message
        r')',
        re.IGNORECASE | re.MULTILINE
    )
    
    # Simple level detection (fallback)
    SIMPLE_LEVEL = re.compile(
        r'\b(TRACE|DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL)\b',
        re.IGNORECASE
    )


# ========================================================================
# LOG PARSER
# ========================================================================

class LogParser:
    """Parse various log formats"""
    
    def __init__(self):
        self.patterns = LogPatterns()
        self.timestamp_formats = [
            '%Y-%m-%d %H:%M:%S.%f',
            '%Y-%m-%d %H:%M:%S,%f',
            '%d/%b/%Y:%H:%M:%S %z',
            '%Y-%m-%d %H:%M:%S',
        ]
    
    def detect_format(self, line: str) -> LogFormat:
        """Detect log format from a line"""
        if self.patterns.SPRING_BOOT.match(line):
            return LogFormat.SPRING_BOOT
        elif self.patterns.LOG4J.match(line):
            return LogFormat.LOG4J
        elif self.patterns.JAVA_STANDARD.match(line):
            return LogFormat.JAVA_STANDARD
        elif self.patterns.APACHE_ACCESS.match(line):
            return LogFormat.APACHE_ACCESS
        elif self.patterns.TOMCAT_ACCESS.match(line):
            return LogFormat.TOMCAT_ACCESS
        else:
            return LogFormat.CUSTOM
    
    def parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """Parse timestamp from various formats"""
        for fmt in self.timestamp_formats:
            try:
                return datetime.strptime(timestamp_str.strip(), fmt)
            except ValueError:
                continue
        return None
    
    def parse_line(self, line: str, line_number: int, file_path: str) -> Optional[LogEntry]:
        """Parse a single log line"""
        line = line.strip()
        if not line:
            return None
        
        # ✅ FIRST: Try structured log patterns (existing code)
        for pattern_type in [LogFormat.SPRING_BOOT, LogFormat.LOG4J, LogFormat.JAVA_STANDARD]:
            pattern = getattr(self.patterns, pattern_type.name)
            match = pattern.match(line)
            
            if match:
                data = match.groupdict()
                
                entry = LogEntry(
                    timestamp=self.parse_timestamp(data.get('timestamp', '')),
                    level=data.get('level'),
                    logger=data.get('logger'),
                    thread=data.get('thread'),
                    message=data.get('message', ''),
                    line_number=line_number,
                    raw_line=line,
                    file_path=file_path,
                    log_format=pattern_type.value
                )
                
                # Check for exception
                exception_match = self.patterns.EXCEPTION.search(entry.message)
                if exception_match:
                    entry.exception_type = exception_match.group('exception_type')
                    entry.exception_message = exception_match.group('message')
                
                return entry
        
        # Try access log patterns (existing code remains same)
        for pattern_type in [LogFormat.TOMCAT_ACCESS, LogFormat.APACHE_ACCESS]:
            pattern = getattr(self.patterns, pattern_type.name)
            match = pattern.match(line)
            
            if match:
                data = match.groupdict()
                
                entry = LogEntry(
                    timestamp=self.parse_timestamp(data.get('timestamp', '')),
                    ip_address=data.get('ip'),
                    method=data.get('method'),
                    url=data.get('url'),
                    status_code=int(data.get('status', 0)),
                    user_agent=data.get('user_agent'),
                    referer=data.get('referer'),
                    message=f"{data.get('method')} {data.get('url')}",
                    line_number=line_number,
                    raw_line=line,
                    file_path=file_path,
                    log_format=pattern_type.value
                )
                
                if 'response_time' in data and data['response_time']:
                    try:
                        entry.response_time = float(data['response_time'])
                    except ValueError:
                        pass
                
                return entry
        
        # ✅ NEW: Try flexible error/warning detection
        level = None
        
        # Check for ERROR
        if self.patterns.FLEXIBLE_ERROR.search(line):
            level = 'ERROR'
        # Check for WARNING
        elif self.patterns.FLEXIBLE_WARNING.search(line):
            level = 'WARN'
        # Fallback: simple level detection
        else:
            level_match = self.patterns.SIMPLE_LEVEL.search(line)
            if level_match:
                level = level_match.group(1).upper()
                if level == 'WARNING':
                    level = 'WARN'
        
        # Check for stack trace (existing code)
        stack_match = self.patterns.STACK_TRACE.match(line)
        if stack_match:
            return LogEntry(
                message=line,
                line_number=line_number,
                raw_line=line,
                file_path=file_path,
                log_format=LogFormat.CUSTOM.value
            )
        
        # ✅ Return entry with detected level
        entry = LogEntry(
            level=level,  # ✅ Now includes detected level!
            message=line,
            line_number=line_number,
            raw_line=line,
            file_path=file_path,
            log_format=LogFormat.CUSTOM.value
        )
        
        # Check for exception in message
        exception_match = self.patterns.EXCEPTION.search(line)
        if exception_match:
            entry.exception_type = exception_match.group('exception_type')
            entry.exception_message = exception_match.group('message')
        
        return entry
    
    def parse_file(self, file_path: str) -> List[LogEntry]:
        """Parse entire log file"""
        entries = []
        current_entry = None
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line_num, line in enumerate(f, 1):
                    entry = self.parse_line(line, line_num, file_path)
                    
                    if entry:
                        # Check if this is a stack trace line
                        if self.patterns.STACK_TRACE.match(line):
                            # Add to previous entry's stack trace
                            if current_entry:
                                current_entry.stack_trace.append(line.strip())
                        else:
                            # New log entry
                            if current_entry:
                                entries.append(current_entry)
                            current_entry = entry
                
                # Add last entry
                if current_entry:
                    entries.append(current_entry)
        
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}")
        
        return entries


# ========================================================================
# LOG ANALYZER
# ========================================================================

class LogAnalyzer:
    """Analyze parsed logs"""
    
    def __init__(self):
        self.parser = LogParser()
    
    def analyze_file(self, file_path: str) -> LogAnalysis:
        """Analyze a log file"""
        logger.info(f"Analyzing log file: {file_path}")
        
        # Parse all entries
        entries = self.parser.parse_file(file_path)
        
        if not entries:
            logger.warning(f"No log entries found in {file_path}")
            return LogAnalysis(
                file_path=file_path,
                total_lines=0,
                log_format=LogFormat.CUSTOM.value
            )
        
        # Initialize analysis
        analysis = LogAnalysis(
            file_path=file_path,
            total_lines=len(entries),
            log_format=entries[0].log_format
        )
        
        # Collect data
        log_levels = Counter()
        error_messages = defaultdict(list)
        exception_types = Counter()
        performance_data = defaultdict(list)
        url_counts = Counter()
        status_counts = Counter()
        ip_counts = Counter()
        
        timestamps = []
        
        for entry in entries:
            # Timestamp tracking
            if entry.timestamp:
                timestamps.append(entry.timestamp)
            
            # Log levels
            if entry.level:
                log_levels[entry.level] += 1
                analysis.unique_loggers.add(entry.logger or 'unknown')
                analysis.unique_threads.add(entry.thread or 'unknown')
            
            # Errors
            if entry.level in ['ERROR', 'FATAL']:
                analysis.error_count += 1
                if entry.exception_type:
                    exception_types[entry.exception_type] += 1
                    error_messages[entry.exception_type].append(entry.exception_message or '')
            
            if entry.level == 'WARN':
                analysis.warning_count += 1
            
            # Performance metrics
            perf_match = self.parser.patterns.PERFORMANCE.search(entry.message)
            if perf_match:
                operation = perf_match.group('operation').strip()
                time_value = float(perf_match.group('time'))
                unit = perf_match.group('unit').lower()
                
                # Convert to milliseconds
                if 's' in unit and 'ms' not in unit:
                    time_value *= 1000
                
                performance_data[operation].append(time_value)
            
            # Access log specific
            if entry.url:
                url_counts[entry.url] += 1
            if entry.status_code:
                status_counts[entry.status_code] += 1
            if entry.ip_address:
                ip_counts[entry.ip_address] += 1
            if entry.response_time:
                performance_data[f"{entry.method} {entry.url}"].append(entry.response_time * 1000)
        
        # Process results
        analysis.log_levels = dict(log_levels)
        
        # Timeframe
        if timestamps:
            timestamps.sort()
            analysis.start_time = timestamps[0]
            analysis.end_time = timestamps[-1]
            analysis.duration_seconds = (timestamps[-1] - timestamps[0]).total_seconds()
        
        # Error patterns
        for exc_type, count in exception_types.most_common():
            pattern = ErrorPattern(
                exception_type=exc_type,
                count=count,
                sample_messages=error_messages[exc_type][:5]
            )
            analysis.error_patterns.append(pattern)
        
        # Performance metrics
        for operation, times in performance_data.items():
            if len(times) > 0:
                times_sorted = sorted(times)
                metric = PerformanceMetric(
                    operation=operation,
                    avg_time=sum(times) / len(times),
                    min_time=min(times),
                    max_time=max(times),
                    count=len(times),
                    percentile_95=times_sorted[int(len(times) * 0.95)] if len(times) > 1 else times[0],
                    percentile_99=times_sorted[int(len(times) * 0.99)] if len(times) > 1 else times[0]
                )
                analysis.performance_metrics.append(metric)
                
                # Detect slow operations (> 1 second)
                if metric.avg_time > 1000:
                    analysis.slow_operations.append({
                        'operation': operation,
                        'avg_time_ms': metric.avg_time,
                        'max_time_ms': metric.max_time,
                        'count': metric.count
                    })
        
        # Access log specific
        analysis.top_urls = url_counts.most_common(10)
        analysis.status_codes = dict(status_counts)
        analysis.top_ips = ip_counts.most_common(10)
        
        # Detect anomalies
        analysis.anomalies = self._detect_anomalies(entries)
        
        return analysis
    
    def _detect_anomalies(self, entries: List[LogEntry]) -> List[Dict[str, Any]]:
        """Detect anomalies in logs"""
        anomalies = []
        
        # Error spike detection
        error_counts_per_minute = defaultdict(int)
        for entry in entries:
            if entry.level in ['ERROR', 'FATAL'] and entry.timestamp:
                minute_key = entry.timestamp.strftime('%Y-%m-%d %H:%M')
                error_counts_per_minute[minute_key] += 1
        
        if error_counts_per_minute:
            avg_errors = sum(error_counts_per_minute.values()) / len(error_counts_per_minute)
            for minute, count in error_counts_per_minute.items():
                if count > avg_errors * 3:  # 3x average
                    anomalies.append({
                        'type': 'error_spike',
                        'timestamp': minute,
                        'count': count,
                        'average': avg_errors,
                        'severity': 'high'
                    })
        
        # Repeated errors
        error_sequences = []
        for i in range(len(entries) - 5):
            if all(e.level == 'ERROR' for e in entries[i:i+5]):
                anomalies.append({
                    'type': 'repeated_errors',
                    'start_line': entries[i].line_number,
                    'count': 5,
                    'severity': 'medium'
                })
        
        return anomalies
    
    def analyze_directory(self, directory: str, pattern: str = "*.log") -> List[LogAnalysis]:
        """Analyze all log files in a directory"""
        results = []
        
        for log_file in Path(directory).glob(pattern):
            if log_file.is_file():
                analysis = self.analyze_file(str(log_file))
                results.append(analysis)
        
        return results


# ========================================================================
# REPORT GENERATOR
# ========================================================================

def print_analysis_report(analysis: LogAnalysis):
    """Print formatted analysis report"""
    
    print("\n" + "="*80)
    print("LOG ANALYSIS REPORT")
    print("="*80)
    
    print(f"\n📁 File: {analysis.file_path}")
    print(f"📊 Total Lines: {analysis.total_lines:,}")
    print(f"🔧 Format: {analysis.log_format}")
    
    if analysis.start_time and analysis.end_time:
        print(f"\n⏰ Timeframe:")
        print(f"   Start: {analysis.start_time}")
        print(f"   End: {analysis.end_time}")
        print(f"   Duration: {analysis.duration_seconds/3600:.2f} hours")
    
    if analysis.log_levels:
        print(f"\n📈 Log Levels:")
        for level, count in sorted(analysis.log_levels.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / analysis.total_lines) * 100
            print(f"   {level}: {count:,} ({percentage:.1f}%)")
    
    if analysis.error_count > 0:
        print(f"\n❌ Errors: {analysis.error_count:,}")
        print(f"⚠️  Warnings: {analysis.warning_count:,}")
        
        if analysis.error_patterns:
            print(f"\n🔍 Top Error Patterns:")
            for i, pattern in enumerate(analysis.error_patterns[:5], 1):
                print(f"   {i}. {pattern.exception_type}: {pattern.count} occurrences")
                if pattern.sample_messages:
                    print(f"      Sample: {pattern.sample_messages[0][:80]}")
    
    if analysis.performance_metrics:
        print(f"\n⚡ Performance Metrics:")
        for metric in sorted(analysis.performance_metrics, key=lambda x: x.avg_time, reverse=True)[:5]:
            print(f"   {metric.operation}:")
            print(f"      Avg: {metric.avg_time:.2f}ms | Max: {metric.max_time:.2f}ms | Count: {metric.count}")
    
    if analysis.slow_operations:
        print(f"\n🐌 Slow Operations (>1s):")
        for op in analysis.slow_operations[:5]:
            print(f"   {op['operation']}: {op['avg_time_ms']:.2f}ms average")
    
    if analysis.top_urls:
        print(f"\n🌐 Top URLs:")
        for url, count in analysis.top_urls[:10]:
            print(f"   {url}: {count} requests")
    
    if analysis.status_codes:
        print(f"\n📊 HTTP Status Codes:")
        for code in sorted(analysis.status_codes.keys()):
            count = analysis.status_codes[code]
            print(f"   {code}: {count}")
    
    if analysis.anomalies:
        print(f"\n🚨 Anomalies Detected: {len(analysis.anomalies)}")
        for anomaly in analysis.anomalies[:5]:
            print(f"   {anomaly['type']}: {anomaly.get('count', 'N/A')} ({anomaly.get('severity', 'unknown')})")
    
    print("\n" + "="*80)


# ========================================================================
# MAIN
# ========================================================================

if __name__ == "__main__":
    print("""
╔═══════════════════════════════════════════════════════════════════════╗
║                                                                       ║
║              UNIFIED LOG PARSER v1.0                                  ║
║                                                                       ║
╚═══════════════════════════════════════════════════════════════════════╝

Features:
  ✓ Multiple log formats (Java, Spring Boot, Log4j, Logback)
  ✓ Access logs (Apache, Nginx, Tomcat)
  ✓ Error/Exception extraction
  ✓ Performance metrics
  ✓ Anomaly detection
  ✓ Stack trace parsing

Usage:
  analyzer = LogAnalyzer()
  analysis = analyzer.analyze_file('application.log')
  print_analysis_report(analysis)
    """)
    
    import sys
    
    if len(sys.argv) > 1:
        log_file = sys.argv[1]
        
        if os.path.exists(log_file):
            analyzer = LogAnalyzer()
            
            if os.path.isfile(log_file):
                analysis = analyzer.analyze_file(log_file)
                print_analysis_report(analysis)
            elif os.path.isdir(log_file):
                analyses = analyzer.analyze_directory(log_file)
                for analysis in analyses:
                    print_analysis_report(analysis)
        else:
            print(f"Error: {log_file} not found")
    else:
        print("\nUsage: python log_parser.py <log_file_or_directory>")