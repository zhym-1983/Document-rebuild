from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable

logger = logging.getLogger(__name__)

@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    handler: Callable[..., Awaitable[str]]

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}
        self._register_builtin_tools()

    def _register_builtin_tools(self):
        self.register(
            "extract_text_content",
            "Extract all text content from the PDF data structure",
            {"type": "object", "properties": {"page_range": {"type": "string", "description": "Page range like '1-5' or 'all'"}}, "required": []},
            self._tool_extract_text,
        )
        self.register(
            "extract_table_data",
            "Extract table data from the PDF",
            {"type": "object", "properties": {"page_num": {"type": "integer", "description": "Page number (0-indexed)"}}, "required": ["page_num"]},
            self._tool_extract_table,
        )
        self.register(
            "analyze_layout",
            "Analyze the layout structure of a page",
            {"type": "object", "properties": {"page_num": {"type": "integer", "description": "Page number (0-indexed)"}}, "required": ["page_num"]},
            self._tool_analyze_layout,
        )
        self.register(
            "generate_css_for_element",
            "Generate CSS for a specific element type based on PDF styling",
            {"type": "object", "properties": {"element_type": {"type": "string", "description": "Type: heading, paragraph, table, image, list"}, "font_size": {"type": "number"}, "color": {"type": "string"}, "alignment": {"type": "string"}}, "required": ["element_type"]},
            self._tool_generate_css,
        )
        self.register(
            "validate_html_completeness",
            "Check if the HTML contains all required elements from the PDF",
            {"type": "object", "properties": {"html_content": {"type": "string"}, "pdf_summary": {"type": "string"}}, "required": ["html_content"]},
            self._tool_validate_html,
        )

    def register(self, name: str, description: str, parameters: dict, handler: Callable[..., Awaitable[str]]):
        self._tools[name] = Tool(name=name, description=description, parameters=parameters, handler=handler)

    def get_tool_definitions(self) -> list[dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in self._tools.values()
        ]

    async def execute(self, tool_name: str, arguments: dict, context: dict | None = None) -> str:
        if tool_name not in self._tools:
            return f"Error: Unknown tool '{tool_name}'"

        tool = self._tools[tool_name]
        try:
            result = await tool.handler(**arguments, _context=context or {})
            logger.debug(f"Tool executed: {tool_name}")
            return result
        except Exception as e:
            logger.error(f"Tool execution failed: {tool_name}: {e}")
            return f"Error executing {tool_name}: {e}"

    async def _tool_extract_text(self, page_range: str = "all", _context: dict | None = None) -> str:
        pdf_data = _context.get("pdf_data")
        if not pdf_data:
            return "No PDF data available"

        texts = []
        for page in pdf_data.pages:
            if page_range != "all":
                try:
                    parts = page_range.split("-")
                    start, end = int(parts[0]) - 1, int(parts[1])
                    if not (start <= page.page_num < end):
                        continue
                except (ValueError, IndexError):
                    pass

            for block in page.text_blocks:
                texts.append(f"[P{page.page_num+1}] {block.text}")

        return "\n".join(texts)

    async def _tool_extract_table(self, page_num: int, _context: dict | None = None) -> str:
        pdf_data = _context.get("pdf_data")
        if not pdf_data:
            return "No PDF data available"

        if page_num >= len(pdf_data.pages):
            return f"Page {page_num} not found"

        page = pdf_data.pages[page_num]
        if not page.table_blocks:
            return f"No tables found on page {page_num}"

        result = []
        for i, table in enumerate(page.table_blocks):
            result.append(f"Table {i+1} ({table.row_count}x{table.col_count}):")
            for row in table.rows:
                result.append(" | ".join(row))

        return "\n".join(result)

    async def _tool_analyze_layout(self, page_num: int, _context: dict | None = None) -> str:
        pdf_data = _context.get("pdf_data")
        if not pdf_data:
            return "No PDF data available"

        if page_num >= len(pdf_data.pages):
            return f"Page {page_num} not found"

        page = pdf_data.pages[page_num]
        analysis = {
            "dimensions": f"{page.width:.0f}x{page.height:.0f}",
            "margins": page.margins,
            "text_blocks": len(page.text_blocks),
            "image_blocks": len(page.image_blocks),
            "table_blocks": len(page.table_blocks),
            "font_sizes": list(set(round(b.font_size) for b in page.text_blocks)),
            "colors": list(set(b.font_color for b in page.text_blocks)),
            "alignments": list(set(b.alignment for b in page.text_blocks)),
        }
        return json.dumps(analysis, indent=2)

    async def _tool_generate_css(
        self,
        element_type: str,
        font_size: float | None = None,
        color: str | None = None,
        alignment: str | None = None,
        _context: dict | None = None,
    ) -> str:
        css_map = {
            "heading": f"h1 {{ font-size: {font_size or 24}px; color: {color or '#000'}; text-align: {alignment or 'left'}; font-weight: bold; margin: 0.8em 0 0.4em; }}",
            "paragraph": f"p {{ font-size: {font_size or 12}px; color: {color or '#000'}; text-align: {alignment or 'left'}; line-height: 1.5; margin: 0.5em 0; }}",
            "table": "table { border-collapse: collapse; width: 100%; margin: 1em 0; } th, td { border: 1px solid #333; padding: 8px; } th { background: #f0f0f0; font-weight: bold; }",
            "image": "img { max-width: 100%; height: auto; display: block; margin: 1em auto; }",
            "list": "ul, ol { margin: 0.5em 0; padding-left: 2em; } li { margin: 0.3em 0; }",
        }
        return css_map.get(element_type, f"/* Unknown element type: {element_type} */")

    async def _tool_validate_html(
        self,
        html_content: str,
        pdf_summary: str = "",
        _context: dict | None = None,
    ) -> str:
        issues = []

        if not html_content.strip():
            issues.append("HTML content is empty")
            return json.dumps({"valid": False, "issues": issues})

        if "<!DOCTYPE" not in html_content.upper() and "<html" not in html_content.lower():
            issues.append("Missing DOCTYPE or html tag")

        if "<head" not in html_content.lower():
            issues.append("Missing head section")

        if "<body" not in html_content.lower():
            issues.append("Missing body section")

        if "<style" not in html_content.lower() and 'rel="stylesheet"' not in html_content.lower():
            issues.append("No CSS styling found")

        from bs4 import BeautifulSoup
        try:
            soup = BeautifulSoup(html_content, "lxml")
            text = soup.get_text(strip=True)
            if len(text) < 50:
                issues.append("Very little text content in HTML")
        except Exception as e:
            issues.append(f"HTML parsing error: {e}")

        return json.dumps({"valid": len(issues) == 0, "issues": issues})
