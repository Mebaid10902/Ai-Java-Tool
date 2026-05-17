"""
Enhanced LangGraph Service v4.0 - Production Ready
Async service layer for multi-agent orchestration

Version: 4.0.0
Author: Enterprise AI Team
License: MIT

CHANGELOG v4.0:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ FIXED: Thread-safety with async locks
✅ FIXED: Atomic stat counters
✅ FIXED: Cache hit/miss tracking
✅ FIXED: Error handling (propagate or use Result type)
✅ FIXED: Input validation on all public methods
✅ ADDED: Timeout handling for all async operations
✅ ADDED: Better cache key generation (SHA256)
✅ ADDED: Complete type hints
✅ ADDED: Proper error types and custom exceptions
✅ IMPROVED: Logging with better levels
✅ REMOVED: Fake streaming implementation
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Features:
- Full async/await support with proper concurrency
- Thread-safe caching with TTL
- Batch processing with error isolation
- Performance monitoring with atomic counters
- Comprehensive error handling
- Input validation and sanitization
- Timeout protection
- Production-grade logging
"""

import logging
import asyncio
from functools import wraps
from typing import Dict, Any, List, Optional, Tuple, Union
from datetime import datetime, timedelta
from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
import hashlib
import json

# Import the copilot service
from copilot_service_v3 import (
    run_copilot,
    run_copilot_detailed,
    analyze_error_from_log,
    investigate_performance_issue,
    check_system_health
)

logger = logging.getLogger("LangGraphService")
logging.basicConfig(level=logging.INFO)


# =========================================================
# CONSTANTS
# =========================================================

MAX_QUESTION_LENGTH = 10000
MAX_SUMMARY_LENGTH = 500
SUMMARY_TRUNCATION_SUFFIX = "..."
DEFAULT_TIMEOUT_SECONDS = 60.0
DEFAULT_CACHE_TTL_SECONDS = 3600  # 1 hour
DEFAULT_SUMMARY_CACHE_TTL_SECONDS = 1800  # 30 minutes
DEFAULT_CACHE_SIZE = 512
DEFAULT_SUMMARY_CACHE_SIZE = 256


# =========================================================
# CUSTOM EXCEPTIONS
# =========================================================

class LangGraphServiceError(Exception):
    """Base exception for LangGraph service"""
    pass


class InvalidQuestionError(LangGraphServiceError):
    """Invalid question input"""
    pass


class QuestionTimeoutError(LangGraphServiceError):
    """Question processing timed out"""
    pass


class CacheError(LangGraphServiceError):
    """Cache operation failed"""
    pass


# =========================================================
# RESULT TYPE
# =========================================================

@dataclass
class Result:
    """Result wrapper for safe error handling"""
    success: bool
    data: Any = None
    error: Optional[str] = None
    error_type: Optional[str] = None
    
    @classmethod
    def ok(cls, data: Any) -> 'Result':
        """Create success result"""
        return cls(success=True, data=data)
    
    @classmethod
    def fail(cls, error: str, error_type: str = "UnknownError") -> 'Result':
        """Create failure result"""
        return cls(success=False, error=error, error_type=error_type)
    
    def unwrap(self) -> Any:
        """Get data or raise exception"""
        if not self.success:
            raise LangGraphServiceError(f"{self.error_type}: {self.error}")
        return self.data


# =========================================================
# THREAD-SAFE TTL CACHE
# =========================================================

class TTLCache:
    """
    Thread-safe Time-To-Live cache for async functions.
    
    Features:
    - Async locks for thread-safety
    - LRU eviction policy
    - Automatic expiration
    - Safe key generation
    """
    
    def __init__(self, maxsize: int = DEFAULT_CACHE_SIZE, ttl_seconds: int = DEFAULT_CACHE_TTL_SECONDS):
        self.cache: OrderedDict = OrderedDict()
        self.maxsize = maxsize
        self.ttl_seconds = ttl_seconds
        self._lock = asyncio.Lock()  # ✅ Thread-safety
        
        logger.info(f"[TTLCache] Initialized with maxsize={maxsize}, ttl={ttl_seconds}s")
    
    def _generate_key(self, func_name: str, *args, **kwargs) -> str:
        """
        Generate cache key with namespace and safe serialization.
        
        Args:
            func_name: Function name for namespace
            *args: Positional arguments
            **kwargs: Keyword arguments
        
        Returns:
            SHA256 hash of serialized key
        """
        try:
            # ✅ Safe serialization - convert non-serializable to string
            safe_args = [
                str(a) if not isinstance(a, (str, int, float, bool, type(None))) else a 
                for a in args
            ]
            
            safe_kwargs = {
                k: str(v) if not isinstance(v, (str, int, float, bool, type(None))) else v 
                for k, v in kwargs.items()
            }
            
            key_data = json.dumps({
                'func': func_name,
                'args': safe_args,
                'kwargs': safe_kwargs
            }, sort_keys=True, default=str)
            
            # ✅ SHA256 instead of MD5 (fewer collisions)
            return hashlib.sha256(key_data.encode()).hexdigest()
            
        except Exception as e:
            logger.warning(f"[TTLCache] Key generation failed: {e}, using fallback")
            # ✅ Fallback to object ID
            return f"{func_name}_{id(args)}_{id(kwargs)}"
    
    async def get(self, func_name: str, *args, **kwargs) -> Optional[Any]:
        """
        Get cached value if not expired (thread-safe).
        
        Args:
            func_name: Function name
            *args: Positional arguments
            **kwargs: Keyword arguments
        
        Returns:
            Cached value or None
        """
        key = self._generate_key(func_name, *args, **kwargs)
        
        async with self._lock:  # ✅ Thread-safe access
            if key in self.cache:
                value, timestamp = self.cache[key]
                age = (datetime.now() - timestamp).total_seconds()
                
                if age < self.ttl_seconds:
                    # Move to end (LRU)
                    self.cache.move_to_end(key)
                    logger.debug(f"[TTLCache] HIT for {func_name} (age: {age:.1f}s)")
                    return value
                else:
                    # Expired
                    del self.cache[key]
                    logger.debug(f"[TTLCache] EXPIRED for {func_name}")
            
            logger.debug(f"[TTLCache] MISS for {func_name}")
            return None
    
    async def set(self, value: Any, func_name: str, *args, **kwargs) -> None:
        """
        Set cached value with timestamp (thread-safe).
        
        Args:
            value: Value to cache
            func_name: Function name
            *args: Positional arguments
            **kwargs: Keyword arguments
        """
        key = self._generate_key(func_name, *args, **kwargs)
        
        async with self._lock:  # ✅ Thread-safe access
            # Remove oldest if at capacity
            if len(self.cache) >= self.maxsize:
                oldest_key, _ = self.cache.popitem(last=False)
                logger.debug(f"[TTLCache] Evicted oldest entry")
            
            self.cache[key] = (value, datetime.now())
            logger.debug(f"[TTLCache] SET for {func_name}")
    
    async def clear(self) -> None:
        """Clear all cached values (thread-safe)"""
        async with self._lock:
            self.cache.clear()
            logger.info("[TTLCache] Cache cleared")
    
    async def size(self) -> int:
        """Get current cache size"""
        async with self._lock:
            return len(self.cache)


# =========================================================
# CACHE DECORATOR
# =========================================================

def async_cached(cache_instance: TTLCache, service_instance: Optional['LangGraphService'] = None):
    """
    Decorator for caching async function results with stats tracking.
    
    Args:
        cache_instance: Cache instance to use
        service_instance: Optional service for stats tracking
    
    Returns:
        Decorated function
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Try to get from cache
            func_name = func.__name__
            cached_result = await cache_instance.get(func_name, *args, **kwargs)
            
            if cached_result is not None:
                # ✅ Track cache hit
                if service_instance:
                    await service_instance._increment_stat("cache_hits")
                return cached_result
            
            # ✅ Track cache miss
            if service_instance:
                await service_instance._increment_stat("cache_misses")
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Cache result
            await cache_instance.set(result, func_name, *args, **kwargs)
            
            return result
        
        return wrapper
    return decorator


# =========================================================
# LANGGRAPH SERVICE
# =========================================================

class LangGraphService:
    """
    Production-ready async service layer for multi-agent orchestration.
    
    Features:
    - Thread-safe async execution
    - Smart caching with TTL
    - Batch processing with error isolation
    - Performance monitoring with atomic counters
    - Comprehensive error handling
    - Input validation
    - Timeout protection
    
    Example:
        service = LangGraphService(default_project="my_project")
        answer = await service.ask_question_async("What is the architecture?")
    """
    
    def __init__(self, default_project: str = "default"):
        """
        Initialize LangGraph service.
        
        Args:
            default_project: Default project identifier
        """
        self.default_project = default_project
        
        # ✅ Thread-safe stats
        self._stats_lock = asyncio.Lock()
        self.execution_stats = {
            "total_requests": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "errors": 0,
            "timeouts": 0,
            "avg_execution_time": 0.0
        }
        
        # ✅ Separate caches for different use cases
        self.answer_cache = TTLCache(
            maxsize=DEFAULT_CACHE_SIZE, 
            ttl_seconds=DEFAULT_CACHE_TTL_SECONDS
        )
        self.summary_cache = TTLCache(
            maxsize=DEFAULT_SUMMARY_CACHE_SIZE, 
            ttl_seconds=DEFAULT_SUMMARY_CACHE_TTL_SECONDS
        )
        
        logger.info(f"[LangGraphService v4.0] Initialized with project='{default_project}'")
    
    # ========================================
    # INTERNAL UTILITIES
    # ========================================
    
    async def _increment_stat(self, stat_name: str, value: int = 1) -> None:
        """
        Thread-safe stat increment.
        
        Args:
            stat_name: Name of the stat to increment
            value: Amount to increment by
        """
        async with self._stats_lock:
            self.execution_stats[stat_name] += value
    
    async def _update_avg_time(self, execution_time: float) -> None:
        """
        Update average execution time (thread-safe).
        
        Args:
            execution_time: Execution time in seconds
        """
        async with self._stats_lock:
            current_avg = self.execution_stats["avg_execution_time"]
            total_requests = self.execution_stats["total_requests"]
            
            if total_requests > 0:
                # Running average
                new_avg = ((current_avg * (total_requests - 1)) + execution_time) / total_requests
                self.execution_stats["avg_execution_time"] = new_avg
    
    @staticmethod
    def _validate_question(question: str) -> str:
        """
        Validate and sanitize question input.
        
        Args:
            question: Raw question string
        
        Returns:
            Sanitized question
        
        Raises:
            InvalidQuestionError: If question is invalid
        """
        if not question or not isinstance(question, str):
            raise InvalidQuestionError("Question must be a non-empty string")
        
        question = question.strip()
        
        if not question:
            raise InvalidQuestionError("Question cannot be empty or whitespace")
        
        if len(question) > MAX_QUESTION_LENGTH:
            raise InvalidQuestionError(
                f"Question too long (max {MAX_QUESTION_LENGTH} characters, got {len(question)})"
            )
        
        return question
    
    @staticmethod
    def _extract_summary(answer: str) -> str:
        """
        Extract summary from full answer.
        
        Args:
            answer: Full answer text
        
        Returns:
            First paragraph or truncated summary
        """
        if not answer:
            return ""
        
        # Try to get first paragraph
        paragraphs = answer.split("\n\n")
        summary = paragraphs[0] if paragraphs else answer
        
        # Truncate if too long
        if len(summary) > MAX_SUMMARY_LENGTH:
            summary = summary[:(MAX_SUMMARY_LENGTH - len(SUMMARY_TRUNCATION_SUFFIX))] + SUMMARY_TRUNCATION_SUFFIX
        
        return summary
    
    # ========================================
    # ASYNC QUESTION PROCESSING
    # ========================================
    
    async def ask_question_async(
        self, 
        question: str, 
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> str:
        """
        Execute question via enterprise Copilot workflow.
        
        Args:
            question: User's question
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            Generated answer as string
        
        Raises:
            InvalidQuestionError: If question is invalid
            QuestionTimeoutError: If processing exceeds timeout
            LangGraphServiceError: For other errors
        """
        # ✅ Validate input
        question = self._validate_question(question)
        project = project or self.default_project
        
        start_time = datetime.now()
        
        # ✅ Increment request counter (atomic)
        await self._increment_stat("total_requests")
        
        try:
            # ✅ Run with timeout protection
            result = await asyncio.wait_for(
                run_copilot(question, project),
                timeout=timeout
            )
            
            # Update stats
            execution_time = (datetime.now() - start_time).total_seconds()
            await self._update_avg_time(execution_time)
            
            logger.info(
                f"[LangGraphService] Question processed in {execution_time:.2f}s "
                f"(project={project})"
            )
            
            return result
        
        except asyncio.TimeoutError:
            await self._increment_stat("timeouts")
            await self._increment_stat("errors")
            logger.error(
                f"[LangGraphService] Question timed out after {timeout}s "
                f"(project={project}, question={question[:50]}...)"
            )
            raise QuestionTimeoutError(
                f"Question processing exceeded {timeout}s timeout"
            )
        
        except Exception as e:
            await self._increment_stat("errors")
            logger.error(
                f"[LangGraphService] Error executing question: {e}",
                exc_info=True,
                extra={"project": project, "question": question[:100]}
            )
            raise LangGraphServiceError(f"Failed to process question: {str(e)}") from e
    
    async def ask_question_safe(
        self,
        question: str,
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> Result:
        """
        Execute question with Result wrapper (never throws).
        
        Args:
            question: User's question
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            Result object with success/failure
        """
        try:
            answer = await self.ask_question_async(question, project, timeout)
            return Result.ok(answer)
        
        except InvalidQuestionError as e:
            return Result.fail(str(e), "InvalidQuestionError")
        
        except QuestionTimeoutError as e:
            return Result.fail(str(e), "QuestionTimeoutError")
        
        except Exception as e:
            return Result.fail(str(e), type(e).__name__)
    
    async def ask_question_cached(
        self,
        question: str,
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> str:
        """
        Execute question with caching (1 hour TTL).
        
        Args:
            question: User's question
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            Generated answer (potentially from cache)
        
        Raises:
            InvalidQuestionError: If question is invalid
            QuestionTimeoutError: If processing exceeds timeout
            LangGraphServiceError: For other errors
        """
        # ✅ Validate input
        question = self._validate_question(question)
        project = project or self.default_project
        
        # Check cache
        cached = await self.answer_cache.get("ask_question_cached", question, project)
        
        if cached is not None:
            await self._increment_stat("cache_hits")
            logger.info(f"[LangGraphService] Cache HIT for question")
            return cached
        
        # Cache miss
        await self._increment_stat("cache_misses")
        logger.info(f"[LangGraphService] Cache MISS for question")
        
        # Execute
        result = await self.ask_question_async(question, project, timeout)
        
        # Cache result
        await self.answer_cache.set(result, "ask_question_cached", question, project)
        
        return result
    
    async def ask_question_detailed(
        self,
        question: str,
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> Dict[str, Any]:
        """
        Execute question and return detailed results including all analysis steps.
        
        Args:
            question: User's question
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            Complete state dictionary with all intermediate results
        
        Raises:
            InvalidQuestionError: If question is invalid
            QuestionTimeoutError: If processing exceeds timeout
            LangGraphServiceError: For other errors
        """
        # ✅ Validate input
        question = self._validate_question(question)
        project = project or self.default_project
        
        start_time = datetime.now()
        
        await self._increment_stat("total_requests")
        
        try:
            result = await asyncio.wait_for(
                run_copilot_detailed(question, project),
                timeout=timeout
            )
            
            execution_time = (datetime.now() - start_time).total_seconds()
            await self._update_avg_time(execution_time)
            
            logger.info(
                f"[LangGraphService] Detailed question processed in {execution_time:.2f}s"
            )
            
            return result
        
        except asyncio.TimeoutError:
            await self._increment_stat("timeouts")
            await self._increment_stat("errors")
            raise QuestionTimeoutError(
                f"Detailed question processing exceeded {timeout}s timeout"
            )
        
        except Exception as e:
            await self._increment_stat("errors")
            logger.error(
                f"[LangGraphService] Error in detailed execution: {e}",
                exc_info=True
            )
            raise LangGraphServiceError(f"Failed to process detailed question: {str(e)}") from e
    
    # ========================================
    # SUMMARY EXTRACTION
    # ========================================
    
    async def get_summary_async(
        self,
        question: str,
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> str:
        """
        Get brief summary (first paragraph) of the answer.
        
        Args:
            question: User's question
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            First paragraph of the answer
        
        Raises:
            InvalidQuestionError: If question is invalid
            QuestionTimeoutError: If processing exceeds timeout
            LangGraphServiceError: For other errors
        """
        full_answer = await self.ask_question_async(question, project, timeout)
        return self._extract_summary(full_answer)
    
    async def get_summary_cached(
        self,
        question: str,
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> str:
        """
        Get cached summary (30 minute TTL).
        
        Args:
            question: User's question
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            First paragraph (potentially from cache)
        
        Raises:
            InvalidQuestionError: If question is invalid
            QuestionTimeoutError: If processing exceeds timeout
            LangGraphServiceError: For other errors
        """
        question = self._validate_question(question)
        project = project or self.default_project
        
        # Check cache
        cached = await self.summary_cache.get("get_summary_cached", question, project)
        
        if cached is not None:
            await self._increment_stat("cache_hits")
            return cached
        
        # Cache miss
        await self._increment_stat("cache_misses")
        
        # Get full answer (potentially cached)
        full_answer = await self.ask_question_cached(question, project, timeout)
        summary = self._extract_summary(full_answer)
        
        # Cache summary
        await self.summary_cache.set(summary, "get_summary_cached", question, project)
        
        return summary
    
    # ========================================
    # BATCH PROCESSING
    # ========================================
    
    async def ask_questions_batch(
        self, 
        questions: List[str], 
        project: Optional[str] = None,
        use_cache: bool = True,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        fail_fast: bool = False
    ) -> List[Union[str, Result]]:
        """
        Process multiple questions in parallel with error isolation.
        
        Args:
            questions: List of questions
            project: Project identifier (optional)
            use_cache: Whether to use cached results
            timeout: Timeout per question in seconds
            fail_fast: If True, stop on first error; if False, return Results
        
        Returns:
            List of answers or Results in same order as questions
        
        Raises:
            InvalidQuestionError: If any question is invalid and fail_fast=True
        """
        if not questions or not isinstance(questions, list):
            raise InvalidQuestionError("Questions must be a non-empty list")
        
        project = project or self.default_project
        
        # ✅ Validate all questions first
        validated_questions = []
        for i, q in enumerate(questions):
            try:
                validated_questions.append(self._validate_question(q))
            except InvalidQuestionError as e:
                if fail_fast:
                    raise InvalidQuestionError(f"Question {i} is invalid: {e}")
                else:
                    validated_questions.append(None)  # Mark as invalid
        
        # Choose method
        if use_cache:
            async def process_question(q):
                if q is None:
                    return Result.fail("Invalid question", "InvalidQuestionError")
                return await self.ask_question_cached(q, project, timeout)
        else:
            async def process_question(q):
                if q is None:
                    return Result.fail("Invalid question", "InvalidQuestionError")
                return await self.ask_question_async(q, project, timeout)
        
        # ✅ Process in parallel with error isolation
        if fail_fast:
            # Let exceptions propagate
            tasks = [process_question(q) for q in validated_questions]
            results = await asyncio.gather(*tasks)
        else:
            # Convert exceptions to Results
            tasks = [process_question(q) for q in validated_questions]
            results_raw = await asyncio.gather(*tasks, return_exceptions=True)
            
            results = []
            for i, result in enumerate(results_raw):
                if isinstance(result, Exception):
                    logger.error(f"Error processing question {i}: {result}")
                    results.append(Result.fail(str(result), type(result).__name__))
                else:
                    results.append(result)
        
        logger.info(
            f"[LangGraphService] Processed {len(questions)} questions in batch "
            f"(cache={use_cache}, fail_fast={fail_fast})"
        )
        
        return results
    
    # ========================================
    # SPECIALIZED FUNCTIONS
    # ========================================
    
    async def analyze_error(
        self,
        log_message: str,
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> Dict[str, Any]:
        """
        Analyze error from log message.
        
        Args:
            log_message: Error log message
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            Detailed error analysis
        
        Raises:
            LangGraphServiceError: If analysis fails
        """
        if not log_message or not isinstance(log_message, str):
            raise InvalidQuestionError("Log message must be a non-empty string")
        
        project = project or self.default_project
        
        try:
            result = await asyncio.wait_for(
                analyze_error_from_log(log_message, project),
                timeout=timeout
            )
            return result
        
        except asyncio.TimeoutError:
            raise QuestionTimeoutError(f"Error analysis exceeded {timeout}s timeout")
        
        except Exception as e:
            logger.error(f"[LangGraphService] Error analysis failed: {e}", exc_info=True)
            raise LangGraphServiceError(f"Failed to analyze error: {str(e)}") from e
    
    async def investigate_performance(
        self,
        description: str,
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> Dict[str, Any]:
        """
        Investigate performance issue.
        
        Args:
            description: Performance issue description
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            Performance analysis
        
        Raises:
            LangGraphServiceError: If investigation fails
        """
        if not description or not isinstance(description, str):
            raise InvalidQuestionError("Description must be a non-empty string")
        
        project = project or self.default_project
        
        try:
            result = await asyncio.wait_for(
                investigate_performance_issue(description, project),
                timeout=timeout
            )
            return result
        
        except asyncio.TimeoutError:
            raise QuestionTimeoutError(f"Performance investigation exceeded {timeout}s timeout")
        
        except Exception as e:
            logger.error(f"[LangGraphService] Performance investigation failed: {e}", exc_info=True)
            raise LangGraphServiceError(f"Failed to investigate performance: {str(e)}") from e
    
    async def health_check(
        self,
        project: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> Dict[str, Any]:
        """
        Run system health check.
        
        Args:
            project: Project identifier (optional)
            timeout: Timeout in seconds
        
        Returns:
            System health report
        
        Raises:
            LangGraphServiceError: If health check fails
        """
        project = project or self.default_project
        
        try:
            result = await asyncio.wait_for(
                check_system_health(project),
                timeout=timeout
            )
            return result
        
        except asyncio.TimeoutError:
            raise QuestionTimeoutError(f"Health check exceeded {timeout}s timeout")
        
        except Exception as e:
            logger.error(f"[LangGraphService] Health check failed: {e}", exc_info=True)
            raise LangGraphServiceError(f"Failed to check health: {str(e)}") from e
    
    # ========================================
    # STATS & MONITORING
    # ========================================
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get service statistics (thread-safe).
        
        Returns:
            Statistics dictionary
        """
        async with self._stats_lock:
            stats = dict(self.execution_stats)
        
        # Calculate derived metrics
        cache_hit_rate = 0.0
        total_cache_ops = stats["cache_hits"] + stats["cache_misses"]
        if total_cache_ops > 0:
            cache_hit_rate = stats["cache_hits"] / total_cache_ops
        
        answer_cache_size = await self.answer_cache.size()
        summary_cache_size = await self.summary_cache.size()
        
        return {
            **stats,
            "cache_hit_rate": cache_hit_rate,
            "answer_cache_size": answer_cache_size,
            "summary_cache_size": summary_cache_size,
            "total_cache_size": answer_cache_size + summary_cache_size
        }
    
    async def clear_caches(self) -> None:
        """Clear all caches"""
        await self.answer_cache.clear()
        await self.summary_cache.clear()
        logger.info("[LangGraphService] All caches cleared")
    
    async def reset_stats(self) -> None:
        """Reset statistics (thread-safe)"""
        async with self._stats_lock:
            self.execution_stats = {
                "total_requests": 0,
                "cache_hits": 0,
                "cache_misses": 0,
                "errors": 0,
                "timeouts": 0,
                "avg_execution_time": 0.0
            }
        logger.info("[LangGraphService] Statistics reset")


# =========================================================
# GLOBAL INSTANCE
# =========================================================

# Create global service instance
_langgraph_service: Optional[LangGraphService] = None


def get_service(default_project: str = "default") -> LangGraphService:
    """
    Get or create global service instance (singleton pattern).
    
    Args:
        default_project: Default project identifier
    
    Returns:
        Global LangGraphService instance
    """
    global _langgraph_service
    
    if _langgraph_service is None:
        _langgraph_service = LangGraphService(default_project=default_project)
    
    return _langgraph_service


# =========================================================
# CONVENIENCE FUNCTIONS
# =========================================================

async def ask(
    question: str,
    project: str = "default",
    use_cache: bool = True,
    timeout: float = DEFAULT_TIMEOUT_SECONDS
) -> str:
    """
    Convenience function for asking questions.
    
    Args:
        question: User's question
        project: Project identifier
        use_cache: Whether to use cache
        timeout: Timeout in seconds
    
    Returns:
        Answer string
    
    Raises:
        InvalidQuestionError: If question is invalid
        QuestionTimeoutError: If processing exceeds timeout
        LangGraphServiceError: For other errors
    """
    service = get_service(project)
    
    if use_cache:
        return await service.ask_question_cached(question, project, timeout)
    else:
        return await service.ask_question_async(question, project, timeout)


async def ask_safe(
    question: str,
    project: str = "default",
    timeout: float = DEFAULT_TIMEOUT_SECONDS
) -> Result:
    """
    Convenience function for safe question asking (never throws).
    
    Args:
        question: User's question
        project: Project identifier
        timeout: Timeout in seconds
    
    Returns:
        Result object with success/failure
    """
    service = get_service(project)
    return await service.ask_question_safe(question, project, timeout)


async def ask_batch(
    questions: List[str],
    project: str = "default",
    use_cache: bool = True,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    fail_fast: bool = False
) -> List[Union[str, Result]]:
    """
    Convenience function for batch questions.
    
    Args:
        questions: List of questions
        project: Project identifier
        use_cache: Whether to use cache
        timeout: Timeout per question
        fail_fast: If True, stop on first error
    
    Returns:
        List of answers or Results
    """
    service = get_service(project)
    return await service.ask_questions_batch(questions, project, use_cache, timeout, fail_fast)


async def get_service_stats() -> Dict[str, Any]:
    """Get service statistics"""
    service = get_service()
    return await service.get_stats()


async def clear_all_caches() -> None:
    """Clear all caches"""
    service = get_service()
    await service.clear_caches()


# =========================================================
# EXAMPLE USAGE
# =========================================================

if __name__ == "__main__":
    async def main():
        """Example usage"""
        service = LangGraphService(default_project="my_project")
        
        print("=" * 60)
        print("LangGraph Service v4.0 - Production Ready")
        print("=" * 60)
        
        # Example 1: Simple question
        try:
            answer = await service.ask_question_async("What is the system architecture?")
            print(f"\n✅ Answer: {answer[:100]}...")
        except Exception as e:
            print(f"\n❌ Error: {e}")
        
        # Example 2: Safe question (never throws)
        result = await service.ask_question_safe("Invalid?")
        if result.success:
            print(f"\n✅ Safe answer: {result.data}")
        else:
            print(f"\n❌ Safe error: {result.error}")
        
        # Example 3: Batch questions
        questions = [
            "What is the API endpoint structure?",
            "How does authentication work?",
            "What databases are used?"
        ]
        answers = await service.ask_questions_batch(questions, fail_fast=False)
        print(f"\n✅ Processed {len(answers)} questions")
        
        # Example 4: Get stats
        stats = await service.get_stats()
        print(f"\n📊 Stats: {stats}")
    
    # Run example
    asyncio.run(main())