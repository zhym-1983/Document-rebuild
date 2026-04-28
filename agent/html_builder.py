from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from typing import Any

from .llm_adapter import LLMAdapter, Message
from .universal_parser import DocumentData
from .performance_optimizer import PerformanceOptimizer

logger = logging.getLogger(__name__)

class HTMLBuilder:
    def __init__(self, llm: LLMAdapter, config: dict | None = None):
        self.llm = llm
        self.config = config or {}
        self.seamless_image_stitch = self.config.get("seamless_image_stitch", True)
        self._system_prompt = self._build_system_prompt()
        self._progress_callback: callable | None = None
        self._target_language: str = ""
        self.optimizer = PerformanceOptimizer(self.config)
        self._previous_chunk_scores: dict[int, float] = {}

    def set_progress_callback(self, callback: callable | None):
        self._progress_callback = callback

    def _report_progress(self, activity: str, current: int = 0, total: int = 0):
        logger.info(f"[Progress] {activity} ({current}/{total})")
        if self._progress_callback:
            try:
                self._progress_callback(activity, current, total)
            except Exception:
                pass

    def _get_language_instruction(self, lang_code: str) -> str:
        lang_map = {
            "zh-CN": {
                "name": "简体中文",
                "native": "简体中文",
                "instruction": "HTML输出中的所有文本内容必须使用简体中文编写，包括标题、段落、标签、说明文字、表格标题和其他所有可见文本。禁止出现任何英文或其他语言的文本。",
                "examples": "Training→培训, Introduction→介绍, Chapter→章节, Page→页面, Specifications→规格参数, Features→特性, Product→产品",
            },
            "zh-TW": {
                "name": "繁體中文",
                "native": "繁體中文",
                "instruction": "HTML輸出中的所有文本內容必須使用繁體中文編寫，包括標題、段落、標籤、說明文字、表格標題和其他所有可見文本。禁止出現任何英文或其他語言的文本。",
                "examples": "Training→培訓, Introduction→介紹, Chapter→章節, Page→頁面",
            },
            "en": {
                "name": "English",
                "native": "English",
                "instruction": "ALL text content in the HTML must be written in English. Translate any non-English text to standard English equivalents.",
                "examples": "培训→Training, 介绍→Introduction, 章节→Chapter",
            },
            "ja": {
                "name": "日本語",
                "native": "日本語",
                "instruction": "HTML出力のすべてのテキストコンテンツは日本語（日本語）で記述する必要があります。見出し、段落、ラベル、説明文、テーブルヘッダー、およびその他のすべての表示テキストを含みます。英語またはその他の言語のテキストを表示することは禁止されています。",
                "examples": "培训→トレーニング, 介绍→紹介, 章节→章",
            },
            "ko": {
                "name": "한국어",
                "native": "한국어",
                "instruction": "HTML 출력의 모든 텍스트 콘텐츠는 한국어(한국어)로 작성해야 합니다. 제목, 단락, 레이블, 설명 문구, 테이블 헤더 및 기타 모든 표시 텍스트를 포함합니다. 영어 또는 기타 언어의 텍스트 표시를 금지합니다.",
                "examples": "培训→교육, 介绍→소개, 章节→장",
            },
            "fr": {
                "name": "Français",
                "native": "Français",
                "instruction": "TOUT le contenu textuel du HTML doit être rédigé en français. Cela inclut les titres, paragraphes, étiquettes, légendes, en-têtes de tableaux et tout autre texte visible. L'affichage de texte en anglais ou dans d'autres langues est interdit.",
                "examples": "Training→Formation, Introduction→Introduction",
            },
            "de": {
                "name": "Deutsch",
                "native": "Deutsch",
                "instruction": "ALLE Textinhalte im HTML müssen auf Deutsch verfasst sein. Dies umfasst Überschriften, Absätze, Beschriftungen, Beschreibungen, Tabellenüberschriften und alle anderen sichtbaren Texte. Die Anzeige von Text in Englisch oder anderen Sprachen ist verboten.",
                "examples": "Training→Schulung, Introduction→Einführung",
            },
            "es": {
                "name": "Español",
                "native": "Español",
                "instruction": "TODO el contenido de texto en el HTML debe estar redactado en español. Esto incluye títulos, párrafos, etiquetas, leyendas, encabezados de tablas y cualquier otro texto visible. Se prohíbe mostrar texto en inglés u otros idiomas.",
                "examples": "Training→Capacitación, Introduction→Introducción",
            },
        }

        if lang_code in lang_map:
            info = lang_map[lang_code]
            return f"""╔══════════════════════════════════════════════════════════════════════════════╗
║                    关键语言要求 - {info['native']}                              ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ 这是最重要的规则 - 不遵守将导致任务完全失败                                    ║
║                                                                              ║
║ {info['instruction'][:70]:<74} ║
║ {info['instruction'][70:140]:<74} ║
║ {info['instruction'][140:210]:<74} ║
║                                                                              ║
║ 翻译示例: {info['examples'][:60]:<62} ║
║ {info['examples'][60:120]:<74} ║
║                                                                              ║
║ ⚠️  HTML输出中的每个单词都必须使用 {info['native']:<14} ⚠️  ║
║ ⚠️  禁止混用语言 - 输出必须100%使用 {info['native']:<14} ⚠️  ║
║ ⚠️  禁止保留任何英文或其他语言的文本 ⚠️                               ║
╚══════════════════════════════════════════════════════════════════════════════╝"""
        return ""

    def _build_system_prompt(self) -> str:
        return """You are an HTML/CSS code generator. You receive document data and output ONLY raw HTML code. Nothing else.

ABSOLUTE RULES - VIOLATION CAUSES FAILURE:
1. Output ONLY HTML code starting with <!DOCTYPE html>
2. NEVER output thinking, analysis, planning, commentary, or explanatory text
3. NEVER output text like "Let me...", "I need to...", "The user wants...", "Here is...", "I will..."
4. NEVER output markdown formatting like **Page 1:** or - Contains...
5. NEVER describe what you are going to do - just do it in HTML
6. Your entire output must be valid HTML that a browser can render

HTML RECONSTRUCTION RULES:
1. Preserve ALL text content - every word, number, and punctuation mark
2. Match the visual layout - font sizes, colors, margins, alignment
3. Reconstruct tables with proper <table>, <thead>, <tbody>, <tr>, <th>, <td>
4. Use semantic HTML5 elements (header, main, section, article, etc.)
5. Create self-contained HTML with embedded CSS in <style> block
6. Font sizes: convert pt to px (1pt ≈ 1.333px)
7. Page breaks: use CSS page-break-after

IMAGE RULES:
- Use IMG_PLACEHOLDER_xxx values from document data as src attributes
- NEVER leave src empty or invent placeholder names
- Document data lists N images → HTML must have exactly N <img> tags
- Images must appear in the SAME ORDER as listed in document data (page 1 first, then page 2, etc.)
- For large images split across pages, maintain top-to-bottom order within each page
- NEVER insert text, tables, or other content between consecutive images from the same source
- Keep images contiguous with no gaps or margins between them

OUTPUT FORMAT:
Start with <!DOCTYPE html> and end with </html>. Nothing before. Nothing after."""

    def _validate_language(self, html: str, target_language: str) -> tuple[bool, list[str]]:
        """验证HTML输出是否使用目标语言，返回(是否通过, 错误列表)"""
        if not target_language or target_language == "en":
            return True, []

        errors = []

        # 检测HTML标签内的英文文本
        english_patterns = [
            r'<(?:p|div|span|h[1-6]|td|th|li|dt|dd|a|title)[^>]*>([A-Za-z]{3,})[^<]*</(?:p|div|span|h[1-6]|td|th|li|dt|dd|a)>',
            r'<(?:p|div|span|h[1-6]|td|th|li)[^>]*>([^<]{5,50})</(?:p|div|span|h[1-6]|td|th|li)>',
        ]

        # 常见误翻译的英文单词
        common_english = [
            'Training', 'Introduction', 'Chapter', 'Page', 'Specifications', 'Features',
            'Product', 'Table', 'Figure', 'Section', 'Content', 'Title', 'Description',
            'Overview', 'Summary', 'Conclusion', 'Appendix', 'Index', 'Reference',
            'Note', 'Warning', 'Caution', 'Important', 'Please', 'Click',
            'Select', 'Options', 'Settings', 'Cancel', 'OK', 'Apply', 'Save',
        ]

        for pattern in english_patterns:
            matches = re.findall(pattern, html, re.IGNORECASE)
            for match in matches:
                # 检查是否包含常见英文单词
                for eng_word in common_english:
                    if eng_word.lower() in match.lower():
                        errors.append(f"发现未翻译的英文文本: '{match}'")
                        break

        return len(errors) == 0, errors

    def _generate_language_error_prompt(self, target_language: str, errors: list[str]) -> str:
        """生成语言错误提示"""
        lang_names = {
            "zh-CN": "简体中文", "zh-TW": "繁體中文", "en": "English",
            "ja": "日本語", "ko": "한국어", "fr": "Français",
            "de": "Deutsch", "es": "Español",
        }
        lang_name = lang_names.get(target_language, target_language)

        error_details = "\n".join([f"  - {e}" for e in errors[:5]])
        if len(errors) > 5:
            error_details += f"\n  ... 还有 {len(errors) - 5} 个错误"

        return f"""╔══════════════════════════════════════════════════════════════════════════════╗
║                    语言验证失败 - 紧急修复                              ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ 您的HTML输出包含未翻译的英文文本：                                         ║
║                                                                              ║
║ {error_details:<74} ║
║                                                                              ║
║ ⚠️  这是强制要求 - 必须将所有文本翻译为 {lang_name:<14} ⚠️               ║
║ ⚠️  每个标题、段落、标签、说明文字、表格标题都必须使用 {lang_name:<10} ⚠️  ║
║ ⚠️  禁止出现任何英文或其他语言的文本 ⚠️                               ║
║                                                                              ║
║ 请立即修复以上问题，输出修复后的完整HTML代码。                           ║
║ 不要解释，不要分析，只输出HTML。                                          ║
╚══════════════════════════════════════════════════════════════════════════════╝"""

    async def build_html(
        self,
        document_data: DocumentData,
        skills: dict | None = None,
        previous_html: str | None = None,
        comparison_feedback: dict | None = None,
        target_language: str = "",
    ) -> str:
        enhanced_prompt = self._system_prompt
        self._target_language = target_language

        if target_language:
            lang_instruction = self._get_language_instruction(target_language)
            enhanced_prompt = lang_instruction + "\n\n" + enhanced_prompt
            logger.info(f"Added language instruction for: {target_language}")
        else:
            logger.info("No target language specified, skipping language conversion")

        if target_language:
            lang_names = {
                "zh-CN": "简体中文", "zh-TW": "繁體中文", "en": "English",
                "ja": "日本語", "ko": "한국어", "fr": "Français",
                "de": "Deutsch", "es": "Español",
            }
            lang_name = lang_names.get(target_language, target_language)
            enhanced_prompt += f"""

════════════════════════════════════════════════════════════════════════════════
⚠️  CRITICAL REMINDER: The above language requirement is MANDATORY.           ║
║  ALL text in your HTML output must be in {lang_name}.                     ║
║  The skills/instructions below are for guidance only - translate them too. ║
╚════════════════════════════════════════════════════════════════════════════════
"""
        if skills and skills.get("prompt_additions"):
            items = [s.get("content", s) if isinstance(s, dict) else s for s in skills["prompt_additions"][-5:]]
            enhanced_prompt += "\n\nEVOLVED SKILLS:\n" + "\n".join(items)

        if target_language:
            lang_names = {
                "zh-CN": "简体中文", "zh-TW": "繁體中文", "en": "English",
                "ja": "日本語", "ko": "한국어", "fr": "Français",
                "de": "Deutsch", "es": "Español",
            }
            lang_name = lang_names.get(target_language, target_language)
            enhanced_prompt += f"""

════════════════════════════════════════════════════════════════════════════════
⚠️  FINAL REMINDER: Translate ALL text to {lang_name}!                      ║
║  - HTML output must be 100% in {lang_name:<14}                            ║
║  - No mixed languages in visible text                                       ║
║  - 禁止保留任何英文或其他语言的文本 ⚠️                               ║
╚════════════════════════════════════════════════════════════════════════════════
"""

        if skills and skills.get("css_templates"):
            items = [s.get("content", s) if isinstance(s, dict) else s for s in skills["css_templates"]]
            enhanced_prompt += "\n\nCSS TEMPLATES:\n" + "\n".join(items)

        if skills and skills.get("rules"):
            items = [s.get("content", s) if isinstance(s, dict) else s for s in skills["rules"][-3:]]
            enhanced_prompt += "\n\nHARD RULES:\n" + "\n".join(f"- {r}" for r in items)

        if skills and skills.get("anti_patterns"):
            items = [s.get("content", s) if isinstance(s, dict) else s for s in skills["anti_patterns"][-5:]]
            enhanced_prompt += "\n\n⚠️ ANTI-PATTERNS (MUST AVOID):\n" + "\n".join(f"- ⛔ {ap}" for ap in items)

        chunk_size = self.config.get("page_chunk_size", 3)
        total_pages = document_data.page_count

        if total_pages <= chunk_size:
            self._report_progress(f"正在生成完整HTML (共{total_pages}页)...", 1, 1)
            html = await self._build_single_pass(document_data, enhanced_prompt, previous_html, comparison_feedback, target_language)
        else:
            html = await self._build_chunked(document_data, enhanced_prompt, skills, chunk_size, total_pages, target_language, comparison_feedback)

        html = self._remove_thinking_process(html)

        self._report_progress("正在嵌入图片...", total_pages, total_pages)
        html = self._inject_images(html, document_data)
        return html

    async def _build_single_pass(
        self,
        document_data: DocumentData,
        system_prompt: str,
        previous_html: str | None = None,
        comparison_feedback: dict | None = None,
        target_language: str = "",
    ) -> str:
        serialized = self._serialize_document_data(document_data)

        if target_language:
            lang_names = {
                "zh-CN": "简体中文", "zh-TW": "繁體中文", "en": "English",
                "ja": "日本語", "ko": "한국어", "fr": "Français",
                "de": "Deutsch", "es": "Español",
            }
            lang_name = lang_names.get(target_language, target_language)
            user_content = f"""TASK: Generate a complete HTML document from the following document data.

⚠️ 关键语言要求 ⚠️
您必须将所有文本内容翻译为 {lang_name} ({target_language})。
- 每个标题、段落、标签、说明文字和表格标题都必须使用 {lang_name}
- 禁止保留原始语言（英文或其他语言）的任何文本
- 禁止出现任何英文或其他语言的文本
- 这是强制要求 - 不翻译将导致任务失败

Output ONLY HTML code, no analysis or commentary.

{serialized}"""
        else:
            user_content = f"Generate a complete HTML document from the following document data. Output ONLY HTML code, no analysis or commentary.\n\n{serialized}"

        if previous_html and comparison_feedback:
            user_content += f"\n\n--- PREVIOUS ATTEMPT FEEDBACK ---\n"
            user_content += f"Overall Score: {comparison_feedback.get('overall_score', 'N/A')}\n"
            user_content += f"Text Score: {comparison_feedback.get('text_score', 'N/A')}\n"
            user_content += f"Structure Score: {comparison_feedback.get('structure_score', 'N/A')}\n"
            user_content += f"Style Score: {comparison_feedback.get('style_score', 'N/A')}\n"
            if comparison_feedback.get("suggestions"):
                user_content += "Suggestions for improvement:\n"
                for s in comparison_feedback["suggestions"]:
                    user_content += f"  - {s}\n"
            if comparison_feedback.get("missing_elements"):
                me = comparison_feedback["missing_elements"]
                if me.get("missing_text"):
                    user_content += f"Missing text fragments: {me['missing_text'][:5]}\n"
                if me.get("missing_tables", 0) > 0:
                    user_content += f"Missing {me['missing_tables']} tables\n"
                if me.get("missing_images", 0) > 0:
                    user_content += f"Missing {me['missing_images']} images\n"

            if comparison_feedback.get("focused_improvement_areas"):
                user_content += "\nPRIORITY FIX AREAS (focus here first):\n"
                for i, area in enumerate(comparison_feedback["focused_improvement_areas"][:3]):
                    user_content += (
                        f"  [{i+1}] Pages {area['start_page']}-{area['end_page']}: "
                        f"weakest={area['weakest_aspect']}(score={area['weakest_score']:.2f})\n"
                    )
                    for issue in area.get("issues", []):
                        user_content += f"      → {issue}\n"

            if comparison_feedback.get("chunk_scores"):
                user_content += "\nPAGE-LEVEL SCORES:\n"
                for cs in comparison_feedback["chunk_scores"]:
                    marker = " ⚠️" if cs["overall_score"] < 0.7 else ""
                    user_content += (
                        f"  Pages {cs['start_page']}-{cs['end_page']}: "
                        f"overall={cs['overall_score']:.2f} "
                        f"text={cs['text_score']:.2f} "
                        f"struct={cs['structure_score']:.2f} "
                        f"style={cs['style_score']:.2f}{marker}\n"
                    )

            user_content += "\n--- END FEEDBACK ---\n"
            if target_language:
                lang_names = {
                    "zh-CN": "简体中文", "zh-TW": "繁體中文", "en": "English",
                    "ja": "日本語", "ko": "한국어", "fr": "Français",
                    "de": "Deutsch", "es": "Español",
                }
                lang_name = lang_names.get(target_language, target_language)
                user_content += f"""⚠️ 重要提醒：所有可见文本必须使用 {lang_name}。这是强制要求。
请根据上述反馈改进HTML。以下是之前的HTML参考：

"""
            else:
                user_content += "Improve the HTML based on the feedback above. Output ONLY HTML. Here is the previous HTML for reference:\n\n"
            user_content += previous_html[-8000:] if len(previous_html) > 8000 else previous_html

        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_content),
        ]

        response = await self.llm.chat(messages, temperature=0.1)
        html = self._extract_html(response.content)

        # 语言验证与重试
        if target_language and target_language != "en":
            is_valid, errors = self._validate_language(html, target_language)
            retry_count = 0
            max_retries = 2

            while not is_valid and retry_count < max_retries:
                logger.warning(f"语言验证失败，重试 ({retry_count + 1}/{max_retries}): {errors[:3]}")

                # 生成错误提示并重试
                error_prompt = self._generate_language_error_prompt(target_language, errors)
                retry_messages = [
                    Message(role="system", content=system_prompt),
                    Message(role="user", content=error_prompt),
                ]
                response = await self.llm.chat(retry_messages, temperature=0.1)
                html = self._extract_html(response.content)

                is_valid, errors = self._validate_language(html, target_language)
                retry_count += 1

            if not is_valid:
                logger.error(f"语言验证在 {max_retries} 次重试后仍然失败")

        logger.info(f"Built HTML: {len(html)} chars")
        return html

    async def _build_chunked(
        self,
        document_data: DocumentData,
        system_prompt: str,
        skills: dict | None,
        chunk_size: int,
        total_pages: int,
        target_language: str = "",
        comparison_feedback: dict | None = None,
    ) -> str:
        import asyncio
        parts: list[str] = []
        total_chunks = (total_pages + chunk_size - 1) // chunk_size
        completed_chunks = 0
        lock = asyncio.Lock()

        chunks_to_build = list(range(0, total_pages, chunk_size))
        incremental_info = ""

        if comparison_feedback and self._previous_chunk_scores:
            low_score_chunks = self.optimizer.incremental_updater.get_chunks_to_regenerate(total_chunks)
            if low_score_chunks:
                chunks_to_build = [i * chunk_size for i in low_score_chunks]
                incremental_info = f" [增量模式: 仅重新生成 {len(low_score_chunks)}/{total_chunks} 个低分分块]"
                logger.info(f"Incremental update: regenerating {len(low_score_chunks)} low-score chunks out of {total_chunks}")
            else:
                logger.info("All chunks have acceptable scores, skipping regeneration")
                parts = [self.optimizer.incremental_updater.get_existing_html(i) or "" for i in range(total_chunks)]
                self._report_progress(f"所有分块质量达标，跳过重新生成{incremental_info}", total_chunks, total_chunks)
                full_html = self._assemble_document(document_data, parts, skills)
                return full_html

        async def build_single_chunk(i: int) -> tuple[int, str]:
            nonlocal completed_chunks
            chunk_pages = document_data.pages[i : i + chunk_size]
            chunk_data = DocumentData(
                filename=document_data.filename,
                file_type=document_data.file_type,
                page_count=len(chunk_pages),
                pages=chunk_pages,
                metadata=document_data.metadata,
                images=document_data.images,
                tables=document_data.tables,
                text_content=document_data.text_content
            )
            serialized = self._serialize_document_data(chunk_data, compact=True)
            start_page = i + 1
            end_page = min(i + chunk_size, total_pages)
            chunk_num = i // chunk_size + 1

            feedback_sig = hash(str(comparison_feedback)) % 10000 if comparison_feedback else 0
            skills_sig = hash(str(skills)) % 10000 if skills else 0
            doc_sig = hash(document_data.filename or "") % 100000
            content_hash = hashlib.md5(serialized.encode()).hexdigest()[:12]
            cache_key = f"chunk_{doc_sig}_{start_page}_{end_page}_{content_hash}_{feedback_sig}_{skills_sig}"
            cached = self.optimizer.cache.get(cache_key)
            if cached:
                logger.info(f"Cache HIT for chunk {chunk_num} (feedback={feedback_sig}, skills={skills_sig})")
                async with lock:
                    completed_chunks += 1
                    self._report_progress(f"正在并行生成HTML ({completed_chunks}/{total_chunks}个分块已完成){incremental_info}...", completed_chunks, total_chunks)
                return (i, cached)

            self._report_progress(f"正在并行生成HTML ({total_chunks}个分块: {start_page}-{end_page}页){incremental_info}...", 0, total_chunks)

            if target_language:
                lang_names = {
                    "zh-CN": "简体中文", "zh-TW": "繁體中文", "en": "English",
                    "ja": "日本語", "ko": "한국어", "fr": "Français",
                    "de": "Deutsch", "es": "Español",
                }
                lang_name = lang_names.get(target_language, target_language)
                user_content = f"""TASK: Generate HTML body content for pages {start_page}-{end_page}.

⚠️ 关键语言要求 ⚠️
您必须将所有文本内容翻译为 {lang_name} ({target_language})。
- 每个标题、段落、标签、说明文字和表格标题都必须使用 {lang_name}
- 禁止保留原始语言（英文或其他语言）的任何文本
- 禁止出现任何英文或其他语言的文本
- 这是强制要求 - 不翻译将导致任务失败

Output ONLY HTML body content (no <html>, <head>, <body> tags), no analysis or commentary.

{serialized}"""
            else:
                user_content = f"Generate HTML body content for pages {start_page}-{end_page}. Output ONLY HTML body content (no <html>, <head>, <body> tags), no analysis or commentary.\n\n{serialized}"

            messages = [
                Message(role="system", content=system_prompt + "\n\nOutput only the HTML body content, not a full document. Do NOT include any analysis, planning, or explanatory text - output ONLY the HTML."),
                Message(role="user", content=user_content),
            ]

            self.optimizer.start_timer(f"chunk_{chunk_num}")
            response = await self.llm.chat(messages, temperature=0.1)
            self.optimizer.end_timer(f"chunk_{chunk_num}")
            chunk_html = self._extract_html_body(response.content)
            chunk_html = self._remove_thinking_from_body(chunk_html)

            self.optimizer.cache.set(chunk_html, cache_key)

            # 并行语言验证
            if target_language and target_language != "en":
                validation_results = await self.optimizer.parallel_validator.validate_chunks_parallel(
                    [(0, chunk_html)],
                    self._validate_language,
                    target_language,
                )
                _, chunk_html, is_valid, errors = validation_results[0]
                retry_count = 0
                max_retries = 2

                while not is_valid and retry_count < max_retries:
                    logger.warning(f"Chunk {chunk_num} 语言验证失败，重试 ({retry_count + 1}/{max_retries})")

                    error_prompt = self._generate_language_error_prompt(target_language, errors)
                    retry_messages = [
                        Message(role="system", content=system_prompt + "\n\nOutput only the HTML body content, not a full document. Do NOT include any analysis, planning, or explanatory text - output ONLY the HTML."),
                        Message(role="user", content=error_prompt),
                    ]
                    response = await self.llm.chat(retry_messages, temperature=0.1)
                    chunk_html = self._extract_html_body(response.content)
                    chunk_html = self._remove_thinking_from_body(chunk_html)

                    validation_results = await self.optimizer.parallel_validator.validate_chunks_parallel(
                        [(0, chunk_html)],
                        self._validate_language,
                        target_language,
                    )
                    _, chunk_html, is_valid, errors = validation_results[0]
                    retry_count += 1

            logger.info(f"Built chunk {chunk_num}/{total_chunks}: {len(chunk_html)} chars")
            async with lock:
                completed_chunks += 1
                self._report_progress(f"正在并行生成HTML ({completed_chunks}/{total_chunks}个分块已完成){incremental_info}...", completed_chunks, total_chunks)
            return (i, chunk_html)

        tasks = [build_single_chunk(i) for i in chunks_to_build]
        results = await asyncio.gather(*tasks)
        results.sort(key=lambda x: x[0])

        final_parts = [""] * total_chunks
        for idx, html in results:
            chunk_idx = idx // chunk_size
            final_parts[chunk_idx] = html

        missing_chunks = []
        for i in range(total_chunks):
            if not final_parts[i]:
                existing = self.optimizer.incremental_updater.get_existing_html(i)
                if existing:
                    final_parts[i] = existing
                    logger.info(f"Using existing chunk {i+1} from previous iteration")
                else:
                    missing_chunks.append(i + 1)

        if missing_chunks:
            logger.warning(f"Missing chunks after assembly: {missing_chunks}. Regenerating...")
            for chunk_idx_0 in missing_chunks:
                start_page = chunk_idx_0 * chunk_size
                chunk_result = await build_single_chunk(start_page)
                final_parts[chunk_idx_0] = chunk_result[1]

        self._report_progress(f"正在组装完整HTML ({total_chunks}个分块)...", total_chunks, total_chunks)
        full_html = self._assemble_document(document_data, final_parts, skills)
        return full_html

    def _serialize_document_data(self, document_data: DocumentData, compact: bool = False) -> str:
        lines = []
        lines.append(f"DOCUMENT: {document_data.filename}")
        lines.append(f"Type: {document_data.file_type}")
        lines.append(f"Total Pages: {document_data.page_count}")

        if document_data.metadata:
            lines.append("METADATA:")
            for k, v in document_data.metadata.items():
                if v:
                    lines.append(f"  {k}: {v}")

        for page in document_data.pages:
            page_num = page.get('page_number', 1)
            lines.append(f"\n--- PAGE {page_num} ---")
            if "width" in page and "height" in page:
                lines.append(f"Size: {page['width']:.0f}x{page['height']:.0f}")

            if "text" in page:
                text = page["text"]
                if compact and len(text) > 3000:
                    text = text[:3000] + f"\n... [文本截断，共{len(text)}字符]"
                lines.append("TEXT:")
                lines.append(text)
            
            if "tables" in page:
                for table_idx, table in enumerate(page["tables"]):
                    lines.append(f"  TABLE {table_idx + 1}:")
                    if "rows" in table:
                        for row_idx, row in enumerate(table["rows"]):
                            prefix = "    H: " if row_idx == 0 else "    R: "
                            lines.append(f"{prefix}{' | '.join(row)}")
            
            if "images" in page:
                for img_idx, img in enumerate(page["images"]):
                    img_id = img.get("id", f"page_{page.get('page_number', 1)}_img_{img_idx}")
                    lines.append(f"  IMAGE {img_idx + 1}: {img.get('type', 'unknown')} {img.get('size', 0)} bytes id={img_id}")
                    lines.append(f"    USE: <img src=\"IMG_PLACEHOLDER_{img_id}\" alt=\"Image {img_idx + 1}\">")

        return "\n".join(lines)

    def _inject_images(self, html: str, document_data: DocumentData) -> str:
        image_map = {}
        ordered_data_uris = []
        
        page_images = []
        for page_idx, page in enumerate(document_data.pages):
            for img_idx, img in enumerate(page.get("images", [])):
                img_id = img.get("id", f"page_{page.get('page_number', 1)}_img_{img_idx}")
                if "base64" in img and img.get("format"):
                    data_uri = f"data:image/{img['format']};base64,{img['base64']}"
                    image_map[f"IMG_PLACEHOLDER_{img_id}"] = data_uri
                    pos = img.get("position", {})
                    page_images.append({
                        "id": img_id,
                        "data_uri": data_uri,
                        "page": page_idx,
                        "x": pos.get("x", 0),
                        "y": pos.get("y", 0),
                    })
                else:
                    logger.warning(f"Image {img_id} missing base64 or format: has_base64={'base64' in img}, format={img.get('format')}")

        for all_img in document_data.images:
            img_id = all_img.get("id", "")
            if img_id and "base64" in all_img and all_img.get("format"):
                data_uri = f"data:image/{all_img['format']};base64,{all_img['base64']}"
                placeholder = f"IMG_PLACEHOLDER_{img_id}"
                if placeholder not in image_map:
                    image_map[placeholder] = data_uri
                    pos = all_img.get("position", {})
                    page_images.append({
                        "id": img_id,
                        "data_uri": data_uri,
                        "page": int(img_id.split("_")[1]) if "_" in img_id else 0,
                        "x": pos.get("x", 0),
                        "y": pos.get("y", 0),
                    })

        page_images.sort(key=lambda i: (i["page"], i["y"], i["x"]))
        ordered_data_uris = [p["data_uri"] for p in page_images]

        for placeholder, data_uri in image_map.items():
            html = html.replace(placeholder, data_uri)

        logger.info(f"Image injection: {len(image_map)} placeholders mapped, {len(ordered_data_uris)} data URIs available (sorted by position)")

        img_id_to_uri = {}
        for p in page_images:
            img_id_to_uri[p["id"]] = p["data_uri"]

        logger.info(f"Image ID mapping sample: {list(img_id_to_uri.keys())[:3]}")
        logger.info(f"HTML contains IMG_PLACEHOLDER: {'IMG_PLACEHOLDER' in html}")

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "lxml")

            img_tags = soup.find_all("img")
            logger.info(f"Found {len(img_tags)} img tags in HTML, {len(ordered_data_uris)} images available for injection")

            img_idx_counter = 0
            injected_count = 0
            for img_tag in img_tags:
                src = img_tag.get("src", "")
                alt = img_tag.get("alt", "")

                if src and src.startswith("data:"):
                    continue

                if src and re.match(r'^[A-Za-z0-9+/=]{20,}$', src):
                    img_type = "png"
                    if src.startswith("/9j/"):
                        img_type = "jpeg"
                    elif src.startswith("R0lGOD"):
                        img_type = "gif"
                    elif src.startswith("UklGR"):
                        img_type = "webp"
                    img_tag["src"] = f"data:image/{img_type};base64,{src}"
                    continue

                if src and src.startswith("DATA:"):
                    img_tag["src"] = "data:" + src[5:]
                    logger.info(f"Converted DATA: to data: for img alt='{alt}'")
                    continue

                if src and not src.isspace():
                    logger.info(f"Skipping img with non-empty src: '{src[:50]}...' alt='{alt}'")
                    continue

                matched = False
                for img_id, data_uri in img_id_to_uri.items():
                    if img_id in alt or img_id in src:
                        img_tag["src"] = data_uri
                        logger.info(f"Injected image by ID match: '{img_id}'")
                        matched = True
                        break
                if matched:
                    continue

                alt_num_match = re.search(r'(\d+)\s*$', alt)
                if alt_num_match and ordered_data_uris:
                    img_num = int(alt_num_match.group(1))
                    img_0idx = img_num - 1
                    if 0 <= img_0idx < len(ordered_data_uris):
                        img_tag["src"] = ordered_data_uris[img_0idx]
                        logger.info(f"Injected image by alt number: alt='{alt}' -> image #{img_num}")
                        continue

                if img_idx_counter < len(ordered_data_uris):
                    img_tag["src"] = ordered_data_uris[img_idx_counter]
                    logger.info(f"Injected image by order: #{img_idx_counter + 1}")
                    img_idx_counter += 1
                    continue

                logger.warning(f"No image data available for img tag: alt='{alt}'")

            html = str(soup)

        except ImportError:
            logger.warning("BeautifulSoup not available, falling back to regex-based image injection")
            html = re.sub(r'src="DATA:', 'src="data:', html)
            html = re.sub(r"src='DATA:", "src='data:", html)

        if self.seamless_image_stitch:
            try:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(html, "lxml")

                large_image_ids = set()
                for img in document_data.images:
                    img_id = img.get("id", "")
                    pos = img.get("position", {})
                    img_width = pos.get("width", 0)
                    img_height = pos.get("height", 0)
                    page_width = 600
                    if document_data.pages:
                        page_width = document_data.pages[0].get("width", 600)

                    width_ratio = img_width / page_width if page_width > 0 else 0
                    if width_ratio > 0.8 or img_height > 400:
                        large_image_ids.add(img_id)

                for img_tag in soup.find_all("img"):
                    existing_style = img_tag.get("style", "")
                    style_props = {}
                    for prop in existing_style.split(";"):
                        prop = prop.strip()
                        if ":" in prop:
                            key, val = prop.split(":", 1)
                            style_props[key.strip()] = val.strip()

                    style_props["margin"] = "0"
                    style_props["padding"] = "0"
                    style_props["border"] = "none"
                    style_props["vertical-align"] = "top"

                    alt = img_tag.get("alt", "")
                    src = img_tag.get("src", "")
                    is_large_image = False

                    for large_id in large_image_ids:
                        if large_id in alt or large_id in src:
                            is_large_image = True
                            break

                    if is_large_image:
                        style_props["display"] = "block"
                        style_props["width"] = "100%"
                        style_props["max-width"] = "100%"
                        style_props["height"] = "auto"
                    else:
                        style_props["display"] = "inline-block"
                        if "width" not in style_props:
                            style_props["max-width"] = "100%"
                        if "height" not in style_props:
                            style_props["height"] = "auto"

                    new_style = "; ".join(f"{k}: {v}" for k, v in style_props.items())
                    img_tag["style"] = new_style

                html = str(soup)
            except ImportError:
                pass

        return html

    def _extract_html(self, content: str) -> str:
        content = content.strip()

        content = self._remove_thinking_process(content)

        lang_attr = self._target_language or "zh-CN"

        if "<!DOCTYPE" in content.upper() or "<html" in content.lower():
            start = content.lower().find("<!doctype")
            if start == -1:
                start = content.lower().find("<html")
            html_part = content[start:]

            if "lang=" not in html_part[:html_part.lower().find(">") + 1].lower():
                html_part = re.sub(
                    r'(<html\s*)>',
                    rf'\1 lang="{lang_attr}">',
                    html_part,
                    count=1,
                    flags=re.IGNORECASE,
                )
            return html_part

        if "<body" in content.lower():
            return self._extract_html_body(content)

        html_patterns = [
            r'<div[^>]*>.*?</div>',
            r'<p[^>]*>.*?</p>',
            r'<table[^>]*>.*?</table>',
            r'<article[^>]*>.*?</article>',
            r'<section[^>]*>.*?</section>',
        ]
        for pattern in html_patterns:
            if re.search(pattern, content, re.DOTALL | re.IGNORECASE):
                return f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
<meta charset="UTF-8">
<title>Reconstructed Document</title>
</head>
<body>
{content}
</body>
</html>"""

        return f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head>
<meta charset="UTF-8">
<title>Reconstructed Document</title>
</head>
<body>
{content}
</body>
</html>"""

    def _remove_thinking_process(self, content: str) -> str:
        content = re.sub(r'<think\b[^>]*>.*?</think\s*>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'</?think>', '', content, flags=re.IGNORECASE)

        html_start = self._find_first_html_tag(content)

        if html_start > 0:
            before_html = content[:html_start]
            after_html = content[html_start:]

            if self._is_thinking_content(before_html):
                logger.info(f"Removed thinking process content ({len(before_html)} chars) before HTML at position {html_start}")
                content = after_html
            else:
                content = before_html + after_html

        content = self._strip_thinking_from_html_body(content)

        return content

    def _is_thinking_content(self, text: str) -> bool:
        if not text.strip():
            return False

        thinking_indicators = [
            r'\b(let me|i need to|i will|i should|i must|i have to)\b',
            r'\b(analyze|analyse|reconstruct|create|build|generate|convert)\b.*\b(structure|html|page|document|content)\b',
            r'\*\*page\s+\d+',
            r'^\s*-\s+(contains|description|title|chapter|section|multiple|large|features|images?)\b',
            r'\b(the user wants|this is a|here is|to reconstruct)\b',
            r'\b(cover page|content page|table page)\b',
            r'^\s*\d+\.\s+page\s+\d+',
            r'\b(proper|semantic|css|styling|markup)\b.*\b(structure|html|element)\b',
            r'\bi need to\b.*\breconstruct\b',
            r'\blet me\b.*\b(analyze|create|build|structure)\b',
            r'\bthe user wants me to\b',
            r'\blet me analyze\b',
            r'\bI need to:\b',
            r'^\d+\.\s+\w+\s+\w+\s+\w+',
            r'\breconstruct\s+pages?\s+\d+',
            r'\bpag(?:e|es)\s+\d+[-\d]+\s+of\s+the\s+document',
            r'\bpreserve\s+all\s+text\b',
            r'\bmatch\s+the\s+visual\s+layout\b',
            r'\buse\s+proper\s+html\b',
            r'\blet\'?s?\s+(analyze|look|start|begin)\b',
        ]

        text_lower = text.lower()
        match_count = 0
        for pattern in thinking_indicators:
            if re.search(pattern, text_lower, re.IGNORECASE | re.MULTILINE):
                match_count += 1

        if match_count >= 2:
            return True

        lines = text.strip().split('\n')
        non_empty_lines = [l for l in lines if l.strip()]
        if not non_empty_lines:
            return False

        english_lines = 0
        for line in non_empty_lines:
            stripped = line.strip()
            ascii_alpha_count = sum(1 for c in stripped if c.isascii() and c.isalpha())
            total_alpha = sum(1 for c in stripped if c.isalpha())
            if total_alpha > 0 and ascii_alpha_count / total_alpha > 0.7:
                english_lines += 1

        if len(non_empty_lines) > 0 and english_lines / len(non_empty_lines) > 0.6:
            return True

        return False

    def _strip_thinking_lines(self, content: str) -> str:
        lines = content.split('\n')
        clean_lines = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if self._is_thinking_line(stripped):
                continue
            clean_lines.append(line)

        result = '\n'.join(clean_lines)
        result = re.sub(r'\n{3,}', '\n\n', result)
        return result.strip()

    def _is_thinking_line(self, line: str) -> bool:
        line_lower = line.lower().strip()
        if not line_lower:
            return False

        thinking_line_patterns = [
            r'^(let me|i need to|i will|i should|i must|i have to)\b',
            r'^(here is|the user wants|this is a|to reconstruct)\b',
            r'^(the user wants me to)\b',
            r'^\*\*?page\s+\d+',
            r'^page\s+\d+\s*(\(|$|-)',
            r'^\d+\.\s+page\s+\d+',
            r'^-\s+(contains|description|title|chapter|section|multiple|large|features|images?)\b',
            r'^-\s+convert\b',
            r'^-\s+use\s+(semantic|proper|the)\b',
            r'^-\s+(preserve|maintain|include|apply|ensure|match|extract)\b',
            r'^-\s+\w+\s+(of|for|with|to|about|in)\s+(the|this|each|all|a|all)\b',
            r'^\*\*\w+\s*page\s*:',
            r'^\d+\.\s+\w+\s+-\s+',
            r'^i need to\b',
            r'^let me\b',
            r'^i will\b',
            r'^-\s+create\b',
            r'^-\s+\w+\s+\w+\s+for\b',
            r'^-\s+\w+\s+with\b',
            r'^-\s+\w+\s+as\b',
            r'^-\s+\w+\s+\w+\s+\w+\s+\w+',
            r'^\*\*page\s+\d+[:\s]',
            r'^(cover|content|table|image)\s+page',
            r'^(chapter|section|introduction)\s+(of|i|1)',
        ]

        for pattern in thinking_line_patterns:
            if re.match(pattern, line_lower):
                return True

        if line_lower.startswith('- ') and not line_lower.startswith('- <'):
            if re.search(r'\b(page|image|content|structure|section|chapter|table|document|text|logo|metadata|copyright|specification|feature|product|item)\b', line_lower):
                return True

        if line_lower.startswith('**') and not line_lower.startswith('**<'):
            if re.search(r'\b(page|cover|content|table|structure|section)\b', line_lower):
                return True

        if re.match(r'^\d+\.\s', line_lower):
            if re.search(r'\b(page|cover|content|table|create|build|convert|use|include)\b', line_lower):
                return True

        return False

    def _remove_thinking_from_body(self, content: str) -> str:
        content = self._remove_code_block_markers(content)
        content = re.sub(r'<think\b[^>]*>.*?</think\s*>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'</?think>', '', content, flags=re.IGNORECASE)

        lines = content.split('\n')
        clean_lines = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if self._is_thinking_line(stripped):
                continue
            clean_lines.append(line)

        result = '\n'.join(clean_lines)
        result = re.sub(r'\n{3,}', '\n\n', result)
        result = result.strip()

        result = self._remove_thinking_from_dom(result)

        return result

    def _remove_code_block_markers(self, content: str) -> str:
        content = re.sub(r'```html\s*', '', content)
        content = re.sub(r'```\s*', '', content)
        content = re.sub(r'`{3,}', '', content)
        return content

    def _is_thinking_text(self, text: str) -> bool:
        if not text or not text.strip():
            return False

        text_stripped = text.strip()
        text_lower = text_stripped.lower()

        thinking_patterns = [
            r'^(let me|i need to|i will|i should|i must|i have to)\b',
            r'^(here is|the user wants|this is a|to reconstruct)\b',
            r'^the user wants me to\b',
            r'^\*\*?page\s+\d+',
            r'^page\s+\d+\s*(\(|$|-)',
            r'^\d+\.\s+page\s+\d+',
            r'^-\s+(contains|description|title|chapter|section|multiple|large|features|images?)\b',
            r'^-\s+convert\b',
            r'^-\s+use\s+(semantic|proper|the)\b',
            r'^-\s+(preserve|maintain|include|apply|ensure)\b',
            r'^-\s+\w+\s+(of|for|with|to|about)\s+(the|this|each|all|a)\b',
            r'^\*\*\w+\s*page\s*:',
            r'^\d+\.\s+\w+\s+-\s+',
            r'^i need to\b',
            r'^let me\b',
            r'^i will\b',
            r'\bthe user wants me to\b',
            r'\blet me analyze\b',
            r'\bi need to\b.*\breconstruct\b',
            r'\blet me\b.*\b(analyze|create|build|structure)\b',
        ]

        for pattern in thinking_patterns:
            if re.search(pattern, text_lower):
                return True

        if text_lower.startswith('- ') and not text_lower.startswith('- <'):
            if re.search(r'\b(page|image|content|structure|section|chapter|table|document|text|logo|metadata|copyright|specification|feature|product|item)\b', text_lower):
                return True

        if text_lower.startswith('**') and not text_lower.startswith('**<'):
            if re.search(r'\b(page|cover|content|table|structure|section)\b', text_lower):
                return True

        if re.match(r'^\d+\.\s', text_lower):
            if re.search(r'\b(page|cover|content|table|create|build|convert|use|include)\b', text_lower):
                return True

        return False

    def _remove_thinking_from_dom(self, html: str) -> str:
        try:
            from bs4 import BeautifulSoup, NavigableString, Tag
            soup = BeautifulSoup(html, "lxml")

            for element in soup.find_all(True):
                nodes_to_remove = []
                for child in list(element.children):
                    if isinstance(child, NavigableString):
                        text = str(child)
                        if self._is_thinking_text(text):
                            nodes_to_remove.append(child)
                    elif isinstance(child, Tag):
                        child_text = child.get_text(strip=True)
                        if child_text and self._is_thinking_text(child_text):
                            if not child.find_all(True):
                                nodes_to_remove.append(child)

                for node in nodes_to_remove:
                    node.decompose()

            result = str(soup)
            return result
        except ImportError:
            return html
        except Exception as e:
            logger.warning(f"DOM-based thinking removal failed: {e}")
            return html

    def _strip_thinking_from_html_body(self, content: str) -> str:
        content = self._remove_code_block_markers(content)

        if self._is_thinking_content(content):
            lines = content.split('\n')
            clean_lines = []
            for line in lines:
                stripped = line.strip()
                if not stripped:
                    continue
                if self._is_thinking_line(stripped):
                    continue
                clean_lines.append(line)
            content = '\n'.join(clean_lines)

        content = self._remove_thinking_from_dom(content)

        return content

    def _find_first_html_tag(self, content: str) -> int:
        patterns = [
            r'<\!DOCTYPE',
            r'<html',
            r'<body',
            r'<div',
            r'<article',
            r'<section',
            r'<table',
            r'<p[^a-z]',
            r'<img',
            r'<span[^a-z]',
            r'<h[1-6]',
            r'<ul',
            r'<ol',
            r'<li',
        ]
        min_pos = len(content)
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match and match.start() < min_pos:
                min_pos = match.start()
        return min_pos if min_pos < len(content) else -1

    def _extract_html_body(self, content: str) -> str:
        content = content.strip()
        lower = content.lower()

        if "<body" in lower:
            body_tag_start = lower.find("<body")
            tag_close = content.find(">", body_tag_start)
            if tag_close == -1:
                tag_close = body_tag_start
            body_start = tag_close + 1
            end = lower.rfind("</body>")
            if end > 0:
                return content[body_start:end]
            return content[body_start:]

        if "<html" in lower:
            body_tag_start = lower.find("<body")
            if body_tag_start >= 0:
                tag_close = content.find(">", body_tag_start)
                if tag_close == -1:
                    tag_close = body_tag_start
                body_start = tag_close + 1
                body_end = lower.rfind("</body>")
                if body_end > 0:
                    return content[body_start:body_end]
                return content[body_start:]

        return content

    def _assemble_document(self, document_data: DocumentData, parts: list[str], skills: dict | None = None) -> str:
        css_extras = ""
        if skills and skills.get("css_templates"):
            css_extras = "\n".join(s.get("content", s) if isinstance(s, dict) else s for s in skills["css_templates"])

        body_content = "\n\n".join(parts)

        title = document_data.metadata.get("title", "Reconstructed Document") or "Reconstructed Document"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  @page {{ margin: 2cm; }}
  body {{
    font-family: 'Times New Roman', serif;
    max-width: 210mm;
    margin: 0 auto;
    padding: 20px;
    color: #000;
    line-height: 1.5;
  }}
  h1, h2, h3, h4, h5, h6 {{ margin-top: 1.2em; margin-bottom: 0.6em; }}
  p {{ margin: 0.5em 0; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1em 0; }}
  th, td {{ border: 1px solid #333; padding: 8px; text-align: left; }}
  th {{ background-color: #f0f0f0; font-weight: bold; }}
  img {{ max-width: 100%; height: auto; }}
  .page-break {{ page-break-after: always; }}
  {css_extras}
</style>
</head>
<body>
{body_content}
</body>
</html>"""
