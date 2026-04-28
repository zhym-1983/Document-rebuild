"""
Multi-Model Hybrid Agent Architecture
=====================================
Auto-detect model capabilities and intelligently route tasks to suitable models

Model Capabilities:
- TEXT: Text processing
- VISION: Image understanding
- CODE: Code generation
- REASONING: Complex reasoning

Supported Hybrid Modes:
1. Pure text mode: MiniMax-M2 handles all tasks
2. Pure multimodal mode: Qwen-VL handles all tasks
3. Hybrid mode: MiniMax-M2 for text + Qwen-VL for images

"""

from __future__ import annotations

import asyncio
import base64
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

import httpx

from .llm_adapter import LLMAdapter, Message, LLMResponse

logger = logging.getLogger(__name__)

class ModelCapability(Enum):
    TEXT = "text"
    VISION = "vision"
    CODE = "code"
    REASONING = "reasoning"

class TaskType(Enum):
    TEXT_GENERATION = "text_generation"
    IMAGE_UNDERSTANDING = "image_understanding"
    HTML_GENERATION = "html_generation"
    IMAGE_QUALITY_EVALUATION = "image_quality_evaluation"
    COMPARISON = "comparison"
    REFLECTION = "reflection"

@dataclass
class ModelInfo:
    """Model information"""
    name: str
    provider: str
    capabilities: list[ModelCapability]
    api_key: str | None = None
    base_url: str | None = None
    max_tokens: int = 16384
    temperature: float = 0.3
    vision_score: float = 0.0
    text_score: float = 0.0
    cost_per_1k_tokens: float = 0.0

class ModelRegistry:
    """Model registry, auto-detect model capabilities"""

    VISION_KEYWORDS = [
        "vision", "vl", "qwen-vl", "qwen3.6-plus", "claude-3", "gpt-4o", "gpt-4v",
        "minimax-v", "moonshot-v", "yi-vision", "glm-4v", "ernie-4v",
    ]
    TEXT_KEYWORDS = [
        "text", "gpt", "claude", "qwen", "llama", "minimax", "moonshot",
        "yi", "glm", "ernie", "deepseek", "bailing",
    ]

    def __init__(self):
        self.models: dict[str, ModelInfo] = {}

    def detect_capabilities(self, model_name: str) -> list[ModelCapability]:
        """Detect model capabilities"""
        model_lower = model_name.lower()
        capabilities = [ModelCapability.TEXT]

        for kw in self.VISION_KEYWORDS:
            if kw in model_lower:
                capabilities.append(ModelCapability.VISION)
                break

        for kw in ["code", "deepseek-coder"]:
            if kw in model_lower:
                capabilities.append(ModelCapability.CODE)
                break

        for kw in ["o1", "o3", "o4", "reasoning", "think"]:
            if kw in model_lower:
                capabilities.append(ModelCapability.REASONING)
                break

        return capabilities

class HybridLLMAdapter:
    """Hybrid LLM adapter for multi-model support"""
    
    def __init__(self, config: dict):
        self.config = config
        mv_config = config.get("multi_vision", {})
        
        self.vision_model_name = mv_config.get("model", "qwen-vl")
        self.vision_base_url = mv_config.get("base_url")
        self.vision_api_key = mv_config.get("api_key")
        self.vision_temperature = mv_config.get("temperature", 0.1)
        self.vision_max_tokens = mv_config.get("max_tokens", 4096)
        
        self.use_hybrid = mv_config.get("enabled", False)
        self.skip_during_iterations = mv_config.get("skip_during_iterations", False)
        self.skip_during_single = mv_config.get("skip_during_single_iteration", False)
        self.skip_semantic_llm = mv_config.get("skip_semantic_llm", False)
        
        self._text_model = None
        self._vision_model = None
        self._init_models()
    
    def _init_models(self):
        """Initialize models"""
        logger.info(f"[HybridLLMAdapter] Initializing vision model={self.vision_model_name}")
        if self.vision_api_key and self.vision_api_key not in ["", "YOUR_VISION_API_KEY_HERE", None]:
            self._vision_model = {
                "name": self.vision_model_name,
                "base_url": self.vision_base_url,
                "api_key": self.vision_api_key,
                "temperature": self.vision_temperature,
                "max_tokens": self.vision_max_tokens,
            }
            logger.info(f"Vision model configured successfully: {self.vision_model_name}, has_vision={self.has_vision()}")
        else:
            logger.warning(f"No vision API key configured or invalid key, vision model disabled.")
    
    def has_vision(self) -> bool:
        """Check if vision model is available"""
        return self._vision_model is not None
    
    def is_hybrid(self) -> bool:
        """Check if hybrid mode is enabled"""
        return self.use_hybrid and self.has_vision()
    
    def get_mode_description(self) -> str:
        """Get current mode description"""
        if not self.use_hybrid:
            return "Single model mode (vision disabled)"
        if self.has_vision():
            return f"Hybrid mode: Text + Vision ({self.vision_model_name})"
        return "Hybrid mode enabled but vision not available"
    
    async def understand_image(self, image_base64: str, prompt: str) -> str:
        """Understand image using vision model"""
        if not self.has_vision():
            raise RuntimeError("Vision model not available")
        
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self._vision_model['base_url']}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self._vision_model['api_key']}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self._vision_model["name"],
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {
                                        "type": "image_url",
                                        "image_url": {
                                            "url": f"data:image/jpeg;base64,{image_base64}"
                                        }
                                    }
                                ]
                            }
                        ],
                        "max_tokens": self._vision_model["max_tokens"],
                        "temperature": self._vision_model["temperature"]
                    }
                )
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"Image understanding failed: {e}")
            raise

class ImageQualityAssessor:
    """Image quality assessor"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.quality_threshold = self.config.get("quality_threshold", 0.6)
    
    def assess_quality(self, image_data: dict) -> tuple[bool, float, list[str]]:
        """
        Assess image qualityReturns:
            (is_good_quality, score, issues)
        """
        issues = []
        score = 1.0
        
        if not image_data:
            return (False, 0.0, ["Empty image data"])
        
        width = image_data.get("width", 0)
        height = image_data.get("height", 0)
        
        if width < 50 or height < 50:
            issues.append(f"Image too small: {width}x{height}")
            score -= 0.3
        
        size_kb = image_data.get("size", 0)
        if size_kb < 5:
            issues.append(f"Image file too small: {size_kb}KB")
            score -= 0.2
        
        aspect_ratio = width / height if height > 0 else 0
        if aspect_ratio > 10 or aspect_ratio < 0.1:
            issues.append(f"Unusual aspect ratio: {aspect_ratio:.2f}")
            score -= 0.1
        
        is_good = score >= self.quality_threshold and len(issues) == 0
        return (is_good, max(0.0, score), issues)
    
    def should_include_image(self, image_data: dict) -> bool:
        """Determine if image should be included in output"""
        is_good, score, issues = self.assess_quality(image_data)
        if issues:
            logger.info(f"Image excluded: {', '.join(issues)}")
        return is_good

class AdaptiveEarlyStopping:
    """Adaptive early stopping with dynamic threshold"""
    
    def __init__(
        self,
        patience: int = 3,
        min_improvement: float = 0.005,
        max_iterations: int = 3,
        convergence_threshold: float = 0.92,
        min_stop_score: float = 0.80
    ):
        self.patience = patience
        self.min_improvement = min_improvement
        self.max_iterations = max_iterations
        self.convergence_threshold = convergence_threshold
        self.min_stop_score = min_stop_score
        
        self.best_score = 0.0
        self.best_iteration = 0
        self.wait_count = 0
        self.history: list[float] = []
    
    def should_stop(self, iteration: int, score: float) -> tuple[bool, str]:
        """
        Check if training should stopReturns:
            (should_stop, reason)
        """
        self.history.append(score)
        
        if iteration >= self.max_iterations:
            return (True, f"Max iterations reached ({self.max_iterations})")
        
        if score >= self.convergence_threshold:
            return (True, f"Convergence threshold reached ({score:.3f} >= {self.convergence_threshold})")
        
        if score >= self.min_stop_score and iteration > 1:
            if score < self.best_score - self.min_improvement:
                self.wait_count += 1
                if self.wait_count >= self.patience:
                    return (True, f"Early stopping: no improvement for {self.wait_count} iterations")
            else:
                self.wait_count = 0
        
        if score > self.best_score:
            if score - self.best_score >= self.min_improvement:
                logger.info(f"Score improved: {self.best_score:.4f} -> {score:.4f} (+{score - self.best_score:.4f})")
            self.best_score = score
            self.best_iteration = iteration
            self.wait_count = 0
        
        return (False, "")
    
    def get_summary(self) -> dict:
        """Get early stopping summary"""
        return {
            "best_score": self.best_score,
            "best_iteration": self.best_iteration,
            "total_iterations": len(self.history),
            "patience": self.patience,
            "min_improvement": self.min_improvement,
            "history": self.history
        }
    
    def reset(self):
        """Reset early stopping state"""
        self.best_score = 0.0
        self.best_iteration = 0
        self.wait_count = 0
        self.history = []
