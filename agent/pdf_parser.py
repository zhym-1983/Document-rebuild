from __future__ import annotations

import base64
import io
import logging
from dataclasses import dataclass, field
from pathlib import Path

import fitz
from PIL import Image

logger = logging.getLogger(__name__)

@dataclass
class TextBlock:
    text: str
    bbox: tuple[float, float, float, float]
    font_name: str
    font_size: float
    font_color: str
    is_bold: bool
    is_italic: bool
    line_spacing: float
    alignment: str

@dataclass
class ImageBlock:
    image_data: bytes
    bbox: tuple[float, float, float, float]
    width: int
    height: int
    format: str
    base64_str: str = ""

    def __post_init__(self):
        if self.image_data and not self.base64_str:
            self.base64_str = base64.b64encode(self.image_data).decode("utf-8")

@dataclass
class TableBlock:
    rows: list[list[str]]
    bbox: tuple[float, float, float, float]
    header_row: bool
    col_count: int
    row_count: int

@dataclass
class PageData:
    page_num: int
    width: float
    height: float
    text_blocks: list[TextBlock] = field(default_factory=list)
    image_blocks: list[ImageBlock] = field(default_factory=list)
    table_blocks: list[TableBlock] = field(default_factory=list)
    background_color: str = "#ffffff"
    margins: dict = field(default_factory=dict)

@dataclass
class PDFData:
    filename: str
    page_count: int
    pages: list[PageData] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    toc: list[dict] = field(default_factory=list)

def _rgb_to_hex(r: float, g: float, b: float) -> str:
    return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"

def _detect_alignment(block: dict, page_width: float) -> str:
    bbox = block["bbox"]
    center = (bbox[0] + bbox[2]) / 2
    page_center = page_width / 2
    if abs(center - page_center) < page_width * 0.05:
        return "center"
    if bbox[0] < page_width * 0.1:
        return "left"
    if bbox[2] > page_width * 0.9:
        return "right"
    return "left"

class PDFParser:
    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.extract_images = self.config.get("extract_images", True)
        self.image_dpi = self.config.get("image_dpi", 150)
        self.extract_tables = self.config.get("extract_tables", True)

    async def parse(self, pdf_path: str) -> PDFData:
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        doc = fitz.open(str(path))
        pdf_data = PDFData(
            filename=path.name,
            page_count=len(doc),
            metadata=self._extract_metadata(doc),
            toc=self._extract_toc(doc),
        )

        for page_idx in range(len(doc)):
            page = doc[page_idx]
            page_data = self._parse_page(page, page_idx)
            pdf_data.pages.append(page_data)

        doc.close()
        logger.info(f"Parsed PDF: {pdf_data.filename}, {pdf_data.page_count} pages")
        return pdf_data

    def _extract_metadata(self, doc: fitz.Document) -> dict:
        meta = doc.metadata or {}
        return {
            "title": meta.get("title", ""),
            "author": meta.get("author", ""),
            "subject": meta.get("subject", ""),
            "creator": meta.get("creator", ""),
            "producer": meta.get("producer", ""),
            "creation_date": meta.get("creationDate", ""),
            "mod_date": meta.get("modDate", ""),
        }

    def _extract_toc(self, doc: fitz.Document) -> list[dict]:
        toc = doc.get_toc()
        result = []
        for level, title, page_num in toc:
            result.append({"level": level, "title": title, "page": page_num})
        return result

    def _parse_page(self, page: fitz.Page, page_idx: int) -> PageData:
        page_data = PageData(
            page_num=page_idx,
            width=page.rect.width,
            height=page.rect.height,
        )

        blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]
        for block in blocks:
            if block["type"] == 0:
                text_blocks = self._extract_text_blocks(block, page.rect.width)
                page_data.text_blocks.extend(text_blocks)
            elif block["type"] == 1 and self.extract_images:
                img_block = self._extract_image_block(block, page)
                if img_block:
                    page_data.image_blocks.append(img_block)

        if self.extract_tables:
            tables = self._extract_tables(page)
            page_data.table_blocks.extend(tables)

        page_data.margins = self._detect_margins(page_data)

        return page_data

    def _extract_text_blocks(self, block: dict, page_width: float) -> list[TextBlock]:
        results = []
        for line in block.get("lines", []):
            line_text = ""
            font_names = set()
            font_sizes = set()
            colors = set()
            is_bold = False
            is_italic = False

            for span in line.get("spans", []):
                line_text += span.get("text", "")
                font_names.add(span.get("font", ""))
                font_sizes.add(round(span.get("size", 12), 1))
                color = span.get("color", 0)
                r = ((color >> 16) & 0xFF) / 255.0
                g = ((color >> 8) & 0xFF) / 255.0
                b = (color & 0xFF) / 255.0
                colors.add(_rgb_to_hex(r, g, b))

                font_lower = span.get("font", "").lower()
                if "bold" in font_lower:
                    is_bold = True
                if "italic" in font_lower or "oblique" in font_lower:
                    is_italic = True

            if not line_text.strip():
                continue

            font_name = next(iter(font_names), "unknown")
            font_size = max(font_sizes) if font_sizes else 12.0
            font_color = next(iter(colors), "#000000")

            bbox = tuple(line["bbox"])
            line_spacing = line.get("dir", (0, 1))[1]

            text_block = TextBlock(
                text=line_text,
                bbox=bbox,
                font_name=font_name,
                font_size=font_size,
                font_color=font_color,
                is_bold=is_bold,
                is_italic=is_italic,
                line_spacing=line_spacing,
                alignment=_detect_alignment(line, page_width),
            )
            results.append(text_block)

        return results

    def _extract_image_block(self, block: dict, page: fitz.Page) -> ImageBlock | None:
        try:
            bbox = tuple(block["bbox"])
            xref = block.get("image", 0)
            if xref == 0:
                return None

            base_image = page.parent.extract_image(xref)
            if not base_image:
                return None

            image_data = base_image["image"]
            img_format = base_image.get("ext", "png")

            try:
                img = Image.open(io.BytesIO(image_data))
                width, height = img.size
            except Exception:
                width, height = 0, 0

            return ImageBlock(
                image_data=image_data,
                bbox=bbox,
                width=width,
                height=height,
                format=img_format,
            )
        except Exception as e:
            logger.warning(f"Failed to extract image: {e}")
            return None

    def _extract_tables(self, page: fitz.Page) -> list[TableBlock]:
        tables = []
        try:
            tab = page.find_tables()
            for t in tab.tables:
                rows_data = t.extract()
                if not rows_data:
                    continue

                cleaned_rows = []
                for row in rows_data:
                    cleaned_row = [str(cell) if cell else "" for cell in row]
                    cleaned_rows.append(cleaned_row)

                table_block = TableBlock(
                    rows=cleaned_rows,
                    bbox=tuple(t.bbox),
                    header_row=True,
                    col_count=len(cleaned_rows[0]) if cleaned_rows else 0,
                    row_count=len(cleaned_rows),
                )
                tables.append(table_block)
        except Exception as e:
            logger.debug(f"Table extraction failed: {e}")

        return tables

    def _detect_margins(self, page_data: PageData) -> dict:
        if not page_data.text_blocks:
            return {"top": 72, "bottom": 72, "left": 72, "right": 72}

        left_min = min(b.bbox[0] for b in page_data.text_blocks)
        top_min = min(b.bbox[1] for b in page_data.text_blocks)
        right_max = max(b.bbox[2] for b in page_data.text_blocks)
        bottom_max = max(b.bbox[3] for b in page_data.text_blocks)

        return {
            "top": round(top_min, 1),
            "bottom": round(page_data.height - bottom_max, 1),
            "left": round(left_min, 1),
            "right": round(page_data.width - right_max, 1),
        }

    async def render_page_image(self, pdf_path: str, page_num: int, dpi: int = 150) -> bytes:
        doc = fitz.open(pdf_path)
        page = doc[page_num]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("png")
        doc.close()
        return img_bytes
