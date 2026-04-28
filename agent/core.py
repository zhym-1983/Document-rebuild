"""
Document Rebuild Agent Core Module
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Awaitable

import yaml

from .llm_adapter import LLMAdapter, Message
from .universal_parser import UniversalDocumentParser, DocumentData
from .html_builder import HTMLBuilder
from .comparator import Comparator, ComparisonResult
from .skill_manager import SkillManager
from .tool_registry import ToolRegistry
from .multi_model import (
    HybridLLMAdapter, AdaptiveEarlyStopping
)
from .output_converter import OutputConverter

logger = logging.getLogger(__name__)

class AgentState(Enum):
    """Agent state enumeration"""
    IDLE = "idle"
    PARSING_DOCUMENT = "parsing_document"
    BUILDING_HTML = "building_html"
    COMPARING = "comparing"
    EVOLVING = "evolving"
    CONVERGED = "converged"
    SOLIDIFYING = "solidifying"
    COMPLETED = "completed"
    PAUSED = "paused"
    INTERRUPTED = "interrupted"
    ERROR = "error"

@dataclass
class IterationRecord:
    """Iteration record"""
    iteration: int
    html_length: int
    comparison: dict
    skills_snapshot: dict
    duration: float
    timestamp: float

@dataclass
class AgentStatus:
    """Agent status"""
    state: AgentState = AgentState.IDLE
    current_iteration: int = 0
    max_iterations: int = 3
    convergence_threshold: float = 0.92
    best_score: float = 0.0
    best_iteration: int = 0
    pdf_filename: str = ""
    total_pages: int = 0
    current_page: int = 0
    iteration_history: list[IterationRecord] = field(default_factory=list)
    current_html: str = ""
    current_html_path: str = ""
    best_html: str = ""
    start_time: float = 0.0
    elapsed_time: float = 0.0
    error_message: str = ""
    llm_model: str = ""
    activity: str = ""
    activity_progress: tuple[int, int] = field(default_factory=lambda: (0, 0))

class DocumentRebuildAgent:
    """Document rebuild agent"""

    def __init__(self, config_path: str = "config.yaml", task_description: str = "",
                 config: dict | None = None,
                 target_language: str = ""):
        self.config = config if config is not None else self._load_config(config_path)
        self.task_description = task_description
        self.target_language = target_language

        self.llm = LLMAdapter(self.config["llm"])

        use_hybrid = self.config.get("agent", {}).get("use_hybrid_mode", False)
        mv_config = self.config.get("multi_vision", {})
        mv_skip_iter = mv_config.get("skip_during_iterations", False)
        mv_skip_single = mv_config.get("skip_during_single_iteration", False)
        mv_skip_semantic = mv_config.get("skip_semantic_llm", False)

        if use_hybrid:
            try:
                self.hybrid_llm = HybridLLMAdapter(self.config)
                mode_desc = self.hybrid_llm.get_mode_description()
                logger.info(f"=== Vision Model Config ===")
                logger.info(f"  use_hybrid_mode: {use_hybrid}")
                logger.info(f"  Vision model: {self.hybrid_llm.vision_model_name}")
                logger.info(f"  Vision enabled: {self.hybrid_llm.has_vision()}")
                logger.info(f"  skip_during_iterations: {mv_skip_iter} (skip after iter 1)")
                logger.info(f"  skip_during_single: {mv_skip_single} (skip single mode)")
                logger.info(f"  skip_semantic_llm: {mv_skip_semantic} (fast text compare)")
                logger.info(f"  Mode: {mode_desc}")
                logger.info(f"============================")
            except Exception as e:
                logger.warning(f"Failed to initialize hybrid LLM: {e}, falling back to single LLM")
                self.hybrid_llm = None
        else:
            self.hybrid_llm = None
            logger.info("=== Vision Model: DISABLED (use_hybrid_mode=false) ===")

        self.document_parser = UniversalDocumentParser(self.config.get("document", {}))
        html_builder_config = {**self.config.get("agent", {}), **self.config.get("document", {})}
        self.html_builder = HTMLBuilder(self.llm, html_builder_config)
        self.html_builder.set_progress_callback(self._on_build_progress)
        self.comparator = Comparator(self.config.get("agent", {}), hybrid_llm=self.hybrid_llm)

        agent_config = self.config.get("agent", {})
        self.skill_manager = SkillManager(self.llm, agent_config)
        self.tool_registry = ToolRegistry()

        early_stopping_config = agent_config.get("early_stopping", {})
        if early_stopping_config.get("enabled", True):
            self.early_stopper = AdaptiveEarlyStopping(
                patience=early_stopping_config.get("patience", 3),
                min_improvement=early_stopping_config.get("min_improvement", 0.005),
                max_iterations=agent_config.get("max_iterations", 3),
                convergence_threshold=agent_config.get("convergence_threshold", 0.92),
                min_stop_score=early_stopping_config.get("min_stop_score", 0.80),
            )
            logger.info(f"Early stopping enabled: patience={self.early_stopper.patience}")
        else:
            self.early_stopper = None

        self.image_assessor = None

        self.status = AgentStatus(
            max_iterations=agent_config.get("max_iterations", 3),
            convergence_threshold=agent_config.get("convergence_threshold", 0.92),
            llm_model=self.llm.model_name,
        )

        self._document_data: DocumentData | None = None
        self._interrupt_event = asyncio.Event()
        self._pause_event = asyncio.Event()
        self._pause_event.set()
        self._status_callbacks: list[Callable[[AgentStatus], Awaitable[None]]] = []

    def _load_config(self, path: str) -> dict:
        """Load configuration"""
        config_file = Path(path)
        if config_file.exists():
            with open(config_file, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        return {
            "llm": {"provider": "ollama", "ollama": {"base_url": "http://localhost:11434", "model": "qwen2.5:32b"}},
            "agent": {"max_iterations": 3, "convergence_threshold": 0.92},
        }

    def _on_build_progress(self, activity: str, current: int, total: int):
        """Handle build progress"""
        if self.status:
            self.status.activity = activity
            self.status.activity_progress = (current, total)
            asyncio.create_task(self._notify_status())

    def on_status_update(self, callback: Callable[[AgentStatus], Awaitable[None]]):
        """Register status update callback"""
        self._status_callbacks.append(callback)

    async def _notify_status(self):
        """Notify status updates"""
        self.status.elapsed_time = time.time() - self.status.start_time
        for cb in self._status_callbacks:
            try:
                await cb(self.status)
            except Exception as e:
                logger.debug(f"Status callback error: {e}")

    async def _parallel_compare_with_vision(self, html: str, iteration: int, skip_semantic_llm: bool = False):
        """Parallel compare with vision"""
        import asyncio

        async def text_compare():
            return await self.comparator.compare(self._document_data, html, iteration, self.target_language, skip_semantic_llm)

        async def vision_evaluate():
            return await self.comparator.evaluate_with_vision(self._document_data, html, self.hybrid_llm)

        self.status.activity = f"Evaluating (text+vision, iter {iteration})..."
        await self._notify_status()

        text_result, vision_result = await asyncio.gather(
            text_compare(),
            vision_evaluate(),
            return_exceptions=True
        )

        cleaned_html = None
        if isinstance(text_result, tuple):
            if len(text_result) == 3:
                text_result, cleaned_html, _ = text_result
            else:
                text_result, cleaned_html = text_result[:2]

        if isinstance(text_result, Exception):
            logger.warning(f"Text comparison failed: {text_result}")
            text_result = None
        if isinstance(vision_result, Exception):
            logger.warning(f"Vision evaluation failed: {vision_result}")
            vision_result = None

        if text_result and vision_result:
            text_score = text_result.text_score
            if isinstance(vision_result, dict):
                vision_style = vision_result.get("style_score") or text_result.style_score
                vision_quality = vision_result.get("quality_score") or 0.5
            else:
                logger.warning(f"Vision result is not a dict: {type(vision_result)}")
                vision_style = text_result.style_score
                vision_quality = 0.5
            combined_style = (text_result.style_score * 0.4 + float(vision_style) * 0.4 + float(vision_quality) * 0.2)
            text_result.style_score = combined_style
            text_result.overall_score = (
                text_result.text_score * self.config.get("similarity_weights", {}).get("text", 0.4) +
                text_result.structure_score * self.config.get("similarity_weights", {}).get("structure", 0.3) +
                combined_style * self.config.get("similarity_weights", {}).get("style", 0.3)
            )
            missing = text_result.details.get("missing_elements", {}) if hasattr(text_result, "details") else {}
            if isinstance(vision_result.get("missing_elements"), dict):
                for k, v in vision_result["missing_elements"].items():
                    if k in missing:
                        missing[k] = max(missing[k], v)
                    else:
                        missing[k] = v
            text_result.details["missing_elements"] = missing
            text_result.details["vision_evaluation"] = vision_result
            return text_result, cleaned_html, missing
        elif text_result:
            return text_result, cleaned_html, text_result.details.get("missing_elements", {}) if hasattr(text_result, "details") else {}
        else:
            return None, None, {}

    async def run(self, file_path: str) -> str:
        """Run agent"""
        self._interrupt_event.clear()
        self._pause_event.set()
        agent_config = self.config.get("agent", {})
        self.status = AgentStatus(
            max_iterations=agent_config.get("max_iterations", 3),
            convergence_threshold=agent_config.get("convergence_threshold", 0.92),
            llm_model=self.llm.model_name,
        )
        self.status.start_time = time.time()

        if self.early_stopper:
            self.early_stopper.reset()

        try:
            await self._parse_document(file_path)
            best_html = await self._iteration_loop()
            await self._save_output()
            return best_html

        except asyncio.CancelledError:
            self.status.state = AgentState.INTERRUPTED
            await self._notify_status()
            return self.status.current_html
        except Exception as e:
            self.status.state = AgentState.ERROR
            self.status.error_message = str(e)
            await self._notify_status()
            logger.error(f"Agent error: {e}", exc_info=True)
            return self.status.current_html

    async def _parse_document(self, file_path: str):
        """Parse document"""
        self.status.state = AgentState.PARSING_DOCUMENT
        await self._notify_status()

        self._document_data = await self.document_parser.parse(file_path)
        self.status.pdf_filename = self._document_data.filename
        self.status.total_pages = self._document_data.page_count
        await self._notify_status()

    async def _iteration_loop(self) -> str:
        """Iteration loop"""
        best_html = ""
        best_score = 0.0

        for iteration in range(1, self.status.max_iterations + 1):
            if self._interrupt_event.is_set():
                self.status.state = AgentState.INTERRUPTED
                await self._notify_status()
                break

            await self._pause_event.wait()

            iter_start = time.time()
            self.status.current_iteration = iteration
            self.status.state = AgentState.BUILDING_HTML
            await self._notify_status()

            comparison_feedback = None
            if iteration > 1 and self.status.iteration_history:
                last = self.status.iteration_history[-1]
                comparison_feedback = last.comparison

            html = await self.html_builder.build_html(
                document_data=self._document_data,
                skills=self.skill_manager.skills,
                previous_html=best_html if iteration > 1 else None,
                comparison_feedback=comparison_feedback,
                target_language=self.target_language,
            )
            self.status.current_html = html

            self.status.state = AgentState.COMPARING
            self.status.activity = f"Evaluating quality (iter {iteration})..."
            await self._notify_status()

            cleaned_html = None
            use_vision = self.hybrid_llm and self.hybrid_llm.has_vision()
            skip_vision = self.config.get("multi_vision", {}).get("skip_during_iterations", False)
            skip_semantic_llm = self.config.get("multi_vision", {}).get("skip_semantic_llm", False)

            logger.info(
                f"[Vision Decision] iter={iteration} | hybrid_mode={use_vision} | "
                f"skip_vision={skip_vision}"
            )

            if skip_vision and iteration > 1:
                use_vision = False
                logger.info(f"[Vision] Skipped: iteration {iteration} > 1, skip_during_iterations=true")
            elif not (self.hybrid_llm and self.hybrid_llm.has_vision()):
                logger.info(f"[Vision] Skipped: no hybrid LLM or no vision capability")
            else:
                logger.info(f"[Vision] ENABLED for iteration {iteration}")

            if use_vision:
                self.status.activity = f"Evaluating (text+vision, iter {iteration})..."
            elif skip_semantic_llm:
                self.status.activity = f"Fast compare (iter {iteration})..."
            else:
                self.status.activity = f"Evaluating quality (iter {iteration})..."
            await self._notify_status()

            chunk_size = self.config.get("agent", {}).get("page_chunk_size", 3)
            total_chunks = (self._document_data.page_count + chunk_size - 1) // chunk_size

            async def compare_progress(msg, current, total):
                self.status.activity = f"Compare: {msg} ({current}/{total})"
                self.status.activity_progress = (current, total)
                self.status.elapsed_time = time.time() - self.status.start_time
                await self._notify_status()

            if use_vision:
                comparison, cleaned_html, missing = await self._parallel_compare_with_vision(html, iteration, skip_semantic_llm)
            else:
                fast_compare = skip_semantic_llm
                comparison, cleaned_html, soup = await self.comparator.compare(self._document_data, html, iteration, self.target_language, fast_compare, compare_progress)
                missing = self.comparator.extract_missing_elements(self._document_data, cleaned_html or html, soup)

            comparison_dict = {
                "overall_score": comparison.overall_score,
                "text_score": comparison.text_score,
                "structure_score": comparison.structure_score,
                "style_score": comparison.style_score,
                "suggestions": comparison.suggestions,
                "missing_elements": missing,
            }

            chunk_size = self.config.get("agent", {}).get("page_chunk_size", 3)
            total_chunks = (self._document_data.page_count + chunk_size - 1) // chunk_size

            chunk_scores = self.comparator.compute_chunk_scores(
                self._document_data, cleaned_html or html, chunk_size
            )
            if chunk_scores:
                comparison.chunk_scores = chunk_scores
                focused_areas = self.comparator.identify_focused_improvement_areas(chunk_scores)
                comparison.focused_improvement_areas = focused_areas
                comparison_dict["chunk_scores"] = [
                    {
                        "chunk_index": cs.chunk_index,
                        "start_page": cs.start_page,
                        "end_page": cs.end_page,
                        "overall_score": cs.overall_score,
                        "text_score": cs.text_score,
                        "structure_score": cs.structure_score,
                        "style_score": cs.style_score,
                        "issues": cs.issues,
                    }
                    for cs in chunk_scores
                ]
                comparison_dict["focused_improvement_areas"] = focused_areas

                for cs in chunk_scores:
                    self.html_builder.optimizer.incremental_updater.record_chunk_result(
                        cs.chunk_index,
                        cleaned_html or html,
                        cs.overall_score,
                    )
            else:
                for chunk_idx in range(total_chunks):
                    self.html_builder.optimizer.incremental_updater.record_chunk_result(
                        chunk_idx,
                        cleaned_html or html,
                        comparison.text_score,
                    )

            if comparison.overall_score > best_score:
                best_score = comparison.overall_score
                best_html = html
                self.status.best_score = best_score
                self.status.best_iteration = iteration
                self.status.best_html = best_html

            iter_duration = time.time() - iter_start
            self.status.elapsed_time = time.time() - self.status.start_time

            await self._save_intermediate(html, iteration)

            record = IterationRecord(
                iteration=iteration,
                html_length=len(html),
                comparison=comparison_dict,
                skills_snapshot=self.skill_manager.get_skills_summary(),
                duration=iter_duration,
                timestamp=time.time(),
            )
            self.status.iteration_history.append(record)
            await self._notify_status()

            if comparison.overall_score >= self.status.convergence_threshold:
                logger.info(f"Converged at iteration {iteration} with score {comparison.overall_score:.3f}")
                self.status.state = AgentState.CONVERGED
                await self._notify_status()
                break

            if self.early_stopper:
                should_stop, stop_reason = self.early_stopper.should_stop(iteration, comparison.overall_score)
                if should_stop:
                    logger.info(f"Early stopping: {stop_reason} (score={comparison.overall_score:.3f})")
                    self.status.state = AgentState.CONVERGED
                    await self._notify_status()
                    break

            self.status.state = AgentState.EVOLVING
            self.status.activity = f"Evolving skills (iter {iteration})..."
            await self._notify_status()

            skip_evolution = False
            if iteration > 1 and len(self.status.iteration_history) >= 1:
                prev_best = self.status.best_score
                if comparison.overall_score < prev_best - 0.05:
                    logger.info(f"[Evolution] Score declining ({comparison.overall_score:.3f} < {prev_best:.3f}), skipping skill evolution to avoid error accumulation")
                    skip_evolution = True

            if not skip_evolution:
                doc_summary = self.html_builder._serialize_document_data(self._document_data)[:3000]
                await self.skill_manager.evolve(
                    comparison_dict, doc_summary, html, iteration
                )
            
            # Notify frontend after skill evolutionawait self._notify_status()

            await self._save_intermediate(html, iteration)

        return best_html

    async def _save_output(self):
        """Save final output to disk"""
        was_converged = self.status.state == AgentState.CONVERGED
        self.status.state = AgentState.SOLIDIFYING
        await self._notify_status()

        output_dir = Path(__file__).parent.parent / self.config.get("output", {}).get("dir", "output")
        output_dir.mkdir(parents=True, exist_ok=True)

        stem = Path(self.status.pdf_filename).stem
        output_format = self.config.get("output", {}).get("format", "html")

        html_content = self.status.best_html or self.status.current_html
        logger.info(f"Output conversion: HTML content length = {len(html_content)} bytes, format = {output_format}")
        stem_name = f"{stem}_rebuilt"

        output_converter = OutputConverter(self.config)

        try:
            if output_format == "html":
                best_output_path = output_dir / f"{stem_name}.html"
                best_output_path_str = await output_converter.convert(html_content, "html", str(best_output_path))
            elif output_format == "docx":
                best_output_path = output_dir / f"{stem_name}.docx"
                best_output_path_str = await output_converter.convert(html_content, "docx", str(best_output_path))
            elif output_format == "pdf":
                best_output_path = output_dir / f"{stem_name}.pdf"
                best_output_path_str = await output_converter.convert(html_content, "pdf", str(best_output_path))
            else:
                best_output_path = output_dir / f"{stem_name}.html"
                best_output_path_str = await output_converter.convert(html_content, "html", str(best_output_path))
        except Exception as e:
            logger.warning(f"Output conversion failed ({output_format}): {e}, falling back to HTML")
            best_output_path = output_dir / f"{stem_name}.html"
            with open(best_output_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            best_output_path_str = str(best_output_path)

        logger.info(f"Output saved: {best_output_path_str} (format: {output_format})")

        report_path = output_dir / f"{stem}_report.json"
        report = {
            "filename": self.status.pdf_filename,
            "total_pages": self.status.total_pages,
            "iterations": self.status.current_iteration,
            "best_score": self.status.best_score,
            "best_iteration": self.status.best_iteration,
            "convergence_threshold": self.status.convergence_threshold,
            "converged": was_converged,
            "elapsed_time": self.status.elapsed_time,
            "iteration_history": [
                {
                    "iteration": r.iteration,
                    "overall_score": r.comparison.get("overall_score", 0),
                    "text_score": r.comparison.get("text_score", 0),
                    "structure_score": r.comparison.get("structure_score", 0),
                    "style_score": r.comparison.get("style_score", 0),
                    "duration": r.duration,
                }
                for r in self.status.iteration_history
            ],
        }
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        self.status.state = AgentState.COMPLETED
        await self._notify_status()

        logger.info(f"Output saved: {best_output_path_str}")

    async def _save_intermediate(self, html: str, iteration: int):
        """Save intermediate result"""
        if not self.config.get("output", {}).get("save_intermediate", True):
            return

        output_dir = Path(__file__).parent.parent / self.config.get("output", {}).get("dir", "output")
        output_dir.mkdir(parents=True, exist_ok=True)

        stem = Path(self.status.pdf_filename).stem
        path = output_dir / f"iter_{iteration}_{stem}.html"
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        self.status.current_html_path = str(path)

    def interrupt(self):
        """Interrupt agent"""
        self._interrupt_event.set()
        logger.info("Agent interrupted by user")

    def pause(self):
        """Pause agent"""
        self._pause_event.clear()
        self.status.state = AgentState.PAUSED
        logger.info("Agent paused")

    def resume(self):
        """Resume agent"""
        self._pause_event.set()
        logger.info("Agent resumed")

    def reset(self):
        """Reset agent"""
        self.status = AgentStatus(
            max_iterations=self.config.get("agent", {}).get("max_iterations", 3),
            convergence_threshold=self.config.get("agent", {}).get("convergence_threshold", 0.92),
            llm_model=self.llm.model_name,
        )
        self._interrupt_event.clear()
        self._pause_event.set()
        self._document_data = None
        if hasattr(self, "html_builder") and self.html_builder:
            self.html_builder.optimizer.cache.clear()
            self.html_builder.optimizer.incremental_updater.clear()
        logger.info("Agent reset to initial state (cache cleared)")

    def get_status_dict(self) -> dict:
        """Get status as dict"""
        model_mode = "text"
        vision_model_name = None
        vision_available = False
        
        if hasattr(self, "hybrid_llm") and self.hybrid_llm:
            vision_available = self.hybrid_llm.has_vision()
            if self.hybrid_llm.is_hybrid():
                model_mode = "hybrid"
            elif vision_available:
                model_mode = "vision"
            else:
                model_mode = "text"
            
            if vision_available:
                vision_model_name = self.hybrid_llm.vision_model_name
                logger.info(f"Vision model debug: has_vision={vision_available}, model_name={vision_model_name}")

        activity_progress = self.status.activity_progress if self.status else (0, 0)

        return {
            "state": self.status.state.value,
            "current_iteration": self.status.current_iteration,
            "max_iterations": self.status.max_iterations,
            "best_score": self.status.best_score,
            "best_iteration": self.status.best_iteration,
            "pdf_filename": self.status.pdf_filename,
            "total_pages": self.status.total_pages,
            "current_page": self.status.current_page,
            "elapsed_time": round(self.status.elapsed_time, 1),
            "llm_model": self.status.llm_model,
            "model_mode": model_mode,
            "vision_model": vision_model_name,
            "vision_available": vision_available,
            "convergence_threshold": self.status.convergence_threshold,
            "error_message": self.status.error_message,
            "activity": self.status.activity,
            "activity_progress": list(activity_progress),
            "iteration_history": [
                {
                    "iteration": r.iteration,
                    "overall_score": r.comparison.get("overall_score", 0),
                    "text_score": r.comparison.get("text_score", 0),
                    "structure_score": r.comparison.get("structure_score", 0),
                    "style_score": r.comparison.get("style_score", 0),
                    "html_length": r.html_length,
                    "duration": round(r.duration, 1),
                }
                for r in self.status.iteration_history
            ],
            "skills": self.skill_manager.get_skills_summary(),
        }
