"""
Universal Document Parser - Supports multiple document formats
"""
from __future__ import annotations

import asyncio
import base64
import io
import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image

logger = logging.getLogger(__name__)

@dataclass
class DocumentData:
    """Universal document data structure"""
    filename: str
    file_type: str
    page_count: int
    pages: list[dict] = field(default_factory=list)
    images: list[dict] = field(default_factory=list)
    tables: list[dict] = field(default_factory=list)
    text_content: str = ""
    metadata: dict = field(default_factory=dict)

class BaseDocumentParser(ABC):
    """Base document parser"""

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.extract_images = self.config.get("extract_images", True)
        self.extract_tables = self.config.get("extract_tables", True)
        self.filter_small_images = self.config.get("filter_small_images", True)

    @abstractmethod
    async def parse(self, file_path: str) -> DocumentData:
        """Parse document"""
        ...

    def _extract_images_from_bytes(self, image_bytes: bytes, img_id: str) -> dict | None:
        """Extract image info from bytes"""
        try:
            img = Image.open(io.BytesIO(image_bytes))
            width, height = img.size
            img_format = img.format.lower() if img.format else "png"

            # Convert to base64
            buffered = io.BytesIO()
            if img_format in ["jpg", "jpeg"]:
                img.save(buffered, format="JPEG")
                mime = "image/jpeg"
            else:
                img.save(buffered, format="PNG")
                mime = "image/png"

            img_base64 = base64.b64encode(buffered.getvalue()).decode()
            size_kb = len(buffered.getvalue()) / 1024

            return {
                "id": img_id,
                "base64": img_base64,
                "mime": mime,
                "width": width,
                "height": height,
                "size": round(size_kb, 2),
                "format": img_format,
            }
        except Exception as e:
            logger.warning(f"Failed to extract image {img_id}: {e}")
            return None

class PDFParser(BaseDocumentParser):
    """PDF document parser"""

    async def parse(self, file_path: str) -> DocumentData:
        """Parse PDF document"""
        import fitz

        doc = fitz.open(file_path)
        pages = []
        all_images = []
        all_tables = []
        text_content = ""
        seen_xrefs = {}

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            text_content += f"\n--- Page {page_num + 1} ---\n{text}"

            images = []
            image_list = page.get_images()
            for img_index, img in enumerate(image_list):
                xref = img[0]
                if xref in seen_xrefs:
                    images.append(seen_xrefs[xref])
                    continue
                
                try:
                    base_image = doc.extract_image(xref)
                except Exception as e:
                    logger.warning(f"Failed to extract image xref={xref} on page {page_num}: {e}")
                    continue

                if not base_image or not base_image.get("image"):
                    logger.warning(f"No image data for xref={xref} on page {page_num}")
                    continue
                
                img_rect = page.get_image_rects(xref)
                if not img_rect:
                    logger.info(f"Skipping image without rect: xref={xref}, page {page_num}")
                    continue
                
                rect = img_rect[0]
                page_width = page.rect.width
                page_height = page.rect.height
                img_width = rect.width
                img_height = rect.height
                y_bottom_normalized = rect.y1 / page_height
                y_top_normalized = rect.y0 / page_height
                
                if self.extract_images and self.filter_small_images:
                    header_threshold = self.config.get("filter_header_threshold", 0.12)
                    footer_threshold = self.config.get("filter_footer_threshold", 0.88)
                    min_width = self.config.get("filter_min_width", 60)
                    min_height = self.config.get("filter_min_height", 40)
                    max_aspect_ratio = self.config.get("filter_max_aspect_ratio", 20)
                    
                    if y_bottom_normalized < header_threshold:
                        logger.info(f"Skipping header image {img_index} on page {page_num}: y_bottom={y_bottom_normalized:.3f} < {header_threshold}")
                        continue
                    
                    if y_top_normalized > footer_threshold:
                        logger.info(f"Skipping footer image {img_index} on page {page_num}: y_top={y_top_normalized:.3f} > {footer_threshold}")
                        continue
                    
                    if img_width < min_width or img_height < min_height:
                        logger.info(f"Skipping small image {img_index} on page {page_num}: w={img_width:.0f} h={img_height:.0f}")
                        continue
                    
                    aspect_ratio = max(img_width / img_height if img_height > 0 else 0, img_height / img_width if img_width > 0 else 0)
                    if aspect_ratio > max_aspect_ratio:
                        logger.info(f"Skipping slender image {img_index} on page {page_num}: ratio={aspect_ratio:.1f}")
                        continue
                
                image_data = self._extract_images_from_bytes(
                    base_image["image"], 
                    f"page_{page_num}_img_{img_index}"
                )
                if image_data:
                    image_data["position"] = {
                        "x": rect.x0,
                        "y": rect.y0,
                        "width": img_width,
                        "height": img_height
                    }
                    images.append(image_data)
                    all_images.append(image_data)
                    seen_xrefs[xref] = image_data
                    logger.info(f"Extracted image: page={page_num + 1}, index={img_index}, id={image_data['id']}, type={image_data.get('format', 'unknown')}, size={image_data['size']}")
            
            images.sort(key=lambda img: (img.get("position", {}).get("y", 0), img.get("position", {}).get("x", 0)))

            for new_idx, img_data in enumerate(images):
                old_id = img_data["id"]
                new_id = f"page_{page_num}_img_{new_idx}"
                img_data["id"] = new_id
                logger.info(f"Reordered image: {old_id} -> {new_id}")

            tables = self._extract_tables_from_page(page, page_num)
            all_tables.extend(tables)
            
            # Page datapage_data = {
                "page_number": page_num + 1,
                "text": text,
                "images": images,
                "tables": tables,
                "width": page.rect.width,
                "height": page.rect.height,
            }
            pages.append(page_data)
        
        doc.close()
        
        return DocumentData(
            filename=Path(file_path).name,
            file_type="pdf",
            page_count=len(pages),
            pages=pages,
            images=all_images,
            tables=all_tables,
            text_content=text_content,
            metadata={"source": "pdf"}
        )
    
    def _extract_tables_from_page(self, page, page_num: int) -> list[dict]:
        """Extract tables from page"""
        tables = []

        try:
            mediabox = page.mediabox
            page_width = float(mediabox.width)
            page_height = float(mediabox.height)

            page_dict = page.get_text("dict")

            if "tables" in page_dict:
                for table_data in page_dict["tables"]:
                    table_dict = {
                        "page": page_num,
                        "bbox": table_data.get("bbox"),
                        "rows": []
                    }

                    if "rows" in table_data:
                        for row in table_data["rows"]:
                            row_cells = []
                            for cell in row:
                                if isinstance(cell, dict):
                                    cell_text = cell.get("text", "").strip()
                                elif isinstance(cell, str):
                                    cell_text = cell.strip()
                                else:
                                    cell_text = str(cell).strip()
                                row_cells.append(cell_text)
                            table_dict["rows"].append(row_cells)

                    if table_dict["rows"]:
                        tables.append(table_dict)
                        logger.debug(f"Extracted table on page {page_num}: {len(table_dict['rows'])} rows")

        except Exception as e:
            logger.debug(f"Table extraction on page {page_num}: {e}")

        if not tables:
            tables = self._simple_table_detection(page, page_num)

        return tables

    def _simple_table_detection(self, page, page_num: int) -> list[dict]:
        """Simple table detection as fallback"""
        tables = []

        try:
            text = page.get_text()
            lines = text.split("\n")

            table_indicators = []
            for i, line in enumerate(lines):
                if self._is_table_row(line):
                    table_indicators.append(i)

            if len(table_indicators) >= 2:
                start_idx = max(0, table_indicators[0] - 1)
                end_idx = min(len(lines), table_indicators[-1] + 1)
                table_lines = lines[start_idx:end_idx]

                if len(table_lines) >= 2:
                    rows = []
                    for line in table_lines:
                        cells = [c.strip() for c in line.split("|") if c.strip()]
                        if not cells:
                            cells = [c.strip() for c in line.split() if c.strip()]
                        if cells:
                            rows.append(cells)

                    if len(rows) >= 2:
                        tables.append({
                            "page": page_num,
                            "bbox": None,
                            "rows": rows
                        })
                        logger.debug(f"Simple table detection on page {page_num}: {len(rows)} rows")

        except Exception as e:
            logger.debug(f"Simple table detection failed on page {page_num}: {e}")

        return tables

    def _is_table_row(self, line: str) -> bool:
        """Check if line is a table row"""
        if not line.strip():
            return False

        separators = ["|", "│", "┌", "┐", "└", "┘", "─", "─", "┼"]
        has_separator = any(sep in line for sep in separators)
        if has_separator:
            return True

        parts = line.split()
        if len(parts) >= 3:
            if all(len(p) > 0 and p not in ["│", "┃", "┆"] for p in parts):
                return True

        return False

class DocxParser(BaseDocumentParser):
    """DOCX document parser"""
    
    async def parse(self, file_path: str) -> DocumentData:
        """Parse DOCX document"""
        try:
            from docx import Document
        except ImportError:
            raise ImportError("python-docx not installed. Run: pip install python-docx")
        
        doc = Document(file_path)
        pages = []
        all_images = []
        all_tables = []
        text_content = ""
        
        # DOCX has no explicit page concept, group paragraphscurrent_page = {
            "page_number": 1,
            "text": "",
            "images": [],
            "tables": [],
            "paragraphs": []
        }
        
        # Extract paragraphsfor para in doc.paragraphs:
            text_content += para.text + "\n"
            current_page["text"] += para.text + "\n"
            current_page["paragraphs"].append({
                "text": para.text,
                "style": para.style.name if para.style else "Normal"
            })
        
        # Extract tablesfor table_idx, table in enumerate(doc.tables):
            table_data = {
                "id": f"table_{table_idx}",
                "rows": []
            }
            for row in table.rows:
                row_data = [cell.text for cell in row.cells]
                table_data["rows"].append(row_data)
            all_tables.append(table_data)
            current_page["tables"].append(table_data)
        
        # Extract imagesfor rel in doc.part.rels.values():
            if "image" in rel.target_ref:
                try:
                    image_data = self._extract_images_from_bytes(
                        rel.target_part.blob,
                        f"img_{len(all_images)}"
                    )
                    if image_data:
                        all_images.append(image_data)
                        current_page["images"].append(image_data)
                except Exception as e:
                    logger.error(f"Error extracting image from docx: {e}")
        
        pages.append(current_page)
        
        return DocumentData(
            filename=Path(file_path).name,
            file_type="docx",
            page_count=1,
            pages=pages,
            images=all_images,
            tables=all_tables,
            text_content=text_content,
            metadata={"source": "docx"}
        )

class XlsxParser(BaseDocumentParser):
    """XLSX document parser"""
    
    @staticmethod
    def _safe_cell_value(cell_value) -> str:
        """Safely convert cell value to string"""
        if cell_value is None:
            return ""
        if isinstance(cell_value, str):
            return cell_value
        if isinstance(cell_value, (int, float, bool)):
            return str(cell_value)
        if isinstance(cell_value, dict):
            return str(cell_value.get("value", ""))
        if hasattr(cell_value, "value"):
            return str(cell_value.value) if cell_value.value is not None else ""
        try:
            return str(cell_value)
        except Exception:
            return ""
    
    async def parse(self, file_path: str) -> DocumentData:
        """Parse XLSX document"""
        try:
            import openpyxl
        except ImportError:
            raise ImportError("openpyxl not installed. Run: pip install openpyxl")
        
        wb = openpyxl.load_workbook(file_path, data_only=True)
        pages = []
        all_tables = []
        all_images = []
        text_content = ""
        
        for sheet_idx, sheet_name in enumerate(wb.sheetnames):
            sheet = wb[sheet_name]
            
            # Get merged cells infomerged_cells = {}
            for merged_range in sheet.merged_cells.ranges:
                min_col, min_row, max_col, max_row = merged_range.bounds
                for row in range(min_row, max_row + 1):
                    for col in range(min_col, max_col + 1):
                        merged_cells[(row, col)] = {
                            "is_merged": True,
                            "is_master": (row == min_row and col == min_col),
                            "master_row": min_row,
                            "master_col": min_col,
                            "rowspan": max_row - min_row + 1,
                            "colspan": max_col - min_col + 1
                        }
            
            # Extract table data with merged cells infotable_data = {
                "id": f"sheet_{sheet_idx}",
                "name": sheet_name,
                "rows": [],
                "merged_cells": merged_cells
            }
            
            sheet_text = ""
            for row_idx, row in enumerate(sheet.iter_rows(values_only=True), 1):
                row_data = []
                for col_idx, cell_value in enumerate(row, 1):
                    cell_str = self._safe_cell_value(cell_value)

                    cell_info = {
                        "value": cell_str,
                        "row": row_idx,
                        "col": col_idx
                    }
                    
                    # Check if merged cellif (row_idx, col_idx) in merged_cells:
                        merge_info = merged_cells[(row_idx, col_idx)]
                        cell_info.update(merge_info)
                    
                    row_data.append(cell_info)
                
                table_data["rows"].append(row_data)
                
                # Generate text representationtext_row = []
                for cell in row_data:
                    if cell.get("is_master", True) or not cell.get("is_merged", False):
                        text_row.append(cell["value"])
                sheet_text += " | ".join(text_row) + "\n"
            
            all_tables.append(table_data)
            text_content += f"=== Sheet: {sheet_name} ===\n{sheet_text}\n"
            
            # Extract imagesfor image in sheet._images:
                try:
                    img_bytes = getattr(image, '_data', None)
                    if callable(img_bytes):
                        img_bytes = img_bytes()
                    elif hasattr(image, 'blob'):
                        img_bytes = image.blob
                    else:
                        continue
                    image_data = self._extract_images_from_bytes(
                        img_bytes,
                        f"sheet_{sheet_idx}_img_{len(all_images)}"
                    )
                    if image_data:
                        all_images.append(image_data)
                except Exception as e:
                    logger.error(f"Error extracting image from xlsx: {e}")
            
            pages.append({
                "page_number": sheet_idx + 1,
                "text": sheet_text,
                "tables": [table_data],
                "images": []
            })
        
        wb.close()
        
        return DocumentData(
            filename=Path(file_path).name,
            file_type="xlsx",
            page_count=len(pages),
            pages=pages,
            images=all_images,
            tables=all_tables,
            text_content=text_content,
            metadata={"source": "xlsx"}
        )

class PptxParser(BaseDocumentParser):
    """PPTX document parser"""
    
    async def parse(self, file_path: str) -> DocumentData:
        """Parse PPTX document"""
        try:
            from pptx import Presentation
        except ImportError:
            raise ImportError("python-pptx not installed. Run: pip install python-pptx")
        
        prs = Presentation(file_path)
        pages = []
        all_images = []
        all_tables = []
        text_content = ""
        
        for slide_idx, slide in enumerate(prs.slides):
            slide_text = ""
            slide_images = []
            slide_tables = []
            
            # Extract textfor shape in slide.shapes:
                if hasattr(shape, "text"):
                    slide_text += shape.text + "\n"
                
                # Extract imagesif shape.shape_type == 13:  # Picture
                    try:
                        image = shape.image
                        image_data = self._extract_images_from_bytes(
                            image.blob,
                            f"slide_{slide_idx}_img_{len(all_images)}"
                        )
                        if image_data:
                            slide_images.append(image_data)
                            all_images.append(image_data)
                    except Exception as e:
                        logger.error(f"Error extracting image from pptx: {e}")
                
                # Extract tablesif shape.has_table:
                    table = shape.table
                    table_data = {
                        "id": f"slide_{slide_idx}_table_{len(slide_tables)}",
                        "rows": []
                    }
                    for row in table.rows:
                        row_data = [cell.text for cell in row.cells]
                        table_data["rows"].append(row_data)
                    slide_tables.append(table_data)
                    all_tables.append(table_data)
            
            text_content += f"=== Slide {slide_idx + 1} ===\n{slide_text}\n"
            
            pages.append({
                "page_number": slide_idx + 1,
                "text": slide_text,
                "images": slide_images,
                "tables": slide_tables
            })
        
        return DocumentData(
            filename=Path(file_path).name,
            file_type="pptx",
            page_count=len(pages),
            pages=pages,
            images=all_images,
            tables=all_tables,
            text_content=text_content,
            metadata={"source": "pptx"}
        )

class UniversalDocumentParser:
    """Universal document parser - selects parser based on file type"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.parsers = {
            ".pdf": PDFParser(config),
            ".docx": DocxParser(config),
            ".xlsx": XlsxParser(config),
            ".pptx": PptxParser(config),
        }
    
    async def parse(self, file_path: str) -> DocumentData:
        """Parse document"""
        path = Path(file_path)
        ext = path.suffix.lower()
        
        if ext not in self.parsers:
            raise ValueError(f"Unsupported file format: {ext}. Supported formats: {list(self.parsers.keys())}")
        
        parser = self.parsers[ext]
        logger.info(f"Parsing {file_path} with {parser.__class__.__name__}")
        
        return await parser.parse(file_path)
    
    def get_supported_formats(self) -> list[str]:
        """Get supported file formats"""
        return list(self.parsers.keys())
