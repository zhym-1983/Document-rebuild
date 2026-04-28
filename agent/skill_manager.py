from __future__ import annotations

import json
import logging
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Any

from .llm_adapter import LLMAdapter, Message

logger = logging.getLogger(__name__)

MAX_CORE_SKILLS = 10
MAX_DOMAIN_SKILLS = 15

class SkillLayer:
    CORE = "core"
    DOMAIN = "domain"
    EPISODIC = "episodic"

class MemoryStore:
    """In-memory experience store (no disk persistence)"""

    def __init__(self):
        self.index: dict = {
            "version": 2,
            "compressed_memories": [],
            "episodic_memories": [],
            "last_compression": None,
            "compression_count": 0,
            "total_experiences": 0,
        }

    def add_episodic(self, experience: dict):
        exp_id = hashlib.md5(
            json.dumps(experience, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()[:12]
        entry = {
            "id": exp_id,
            "created_at": datetime.now().isoformat(),
            "layer": SkillLayer.EPISODIC,
            **experience,
        }
        self.index["episodic_memories"].append(entry)
        self.index["total_experiences"] += 1
        return exp_id

    def get_all_experiences(self) -> list[dict]:
        return self.index.get("episodic_memories", [])

    def clear_episodic(self):
        self.index["episodic_memories"] = []

    def get_stats(self) -> dict:
        return {
            "total_experiences": self.index.get("total_experiences", 0),
            "episodic_count": len(self.index.get("episodic_memories", [])),
        }

class SkillManager:
    def __init__(self, llm: LLMAdapter, config: dict | None = None):
        self.llm = llm
        self.config = config or {}
        self.evolution_enabled = self.config.get("skill_evolution_enabled", True)
        self.skills: dict[str, Any] = {
            "prompt_additions": [],
            "css_templates": [],
            "rules": [],
            "strategies": [],
            "iteration_history": [],
            "evolved_at": None,
        }
        self.memory = MemoryStore()

    async def evolve(
        self,
        comparison_result: dict,
        pdf_data_summary: str,
        current_html: str,
        iteration: int,
    ) -> dict[str, Any]:
        if not self.evolution_enabled:
            return self.skills

        focused_areas_text = ""
        if comparison_result.get("focused_improvement_areas"):
            areas = comparison_result["focused_improvement_areas"]
            focused_areas_text = "\n\nFOCUSED IMPROVEMENT AREAS (prioritized):\n"
            for i, area in enumerate(areas[:5]):
                focused_areas_text += (
                    f"  [{i+1}] Pages {area['start_page']}-{area['end_page']}: "
                    f"overall={area['overall_score']:.3f}, "
                    f"weakest={area['weakest_aspect']}({area['weakest_score']:.3f})\n"
                )
                for issue in area.get("issues", []):
                    focused_areas_text += f"      - {issue}\n"

        chunk_scores_text = ""
        if comparison_result.get("chunk_scores"):
            chunk_scores_text = "\n\nCHUNK-LEVEL SCORES:\n"
            for cs in comparison_result["chunk_scores"]:
                chunk_scores_text += (
                    f"  Chunk {cs['chunk_index']} (Pages {cs['start_page']}-{cs['end_page']}): "
                    f"overall={cs['overall_score']:.3f}, "
                    f"text={cs['text_score']:.3f}, "
                    f"struct={cs['structure_score']:.3f}, "
                    f"style={cs['style_score']:.3f}\n"
                )
                for issue in cs.get("issues", []):
                    chunk_scores_text += f"      - {issue}\n"

        anti_patterns_text = ""
        anti_patterns = self._detect_anti_patterns(comparison_result, iteration)
        if anti_patterns:
            anti_patterns_text = "\n\nDETECTED ANTI-PATTERNS (must avoid):\n"
            for ap in anti_patterns:
                anti_patterns_text += f"  ⚠️ {ap}\n"

        score_trend_text = ""
        if iteration > 1:
            recent = self.skills.get("iteration_history", [])
            if len(recent) >= 2:
                prev_scores = [r.get("analysis", "") for r in recent[-3:]]
                score_trend_text = f"\n\nRECENT EVOLUTION HISTORY:\n" + "\n".join(prev_scores[-3:])

        evolution_prompt = f"""You are a skill evolution engine for a PDF-to-HTML reconstruction agent. Based on the comparison results, analyze what went wrong and evolve the agent's skills.

CURRENT ITERATION: {iteration}
COMPARISON RESULTS:
- Overall Score: {comparison_result.get('overall_score', 0):.3f}
- Text Score: {comparison_result.get('text_score', 0):.3f}
- Structure Score: {comparison_result.get('structure_score', 0):.3f}
- Style Score: {comparison_result.get('style_score', 0):.3f}

SUGGESTIONS:
{chr(10).join('- ' + s for s in comparison_result.get('suggestions', []))}
{focused_areas_text}{chunk_scores_text}{anti_patterns_text}{score_trend_text}

MISSING ELEMENTS:
{json.dumps(comparison_result.get('missing_elements', {}), indent=2)}

CURRENT SKILLS (will be pruned after evolution):
{json.dumps(self._skills_for_prompt(), indent=2, ensure_ascii=False)[:3000]}

PDF DATA SUMMARY (first 2000 chars):
{pdf_data_summary[:2000]}

Analyze the failures and evolve the skills. You must output a JSON object with these keys:
1. "prompt_additions": list of strings - new instructions to add to the reconstruction prompt (max 3 items)
2. "css_templates": list of strings - new CSS snippets that should be included (max 2 items)
3. "rules": list of strings - hard rules the agent must follow (max 3 items)
4. "strategies": list of strings - high-level strategies for the next iteration (max 2 items)
5. "anti_patterns": list of strings - patterns that should be AVOIDED in future iterations (max 3 items)
6. "analysis": string - your analysis of what went wrong and what to improve

IMPORTANT: Only add skills that address SPECIFIC failures in the current iteration. Do NOT repeat or slightly rephrase existing skills. Quality over quantity - fewer but more impactful skills are better. Anti-patterns help the agent learn from mistakes.
Output ONLY valid JSON, no markdown."""

        messages = [
            Message(
                role="system",
                content="You are a skill evolution engine. Output only valid JSON. Be concise and focused.",
            ),
            Message(role="user", content=evolution_prompt),
        ]

        try:
            response = await self.llm.chat(messages, temperature=0.5)
            evolved = self._parse_evolution_response(response.content)

            if evolved:
                anti_patterns = evolved.get("anti_patterns", [])
                if anti_patterns:
                    self._apply_anti_patterns(anti_patterns, iteration)

                self._merge_skills(evolved, iteration)
                await self._consolidate_skills(iteration)
                self.memory.add_episodic({
                    "type": "evolution",
                    "iteration": iteration,
                    "scores": {
                        "overall": comparison_result.get("overall_score", 0),
                        "text": comparison_result.get("text_score", 0),
                        "structure": comparison_result.get("structure_score", 0),
                        "style": comparison_result.get("style_score", 0),
                    },
                    "new_skills": {
                        "prompt_additions": evolved.get("prompt_additions", []),
                        "rules": evolved.get("rules", []),
                        "strategies": evolved.get("strategies", []),
                    },
                    "anti_patterns": anti_patterns,
                    "analysis": evolved.get("analysis", ""),
                })
                logger.info(f"Skills evolved at iteration {iteration}: +{len(evolved.get('prompt_additions', []))} prompts, +{len(evolved.get('rules', []))} rules, +{len(anti_patterns)} anti-patterns")

        except Exception as e:
            logger.error(f"Skill evolution failed: {e}")

        return self.skills

    def _detect_anti_patterns(self, comparison_result: dict, iteration: int) -> list[str]:
        anti_patterns = []
        overall = comparison_result.get("overall_score", 0)
        text = comparison_result.get("text_score", 0)
        structure = comparison_result.get("structure_score", 0)
        style = comparison_result.get("style_score", 0)

        if iteration > 1 and overall < 0.5:
            anti_patterns.append("Score stuck below 0.5 - avoid regenerating entire document, focus on specific weak sections")

        if text < 0.4:
            anti_patterns.append("Text score critically low - do NOT skip or summarize content, preserve every word from the source")

        if structure < 0.4:
            missing_tables = comparison_result.get("missing_elements", {}).get("missing_tables", 0)
            missing_images = comparison_result.get("missing_elements", {}).get("missing_images", 0)
            if missing_tables > 0:
                anti_patterns.append(f"Missing {missing_tables} tables - do NOT convert tables to plain text, use proper <table> markup")
            if missing_images > 0:
                anti_patterns.append(f"Missing {missing_images} images - do NOT omit images, include all IMG_PLACEHOLDER references")

        if style < 0.4:
            anti_patterns.append("Style score very low - do NOT output bare HTML without CSS, always include comprehensive <style> block")

        focused_areas = comparison_result.get("focused_improvement_areas", [])
        if focused_areas and len(focused_areas) > len(comparison_result.get("chunk_scores", [])) * 0.6:
            anti_patterns.append("Most chunks are weak - avoid over-optimizing one aspect while neglecting others, balance text/structure/style")

        return anti_patterns

    def _apply_anti_patterns(self, anti_patterns: list[str], iteration: int):
        for ap in anti_patterns:
            existing = self.skills.get("anti_patterns", [])
            is_dup = any(
                (e.get("content", e) if isinstance(e, dict) else e).lower() == ap.lower()
                for e in existing
            )
            if not is_dup:
                existing.append({
                    "content": ap,
                    "layer": SkillLayer.CORE,
                    "created_at": datetime.now().isoformat(),
                    "iteration": iteration,
                })
            self.skills["anti_patterns"] = existing
        max_anti = 10
        if len(self.skills.get("anti_patterns", [])) > max_anti:
            self.skills["anti_patterns"] = self.skills["anti_patterns"][-max_anti:]

    def _skills_for_prompt(self) -> dict:
        result = {}
        for key in ["prompt_additions", "css_templates", "rules", "strategies"]:
            items = self.skills.get(key, [])
            if items:
                result[key] = [
                    item.get("content", item) if isinstance(item, dict) else item
                    for item in items
                ]
        return result

    def _parse_evolution_response(self, content: str) -> dict | None:
        content = content.strip()

        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass

        start = content.find("{")
        end = content.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(content[start : end + 1])
            except json.JSONDecodeError:
                pass

        import re
        json_pattern = re.compile(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', re.DOTALL)
        match = json_pattern.search(content)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        logger.warning(f"Failed to parse evolution response as JSON (length={len(content)})")
        return None

    def _merge_skills(self, evolved: dict, iteration: int):
        for key in ["prompt_additions", "css_templates", "rules", "strategies"]:
            new_items = evolved.get(key, [])
            existing = self.skills.get(key, [])
            for item in new_items:
                if not item:
                    continue
                skill_entry = {
                    "content": item,
                    "layer": SkillLayer.EPISODIC,
                    "created_at": datetime.now().isoformat(),
                    "iteration": iteration,
                    "hit_count": 0,
                }
                is_dup = False
                for ex in existing:
                    ex_content = ex.get("content", ex) if isinstance(ex, dict) else ex
                    if isinstance(ex_content, str) and isinstance(item, str):
                        if ex_content.strip().lower() == item.strip().lower():
                            is_dup = True
                            break
                        if len(ex_content) > 20 and len(item) > 20:
                            overlap = sum(1 for w in item.lower().split() if w in ex_content.lower())
                            total = len(item.split())
                            if total > 0 and overlap / total > 0.7:
                                is_dup = True
                                break
                if not is_dup:
                    existing.append(skill_entry)
            self.skills[key] = existing

        self.skills["iteration_history"].append({
            "iteration": iteration,
            "timestamp": datetime.now().isoformat(),
            "analysis": evolved.get("analysis", ""),
        })
        self.skills["evolved_at"] = datetime.now().isoformat()

    async def _consolidate_skills(self, iteration: int):
        for key in ["prompt_additions", "css_templates", "rules", "strategies"]:
            items = self.skills.get(key, [])
            max_count = MAX_CORE_SKILLS if key in ("rules",) else MAX_DOMAIN_SKILLS
            if len(items) <= max_count:
                continue

            items = self._deduplicate_skills(items, key)

            if len(items) > max_count:
                items = await self._llm_consolidate(items, key, iteration)

            self.skills[key] = items[:max_count]

    def _deduplicate_skills(self, items: list, category: str) -> list:
        unique = []
        for item in items:
            content = item.get("content", item) if isinstance(item, dict) else item
            is_duplicate = False
            content_lower = content.lower().strip() if isinstance(content, str) else str(content).lower()
            for existing in unique:
                ex_content = existing.get("content", existing) if isinstance(existing, dict) else existing
                ex_lower = ex_content.lower().strip() if isinstance(ex_content, str) else str(ex_content).lower()
                if content_lower == ex_lower:
                    is_duplicate = True
                    break
                if len(content_lower) > 20 and len(ex_lower) > 20:
                    overlap = sum(1 for w in content_lower.split() if w in ex_lower)
                    total = len(content_lower.split())
                    if total > 0 and overlap / total > 0.7:
                        is_duplicate = True
                        break
            if not is_duplicate:
                unique.append(item)
        return unique

    async def _llm_consolidate(self, items: list, category: str, iteration: int) -> list:
        category_names = {
            "prompt_additions": "prompt additions",
            "css_templates": "CSS templates",
            "rules": "rules",
            "strategies": "strategies",
        }
        max_count = MAX_CORE_SKILLS if category in ("rules",) else MAX_DOMAIN_SKILLS

        contents = []
        for item in items:
            c = item.get("content", item) if isinstance(item, dict) else item
            contents.append(c)

        prompt = f"""You are a skill pruning engine. There are currently {len(contents)} {category_names.get(category, category)} items, need to reduce to {max_count}.

Current items:
{json.dumps(contents, indent=2, ensure_ascii=False)[:4000]}

Please:
1. Merge semantically identical or highly similar items
2. Remove redundant or ineffective items
3. Keep the most valuable, specific items
4. Output no more than {max_count} items

Output as JSON array:
{{"consolidated": ["item 1", "item 2", ...]}}"""

        try:
            response = await self.llm.chat(
                [Message(role="user", content=prompt)],
                temperature=0.3,
            )
            content = response.content.strip()
            if content.startswith("```"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

            start = content.find("{")
            end = content.rfind("}")
            if start >= 0 and end > start:
                result = json.loads(content[start:end+1])
                consolidated = result.get("consolidated", [])
                if consolidated and len(consolidated) <= max_count:
                    logger.info(f"LLM consolidated {category}: {len(items)} -> {len(consolidated)}")
                    return [
                        {
                            "content": c,
                            "layer": SkillLayer.CORE,
                            "created_at": datetime.now().isoformat(),
                            "consolidated_from": len(items),
                        }
                        for c in consolidated
                    ]
        except Exception as e:
            logger.warning(f"LLM consolidation failed for {category}: {e}")

        return items[-max_count:]

    def load_skill(self, name: str):
        logger.info(f"Skill loading from disk is disabled ({name})")

    async def load_matching_skill(self, task_description: str) -> str | None:
        return None

    def get_skills_summary(self) -> dict:
        summary = {
            "prompt_additions_count": len(self.skills.get("prompt_additions", [])),
            "css_templates_count": len(self.skills.get("css_templates", [])),
            "rules_count": len(self.skills.get("rules", [])),
            "strategies_count": len(self.skills.get("strategies", [])),
            "evolution_count": len(self.skills.get("iteration_history", [])),
            "evolved_at": self.skills.get("evolved_at"),
        }
        summary.update(self.memory.get_stats())
        return summary
