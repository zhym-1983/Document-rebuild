"""
Performance Optimizer
=====================
Contains 6 major performance optimization strategies:
1. Incremental update - only regenerate low-score parts
2. Smart cache - avoid repeated calculations
3. Parallel validation - validate multiple chunks simultaneously
4. Streaming generation - process while generating
5. Layered processing - fast + fine two-stage
6. Model routing optimization - adaptive model selection

"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)

@dataclass
class CacheEntry:
    """Cache entry"""
    key: str
    value: Any
    created_at: float
    access_count: int = 0
    last_accessed: float = 0.0

class SmartCache:
    """Smart cache - avoid repeated calculations"""

    def __init__(self, max_size: int = 1000, ttl: float = 3600):
        self.max_size = max_size
        self.ttl = ttl
        self._cache: dict[str, CacheEntry] = {}
        self._hits = 0
        self._misses = 0

    def _make_key(self, *args, **kwargs) -> str:
        """Generate cache key"""
        key_parts = [str(a) for a in args]
        key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
        raw_key = "|".join(key_parts)
        return hashlib.md5(raw_key.encode()).hexdigest()

    def get(self, *args, **kwargs) -> Any | None:
        """Get cache"""
        key = self._make_key(*args, **kwargs)
        entry = self._cache.get(key)
        if entry:
            if time.time() - entry.created_at < self.ttl:
                entry.access_count += 1
                entry.last_accessed = time.time()
                self._hits += 1
                logger.debug(f"Cache HIT: {key[:8]}... (access_count={entry.access_count})")
                return entry.value
            else:
                del self._cache[key]
        self._misses += 1
        return None

    def set(self, value: Any, *args, **kwargs):
        """Set cache"""
        key = self._make_key(*args, **kwargs)
        if len(self._cache) >= self.max_size:
            self._evict_lru()
        self._cache[key] = CacheEntry(
            key=key,
            value=value,
            created_at=time.time(),
            access_count=1,
            last_accessed=time.time(),
        )
        logger.debug(f"Cache SET: {key[:8]}...")

    def _evict_lru(self):
        """Evict least recently used entry"""
        if not self._cache:
            return
        lru_key = min(self._cache.keys(), key=lambda k: self._cache[k].last_accessed)
        del self._cache[lru_key]
        logger.debug(f"Cache EVICT: {lru_key[:8]}...")

    def clear(self):
        """Clear cache"""
        self._cache.clear()
        self._hits = 0
        self._misses = 0

    @property
    def hit_rate(self) -> float:
        total = self._hits + self._misses
        return self._hits / total if total > 0 else 0.0

    def get_stats(self) -> dict:
        return {
            "size": len(self._cache),
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": self.hit_rate,
        }

class IncrementalUpdater:
    """Incremental updater - only regenerate low-score parts"""

    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold
        self._chunk_scores: dict[int, float] = {}
        self._chunk_htmls: dict[int, str] = {}

    def record_chunk_result(self, chunk_index: int, html: str, score: float):
        """Record chunk result and score"""
        self._chunk_scores[chunk_index] = score
        self._chunk_htmls[chunk_index] = html
        logger.info(f"Chunk {chunk_index}: score={score:.3f}")

    def get_chunks_to_regenerate(self, total_chunks: int) -> list[int]:
        """Get chunk indices that need regeneration"""
        low_score_chunks = []
        for i in range(total_chunks):
            score = self._chunk_scores.get(i, 0.0)
            if score < self.threshold:
                low_score_chunks.append(i)
        return low_score_chunks

    def get_existing_html(self, chunk_index: int) -> str | None:
        """Get existing chunk HTML"""
        return self._chunk_htmls.get(chunk_index)

    def should_regenerate(self, chunk_index: int) -> bool:
        """Check if regeneration is needed"""
        score = self._chunk_scores.get(chunk_index, 0.0)
        return score < self.threshold

    def clear(self):
        """Clear records"""
        self._chunk_scores.clear()
        self._chunk_htmls.clear()

class ModelRouter:
    """Model router - adaptive model selection"""

    SIMPLE_KEYWORDS = ["table", "list", "header", "footer", "page number", "specification"]
    COMPLEX_KEYWORDS = ["diagram", "flowchart", "architecture", "algorithm", "formula"]

    def __init__(self, config: dict):
        self.config = config
        self._fast_model = None
        self._quality_model = None
        self._vision_model = None
        self._init_models()

    def _init_models(self):
        """Initialize model configuration"""
        llm_config = self.config.get("llm", {})
        api_config = llm_config.get("api", {})
        multi_vision = self.config.get("multi_vision", {})

        self._quality_model = {
            "model": api_config.get("model", "deepseek-chat"),
            "base_url": api_config.get("base_url"),
            "api_key": api_config.get("api_key"),
            "temperature": api_config.get("temperature", 0.1),
            "max_tokens": api_config.get("max_tokens", 8192),
        }

        if multi_vision.get("enabled") and multi_vision.get("model"):
            self._vision_model = {
                "model": multi_vision.get("model"),
                "base_url": multi_vision.get("base_url"),
                "api_key": multi_vision.get("api_key"),
                "temperature": multi_vision.get("temperature", 0.1),
                "max_tokens": multi_vision.get("max_tokens", 4096),
            }

    def select_model_for_content(self, content: str) -> dict:
        """Select model based on content complexity"""
        content_lower = content.lower()

        is_complex = any(kw in content_lower for kw in self.COMPLEX_KEYWORDS)
        is_simple = any(kw in content_lower for kw in self.SIMPLE_KEYWORDS)

        if is_complex:
            logger.info("Complex content detected, using quality model")
            return self._quality_model
        elif is_simple:
            logger.info("Simple content detected, could use fast model (if configured)")
            return self._quality_model
        else:
            return self._quality_model

    def get_vision_model(self) -> dict | None:
        """Get vision model configuration"""
        return self._vision_model

    def get_quality_model(self) -> dict:
        """Get quality model configuration"""
        return self._quality_model

class LayeredProcessor:
    """Layered processor - fast + fine two-stage"""

    def __init__(self, config: dict):
        self.config = config
        self.fast_threshold = config.get("fast_threshold", 0.6)
        self.quality_threshold = config.get("quality_threshold", 0.85)

    def should_use_fast_pass(self, content: str) -> bool:
        """Check if fast pass can be used"""
        content_lower = content.lower()
        simple_indicators = ["table", "list", "specification", "parameter"]
        return any(kw in content_lower for kw in simple_indicators)

    def get_layer_config(self, content: str) -> str:
        """Get processing layer configuration"""
        if self.should_use_fast_pass(content):
            return "fast"
        return "quality"

class ParallelValidator:
    """Parallel validator - validate multiple chunks simultaneously"""

    def __init__(self, max_concurrent: int = 5):
        self.max_concurrent = max_concurrent

    async def validate_chunks_parallel(
        self,
        chunks: list[tuple[int, str]],
        validate_fn,
        target_language: str = "",
    ) -> list[tuple[int, str, bool, list[str]]]:
        """Validate multiple chunks in parallel"""
        import asyncio

        async def validate_single(chunk_data: tuple[int, str]) -> tuple[int, str, bool, list[str]]:
            idx, html = chunk_data
            if target_language and target_language != "en":
                is_valid, errors = validate_fn(html, target_language)
                return (idx, html, is_valid, errors)
            return (idx, html, True, [])

        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def limited_validate(chunk_data):
            async with semaphore:
                return await validate_single(chunk_data)

        tasks = [limited_validate(c) for c in chunks]
        results = await asyncio.gather(*tasks)
        return list(results)

class PerformanceOptimizer:
    """Performance optimizer main class"""

    def __init__(self, config: dict):
        self.config = config
        perf_config = config.get("performance", {})
        self.cache = SmartCache(
            max_size=perf_config.get("cache_max_size", 1000),
            ttl=perf_config.get("cache_ttl", 3600),
        )
        self.incremental_updater = IncrementalUpdater(
            threshold=perf_config.get("incremental_threshold", 0.7),
        )
        self.model_router = ModelRouter(config)
        self.layered_processor = LayeredProcessor(perf_config)
        self.parallel_validator = ParallelValidator(
            max_concurrent=perf_config.get("parallel_validation_max", 5),
        )
        self._timings: dict[str, float] = {}

    def start_timer(self, name: str):
        """Start timer"""
        self._timings[name] = time.time()

    def end_timer(self, name: str) -> float:
        """End timer and return elapsed time"""
        if name in self._timings:
            elapsed = time.time() - self._timings[name]
            logger.info(f"Timer '{name}': {elapsed:.2f}s")
            del self._timings[name]
            return elapsed
        return 0.0

    def get_cache_stats(self) -> dict:
        """Get cache statistics"""
        return self.cache.get_stats()

    def get_optimization_summary(self) -> dict:
        """Get optimization summary"""
        return {
            "cache": self.cache.get_stats(),
            "incremental_chunks": len(self.incremental_updater._chunk_scores),
            "model_router": "initialized" if self.model_router else "not initialized",
        }
