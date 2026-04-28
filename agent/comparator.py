from __future__ import annotations

import logging
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any

from rapidfuzz import fuzz

from .universal_parser import DocumentData

logger = logging.getLogger(__name__)

@dataclass
class ChunkScore:
    chunk_index: int
    start_page: int
    end_page: int
    text_score: float
    structure_score: float
    style_score: float
    overall_score: float
    issues: list[str]

@dataclass
class ComparisonResult:
    overall_score: float
    text_score: float
    structure_score: float
    style_score: float
    details: dict[str, Any]
    suggestions: list[str]
    chunk_scores: list[ChunkScore] | None = None
    focused_improvement_areas: list[dict] | None = None

class Comparator:
    def __init__(self, config: dict | None = None, hybrid_llm=None):
        self.config = config or {}
        self.hybrid_llm = hybrid_llm
        weights = self.config.get("similarity_weights", {})
        self.text_weight = weights.get("text", 0.4)
        self.structure_weight = weights.get("structure", 0.3)
        self.style_weight = weights.get("style", 0.3)

    async def compare(
        self,
        document_data: DocumentData,
        html_content: str,
        iteration: int = 0,
        target_language: str = "",
        skip_semantic_llm: bool = False,
        progress_callback=None,
    ) -> tuple[ComparisonResult, str]:
        from bs4 import BeautifulSoup

        try:
            soup = BeautifulSoup(html_content, "lxml")
        except Exception:
            soup = None

        if progress_callback:
            await progress_callback("HTML解析完成", 1, 5)

        text_score, cleaned_html = await self._compute_text_similarity(
            document_data, html_content, target_language, skip_semantic_llm, soup
        )
        if progress_callback:
            await progress_callback("文本相似度计算完成", 2, 5)
        text_score = float(text_score)

        structure_score = self._compute_structure_similarity(document_data, soup)
        if progress_callback:
            await progress_callback("结构分析完成", 3, 5)

        style_score = self._compute_style_similarity(document_data, soup)
        if progress_callback:
            await progress_callback("样式评估完成", 4, 5)

        overall = (
            text_score * self.text_weight
            + structure_score * self.structure_weight
            + style_score * self.style_weight
        )

        suggestions = self._generate_suggestions(
            text_score, structure_score, style_score, document_data, cleaned_html, soup
        )
        if progress_callback:
            await progress_callback("建议生成完成", 5, 5)

        result = ComparisonResult(
            overall_score=overall,
            text_score=text_score,
            structure_score=structure_score,
            style_score=style_score,
            details={
                "iteration": iteration,
                "text_weight": self.text_weight,
                "structure_weight": self.structure_weight,
                "style_weight": self.style_weight,
            },
            suggestions=suggestions,
        )

        logger.info(
            f"Comparison iter={iteration}: "
            f"overall={overall:.3f} text={text_score:.3f} "
            f"struct={structure_score:.3f} style={style_score:.3f}"
        )
        return result, cleaned_html, soup

    async def _compute_text_similarity(self, document_data: DocumentData, html_content: str, target_language: str = "", skip_semantic_llm: bool = False, soup=None) -> tuple[float, str]:
        doc_text = document_data.text_content or ""

        if soup:
            html_text = soup.get_text(separator=" ", strip=True)
        else:
            from bs4 import BeautifulSoup
            try:
                soup = BeautifulSoup(html_content, "lxml")
                html_text = soup.get_text(separator=" ", strip=True)
            except Exception:
                html_text = html_content

        if not doc_text or not html_text:
            return 0.0, html_content

        if target_language and target_language != "en" and not skip_semantic_llm:
            return await self._compute_semantic_similarity(doc_text, html_text, target_language)

        if target_language and target_language != "en":
            return self._language_consistency_score(html_text, target_language), html_content

        return self._fast_text_similarity(doc_text, html_text), html_content

    def _language_consistency_score(self, html_text: str, target_language: str) -> float:
        """检测HTML文本是否使用了目标语言"""
        import re

        lang_scripts = {
            "zh-CN": r'[\u4e00-\u9fff\u3400-\u4dbf]',
            "zh-TW": r'[\u4e00-\u9fff\u3400-\u4dbf]',
            "ja": r'[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fff]',
            "ko": r'[\uac00-\ud7af\u1100-\u11ff]',
            "fr": r'[àâäéèêëïîôùûüÿçœæ]',
            "de": r'[äöüßÄÖÜ]',
            "es": r'[áéíóúüñÁÉÍÓÚÜÑ]',
        }

        script_pattern = lang_scripts.get(target_language)
        if not script_pattern:
            return 0.5

        sentences = [s.strip() for s in html_text.replace('\n', '。').split('。') if len(s.strip()) > 5]
        if not sentences:
            return 0.5

        sample_size = min(50, len(sentences))
        import random
        random.seed(42)
        sampled = random.sample(sentences, sample_size)

        target_count = sum(1 for s in sampled if re.search(script_pattern, s))
        language_score = target_count / sample_size

        english_pattern = r'[A-Za-z]{3,}'
        english_count = sum(1 for s in sampled if re.search(english_pattern, s) and not re.search(script_pattern, s))
        english_ratio = english_count / sample_size

        score = language_score * 0.8 + (1 - english_ratio) * 0.2
        return min(max(score, 0.0), 1.0)

    def _fast_text_similarity(self, doc_text: str, html_text: str) -> float:
        """快速文本相似度计算 - 使用采样和哈希算法"""
        max_len = 5000

        if len(doc_text) > max_len or len(html_text) > max_len:
            doc_sample = doc_text[:max_len]
            html_sample = html_text[:max_len]

            ratio = fuzz.ratio(doc_sample, html_sample) / 100.0

            doc_sentences = [s.strip() for s in doc_text.replace('\n', '。').split('。') if len(s.strip()) > 10]
            html_sentences = [s.strip() for s in html_text.replace('\n', '。').split('。') if len(s.strip()) > 10]

            if doc_sentences and html_sentences:
                sample_size = min(20, len(doc_sentences), len(html_sentences))
                import random
                random.seed(42)
                doc_sample_sentences = random.sample(doc_sentences, sample_size)
                match_count = sum(1 for s in doc_sample_sentences if any(fuzz.ratio(s, hs) > 70 for hs in html_sentences[:50]))
                sentence_score = match_count / sample_size
                return ratio * 0.6 + sentence_score * 0.4

            return ratio

        ratio = fuzz.ratio(doc_text, html_text) / 100.0
        partial_ratio = fuzz.partial_ratio(doc_text, html_text) / 100.0
        return ratio * 0.6 + partial_ratio * 0.4

    async def _compute_semantic_similarity(self, source_text: str, target_text: str, target_language: str) -> tuple[float, str]:
        lang_names = {
            "zh-CN": "简体中文", "zh-TW": "繁體中文", "ja": "日本語",
            "ko": "한국어", "fr": "Français", "de": "Deutsch", "es": "Español",
        }
        lang_name = lang_names.get(target_language, target_language)

        if not self.hybrid_llm:
            logger.warning("No hybrid_llm available for semantic similarity, falling back to fuzz")
            return self._fuzz_similarity(source_text, target_text)

        prompt = f"""请同时完成两个任务：

任务1：清理文本 - 从以下目标文本中移除所有英文思维链、推理过程、思考内容（如 "Let me think...", "首先", "其次", "因此", "所以", 括号内的推理说明等）。只保留正式的HTML内容和翻译后的{lang_name}文本。

任务2：评估语义相似度 - 评估清理后的目标文本与原文的语义相似度（0-100分）。

原文（英文）：
{source_text[:1500]}

目标文本（可能包含思维链）：
{target_text[:1500]}

请按以下格式输出（只输出这两行，不要其他内容）：
SCORE: [数字0-100]
CLEANED: [清理后的{lang_name}文本，只保留HTML内容和翻译内容，去掉所有思维链]

示例输出格式：
SCORE: 85
CLEANED: <p>培训内容涵盖以下几个方面：</p><p>第一部分介绍基本概念。</p>
"""

        try:
            response = await self.hybrid_llm.chat_text_only([
                {"role": "user", "content": prompt}
            ], temperature=0.1)
            content = response.content.strip()

            import re
            score_match = re.search(r'SCORE:\s*(\d+)', content)
            cleaned_match = re.search(r'CLEANED:\s*(.*)', content, re.DOTALL)

            if score_match:
                score = int(score_match.group(1))
                score_float = min(max(score / 100.0, 0.0), 1.0)
            else:
                logger.warning(f"Could not parse semantic score from: {content[:200]}")
                score_float, _ = self._fuzz_similarity(source_text, target_text)

            cleaned_text = cleaned_match.group(1).strip() if cleaned_match else target_text

            logger.info(f"Semantic similarity: {score_float:.3f}, cleaned text length: {len(cleaned_text)}")
            return score_float, cleaned_text

        except Exception as e:
            logger.error(f"Semantic similarity computation failed: {e}")
            fuzz_result = self._fuzz_similarity(source_text, target_text)
            return fuzz_result[0], target_text

    def _fuzz_similarity(self, source_text: str, target_text: str) -> tuple[float, str]:
        ratio = fuzz.ratio(source_text, target_text) / 100.0
        partial_ratio = fuzz.partial_ratio(source_text, target_text) / 100.0
        token_sort_ratio = fuzz.token_sort_ratio(source_text, target_text) / 100.0
        return ratio * 0.4 + partial_ratio * 0.3 + token_sort_ratio * 0.3, target_text

    def _compute_structure_similarity(self, document_data: DocumentData, soup) -> float:
        scores: list[float] = []

        if soup is None:
            return 0.0

        total_tables = len(document_data.tables)
        html_tables = len(soup.find_all("table"))
        if total_tables > 0:
            table_score = min(html_tables / total_tables, 1.0)
            scores.append(table_score)

        total_images = len(document_data.images)
        html_images = len(soup.find_all("img"))
        if total_images > 0:
            image_score = min(html_images / total_images, 1.0)
            scores.append(image_score)

        headings = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
        if headings:
            heading_score = min(len(headings) / 5, 1.0)
        else:
            doc_text = document_data.text_content or ""
            has_headings_in_doc = any(line.strip().isupper() and len(line.strip()) > 3 for line in doc_text.split("\n"))
            heading_score = 0.5 if has_headings_in_doc else 0.7
        scores.append(heading_score)

        paragraphs = soup.find_all("p")
        if paragraphs:
            para_score = min(len(paragraphs) / 10, 1.0)
        else:
            text_len = len(document_data.text_content or "")
            para_score = 0.3 if text_len > 100 else 0.6
        scores.append(para_score)

        lists = soup.find_all(["ul", "ol"])
        list_score = 0.5 if lists else 0.3
        scores.append(list_score)

        return sum(scores) / len(scores) if scores else 0.5

    def _compute_style_similarity(self, document_data: DocumentData, soup) -> float:
        if soup is None:
            return 0.0

        scores: list[float] = []

        style_tags = soup.find_all("style")
        css_link_tags = soup.find_all("link", rel="stylesheet")

        has_style_tag = len(style_tags) > 0
        has_css_link = len(css_link_tags) > 0

        font_size_count = 0
        color_count = 0
        layout_props = 0
        inline_style_count = 0

        for tag in soup.find_all(True):
            style = tag.get("style", "")
            if style:
                inline_style_count += 1
            if "font-size" in style:
                font_size_count += 1
            if "color" in style:
                color_count += 1
            for prop in ["margin", "padding", "width", "display", "flex", "grid"]:
                if prop in style:
                    layout_props += 1

        has_inline_styles = inline_style_count > 0

        if has_style_tag:
            style_content = " ".join(tag.get_text() for tag in style_tags)
            css_properties_count = sum([
                style_content.count("font-family"),
                style_content.count("font-size"),
                style_content.count("margin"),
                style_content.count("padding"),
                style_content.count("color"),
                style_content.count("background"),
                style_content.count("width"),
                style_content.count("line-height"),
            ])
            css_richness = min(css_properties_count / 8, 1.0)
            scores.append(0.5 + 0.25 * css_richness)
        elif has_inline_styles or has_css_link:
            scores.append(0.5)
        else:
            scores.append(0.4)

        if font_size_count > 0:
            size_score = 0.5 + 0.15 * min(font_size_count / 3, 1.0)
        else:
            size_score = 0.45 if has_style_tag else 0.35
        scores.append(size_score)

        if color_count > 0:
            color_score = 0.5 + 0.15 * min(color_count / 2, 1.0)
        else:
            color_score = 0.45 if has_style_tag else 0.35
        scores.append(color_score)

        if layout_props > 0:
            layout_score = 0.5 + 0.15 * min(layout_props / 4, 1.0)
        else:
            layout_score = 0.45 if has_style_tag else 0.35
        scores.append(layout_score)

        return sum(scores) / len(scores) if scores else 0.4

    def _generate_suggestions(
        self,
        text_score: float,
        structure_score: float,
        style_score: float,
        document_data: DocumentData,
        html_content: str,
        soup=None,
    ) -> list[str]:
        suggestions = []

        if text_score < 0.8:
            missing_text = self._find_missing_text_phrases(document_data, html_content, soup)
            if missing_text:
                suggestions.append(f"Missing text detected: '{missing_text[:50]}...' - Ensure this content appears in the HTML.")
            else:
                suggestions.append("Text content is incomplete. Verify all paragraphs and sentences from the PDF are rendered.")

        if structure_score < 0.7:
            if soup is None:
                from bs4 import BeautifulSoup
                try:
                    soup = BeautifulSoup(html_content, "lxml")
                except Exception:
                    soup = None

            total_tables = len(document_data.tables)
            total_images = len(document_data.images)
            html_tables = len(soup.find_all("table")) if soup else 0
            html_images = len(soup.find_all("img")) if soup else 0

            if total_tables > 0 and html_tables < total_tables:
                suggestions.append(f"Tables incomplete: PDF has {total_tables} tables, HTML has {html_tables}. Add missing table structures.")
            elif total_tables > 0 and html_tables >= total_tables:
                suggestions.append("Tables appear complete.")

            if total_images > 0 and html_images < total_images:
                suggestions.append(f"Images incomplete: PDF has {total_images} images, HTML has {html_images}. Include all images with proper placement.")
            elif total_images > 0 and html_images >= total_images:
                suggestions.append("Image count looks correct, but quality may need verification.")

            headings = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]) if soup else []
            if not headings:
                suggestions.append("No heading structure detected. Add hierarchical headings (H1, H2, H3) to organize content.")
            else:
                h1_count = len(soup.find_all("h1")) if soup else 0
                if h1_count == 0:
                    suggestions.append("Missing H1 heading. Every document should have one main title.")
                elif h1_count > 1:
                    suggestions.append(f"Multiple H1 headings ({h1_count}) detected. Consider using H2 for subsections.")

            lists = soup.find_all(["ul", "ol"]) if soup else []
            doc_text = document_data.text_content or ""
            doc_has_lists = any(c in doc_text for c in ['•', '·', '-', '*', '1.', '2.', '3.'])
            if doc_has_lists and not lists:
                suggestions.append("Document appears to have lists but none detected in HTML. Convert bullet points/numbered items to <ul> or <ol>.")

        if style_score < 0.7:
            if soup is None:
                from bs4 import BeautifulSoup
                try:
                    soup = BeautifulSoup(html_content, "lxml")
                except Exception:
                    soup = None

            if soup:
                style_tags = soup.find_all("style")
                inline_styles = [tag for tag in soup.find_all(True) if tag.get("style")]
                if not style_tags and not inline_styles:
                    suggestions.append("No CSS styles found. Add <style> block with font-family, font-size, colors, margins, and layout properties.")
                else:
                    style_text = " ".join(tag.get_text() for tag in style_tags) if style_tags else ""
                    missing_props = []
                    for prop in ["font-size", "color", "margin", "padding"]:
                        if prop not in style_text and not inline_styles:
                            missing_props.append(prop)
                    if missing_props:
                        suggestions.append(f"CSS incomplete: missing properties like {', '.join(missing_props)}. Add them to improve visual fidelity.")

        if text_score > 0.9 and structure_score > 0.8 and style_score > 0.8:
            suggestions.append("Quality is high. Focus on fine-tuning: spacing consistency, text alignment, and image positioning.")

        if not suggestions:
            suggestions.append("No major issues detected. Consider testing in different browsers for cross-compatibility.")

        return suggestions[:5]

    def _find_missing_text_phrases(self, document_data: DocumentData, html_content: str, soup=None) -> str:
        if soup:
            html_text = soup.get_text(separator=" ", strip=True).lower()
        else:
            from bs4 import BeautifulSoup
            try:
                soup2 = BeautifulSoup(html_content, "lxml")
                html_text = soup2.get_text(separator=" ", strip=True).lower()
            except Exception:
                html_text = html_content.lower()

        doc_text = document_data.text_content or ""
        doc_words = doc_text.split()

        if len(doc_words) < 10:
            return ""

        sample_phrases = doc_words[:20] + doc_words[-20:] if len(doc_words) > 40 else doc_words
        for phrase in sample_phrases:
            if len(phrase) > 5 and phrase.lower() not in html_text:
                return phrase
        return ""

    def extract_missing_elements(self, document_data: DocumentData, html_content: str, soup=None) -> dict:
        if soup is None:
            from bs4 import BeautifulSoup
            try:
                soup = BeautifulSoup(html_content, "lxml")
            except Exception:
                return {"missing_text": [], "missing_tables": 0, "missing_images": 0}

        html_text = soup.get_text(separator=" ", strip=True).lower()
        doc_text = document_data.text_content or ""

        missing_text = []
        # 简化处理，只检查一些关键词
        words = doc_text.split()
        for word in words[:50]:  # 只检查前50个词
            if len(word) > 5 and word.lower() not in html_text:
                missing_text.append(word)

        html_tables = len(soup.find_all("table"))
        doc_tables = len(document_data.tables)

        html_images = len(soup.find_all("img"))
        doc_images = len(document_data.images)

        return {
            "missing_text": missing_text[:20],
            "missing_tables": max(0, doc_tables - html_tables),
            "missing_images": max(0, doc_images - html_images),
        }

    async def evaluate_with_vision(self, document_data: DocumentData, html: str, hybrid_llm) -> dict:
        if not hybrid_llm or not hybrid_llm.has_vision():
            return {}

        from .llm_adapter import Message

        doc_images = document_data.images or []
        if not doc_images:
            return {"style_score": 0.5, "quality_score": 0.5, "missing_elements": {}}

        sample_images = []
        for i, img in enumerate(doc_images[:5]):
            if "base64" in img and img.get("type"):
                sample_images.append(img)

        if sample_images:
            return await self._evaluate_with_real_images(document_data, html, hybrid_llm, sample_images)

        return await self._evaluate_text_only_vision(document_data, html, hybrid_llm, doc_images)

    async def _evaluate_with_real_images(
        self,
        document_data: DocumentData,
        html: str,
        hybrid_llm,
        sample_images: list[dict],
    ) -> dict:
        from .llm_adapter import Message

        try:
            first_image = sample_images[0]
            image_base64 = first_image["base64"]
            image_type = first_image.get("type", "png")

            prompt = f"""请分析这张原始文档页面的截图，然后评估以下HTML重建代码的质量。

原始文档共有 {document_data.page_count} 页，包含 {len(document_data.images or [])} 张图片。

请从以下维度评估HTML重建质量：
1. layout_score (0-1): 布局还原度 - HTML的布局是否与原文档图片中的布局相似？
2. style_score (0-1): 样式还原度 - 字体、颜色、间距等样式是否与原文档相似？
3. position_score (0-1): 元素位置 - 图片、表格、文字块的位置是否与原文档对应？
4. text_completeness (0-1): 文本完整性 - 文本内容是否完整保留？
5. overall_quality (0-1): 整体质量

请以JSON格式返回：
{{
  "layout_score": 0.85,
  "style_score": 0.90,
  "position_score": 0.80,
  "text_completeness": 0.88,
  "overall_quality": 0.85,
  "missing_elements": ["缺失的元素描述"],
  "issues": ["发现的具体问题"],
  "improvement_suggestions": ["改进建议"]
}}
注意：分数是0到1之间的浮点数。"""

            html_snippet = html[:3000] if len(html) > 3000 else html
            prompt += f"\n\nHTML代码片段（前3000字符）：\n```html\n{html_snippet}\n```"

            response = await hybrid_llm.chat_with_image_analysis(
                text_message=prompt,
                image_data=image_base64,
                system_prompt="You are an expert document reconstruction quality assessor. Analyze the original document image and evaluate the HTML reconstruction quality. Output only valid JSON.",
            )
            content = response.content

            return self._parse_vision_response(content)

        except Exception as e:
            logger.warning(f"Real image vision evaluation failed, falling back to text-only: {e}")
            return await self._evaluate_text_only_vision(document_data, html, hybrid_llm, document_data.images or [])

    async def _evaluate_text_only_vision(
        self,
        document_data: DocumentData,
        html: str,
        hybrid_llm,
        doc_images: list,
    ) -> dict:
        from .llm_adapter import Message

        prompt = f"""请评估以下HTML重建文档的质量。

原始文档包含 {len(doc_images)} 张图片，{document_data.page_count} 页。

请评估：
1. layout_score (0-1): 布局还原度
2. style_score (0-1): 样式还原度
3. position_score (0-1): 元素位置准确度
4. text_completeness (0-1): 文本完整性
5. overall_quality (0-1): 整体质量

请以JSON格式返回：
{{
  "layout_score": 0.85,
  "style_score": 0.90,
  "position_score": 0.80,
  "text_completeness": 0.88,
  "overall_quality": 0.85,
  "missing_elements": [],
  "issues": []
}}"""

        messages = [Message(role="user", content=prompt)]

        try:
            response = await hybrid_llm.chat_text_only(messages, temperature=0.1)
            return self._parse_vision_response(response.content)
        except Exception as e:
            logger.warning(f"Text-only vision evaluation failed: {e}")
            return {"style_score": 0.5, "quality_score": 0.5, "missing_elements": {}}

    def _parse_vision_response(self, content: str) -> dict:
        import json as json_module

        def _safe_parse_score(value, default=0.5):
            if isinstance(value, float):
                return max(0.0, min(1.0, value))
            if isinstance(value, int):
                return max(0.0, min(1.0, float(value)))
            if isinstance(value, str):
                try:
                    cleaned = re.sub(r'[^0-9.\-]', '', value.strip())
                    if '-' in cleaned and cleaned.count('-') == 1 and cleaned.index('-') > 0:
                        cleaned = cleaned.split('-')[0]
                    return max(0.0, min(1.0, float(cleaned)))
                except:
                    pass
            return default

        try:
            json_match = re.search(r'\{[^{}]*"[^"]*"\s*:\s*[^{}]*\}', content, re.DOTALL)
            if json_match:
                start = content.rfind('{')
                end = content.rfind('}') + 1
                result = json_module.loads(content[start:end])
                return {
                    "style_score": _safe_parse_score(result.get("overall_quality", result.get("style_score", 0.5))),
                    "quality_score": _safe_parse_score(result.get("overall_quality", 0.5)),
                    "layout_score": _safe_parse_score(result.get("layout_score", 0.5)),
                    "position_score": _safe_parse_score(result.get("position_score", 0.5)),
                    "text_completeness": _safe_parse_score(result.get("text_completeness", 0.5)),
                    "missing_elements": result.get("missing_elements", []),
                    "issues": result.get("issues", []),
                    "improvement_suggestions": result.get("improvement_suggestions", []),
                }
            else:
                logger.warning(f"Could not parse vision evaluation response: {content[:200]}")
                return {"style_score": 0.5, "quality_score": 0.5, "missing_elements": {}}
        except Exception as e:
            logger.warning(f"Vision response parsing failed: {e}")
            return {"style_score": 0.5, "quality_score": 0.5, "missing_elements": {}}

    def compute_chunk_scores(
        self,
        document_data: DocumentData,
        html_content: str,
        chunk_size: int = 3,
    ) -> list[ChunkScore]:
        from bs4 import BeautifulSoup

        try:
            soup = BeautifulSoup(html_content, "lxml")
        except Exception:
            soup = None

        total_pages = document_data.page_count
        chunk_scores: list[ChunkScore] = []

        for chunk_start in range(0, total_pages, chunk_size):
            chunk_end = min(chunk_start + chunk_size, total_pages)
            chunk_idx = chunk_start // chunk_size

            chunk_pages = document_data.pages[chunk_start:chunk_end]
            if not chunk_pages:
                continue

            chunk_doc_text = "\n".join(p.get("text", "") for p in chunk_pages)
            chunk_tables = []
            chunk_images = []
            for p in chunk_pages:
                chunk_tables.extend(p.get("tables", []))
                chunk_images.extend(p.get("images", []))

            issues: list[str] = []

            if soup:
                all_text = soup.get_text(separator=" ", strip=True).lower()
            else:
                all_text = html_content.lower()

            if chunk_doc_text.strip():
                chunk_words = [w for w in chunk_doc_text.split() if len(w) > 3]
                if chunk_words:
                    sample_size = min(15, len(chunk_words))
                    import random
                    random.seed(42 + chunk_idx)
                    sample_words = random.sample(chunk_words, sample_size)
                    found = sum(1 for w in sample_words if w.lower() in all_text)
                    text_score = found / sample_size
                else:
                    text_score = 0.5
            else:
                text_score = 0.7

            if text_score < 0.6:
                issues.append(f"Pages {chunk_start+1}-{chunk_end}: significant text content missing")

            struct_score = 0.5
            if chunk_tables and soup:
                html_tables = soup.find_all("table")
                table_ratio = min(len(html_tables) / max(len(document_data.tables), 1), 1.0)
                struct_score = table_ratio
                if table_ratio < 0.5:
                    issues.append(f"Pages {chunk_start+1}-{chunk_end}: tables missing or incomplete")
            elif not chunk_tables:
                struct_score = 0.7

            if chunk_images and soup:
                html_images = soup.find_all("img")
                image_ratio = min(len(html_images) / max(len(document_data.images), 1), 1.0)
                if image_ratio < 0.5:
                    issues.append(f"Pages {chunk_start+1}-{chunk_end}: images missing")
                    struct_score *= 0.8

            style_score = 0.5
            if soup:
                style_tags = soup.find_all("style")
                inline_styles = [t for t in soup.find_all(True) if t.get("style")]
                if style_tags or inline_styles:
                    style_score = 0.6
                else:
                    issues.append(f"Pages {chunk_start+1}-{chunk_end}: no CSS styling detected")

            overall = text_score * self.text_weight + struct_score * self.structure_weight + style_score * self.style_weight

            chunk_scores.append(ChunkScore(
                chunk_index=chunk_idx,
                start_page=chunk_start + 1,
                end_page=chunk_end,
                text_score=text_score,
                structure_score=struct_score,
                style_score=style_score,
                overall_score=overall,
                issues=issues,
            ))

        return chunk_scores

    def identify_focused_improvement_areas(
        self,
        chunk_scores: list[ChunkScore],
        threshold: float = 0.7,
    ) -> list[dict]:
        weak_chunks = [cs for cs in chunk_scores if cs.overall_score < threshold]
        if not weak_chunks:
            return []

        areas = []
        for cs in weak_chunks:
            weakest_aspect = "text"
            weakest_score = cs.text_score
            if cs.structure_score < weakest_score:
                weakest_aspect = "structure"
                weakest_score = cs.structure_score
            if cs.style_score < weakest_score:
                weakest_aspect = "style"
                weakest_score = cs.style_score

            areas.append({
                "chunk_index": cs.chunk_index,
                "start_page": cs.start_page,
                "end_page": cs.end_page,
                "overall_score": cs.overall_score,
                "weakest_aspect": weakest_aspect,
                "weakest_score": weakest_score,
                "issues": cs.issues,
                "priority": 1.0 - cs.overall_score,
            })

        areas.sort(key=lambda a: a["priority"], reverse=True)
        return areas
