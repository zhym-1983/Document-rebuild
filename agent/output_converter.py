"""
Output Format Converter - Supports multiple output formats
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

class OutputConverter:
    """Output format converter - convert HTML to other formats"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
    
    async def convert(self, html_content: str, output_format: str, output_path: str) -> str:
        """
        Convert HTML to specified formatArgs:
            html_content: HTML content
            output_format: Output format (html, docx, pdf)
            output_path: Output file path
        
        Returns:
            Output file path
        """
        if output_format == "html":
            return await self._save_html(html_content, output_path)
        elif output_format == "docx":
            return await self._convert_to_docx(html_content, output_path)
        elif output_format == "pdf":
            return await self._convert_to_pdf(html_content, output_path)
        else:
            raise ValueError(f"Unsupported output format: {output_format}")
    
    async def _save_html(self, html_content: str, output_path: str) -> str:
        """Save HTML file"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, "w", encoding="utf-8") as f:
            f.write(html_content)
        
        logger.info(f"HTML saved to: {path}")
        return str(path)
    
    async def _convert_to_docx(self, html_content: str, output_path: str) -> str:
        """Convert HTML to DOCX"""
        try:
            from docx import Document
            from docx.shared import Pt, Inches, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from bs4 import BeautifulSoup
            import base64
            import io
            import re
        except ImportError:
            raise ImportError("python-docx and beautifulsoup4 are required for DOCX conversion")

        soup = BeautifulSoup(html_content, "lxml")
        doc = Document()

        title = soup.find("title")
        if title:
            doc.add_heading(title.get_text(), level=0)

        body = soup.find("body")
        if not body:
            body = soup

        image_counter = [0]

        def save_inline_image(doc, src: str, width: Inches = None, is_standalone: bool = True):
            """Save inline image from data URI or URL"""
            try:
                if src.startswith("data:image/"):
                    match = re.match(r'data:image/(\w+);base64,(.+)', src)
                    if match:
                        ext = match.group(1)
                        b64_data = match.group(2)
                        image_bytes = base64.b64decode(b64_data)
                        image_stream = io.BytesIO(image_bytes)
                        image_counter[0] += 1

                        if is_standalone:
                            para = doc.add_paragraph()
                            para.paragraph_format.space_before = Pt(0)
                            para.paragraph_format.space_after = Pt(0)
                            run = para.add_run()
                        else:
                            run = doc.add_paragraph().add_run()
                            run.paragraph_format.space_before = Pt(0)
                            run.paragraph_format.space_after = Pt(0)
                        run.add_picture(image_stream, width=width or Inches(5.5))
                        return True
                elif src.startswith("http://") or src.startswith("https://"):
                    import urllib.request
                    image_counter[0] += 1
                    image_stream = io.BytesIO(urllib.request.urlopen(src).read())
                    para = doc.add_paragraph()
                    para.paragraph_format.space_before = Pt(0)
                    para.paragraph_format.space_after = Pt(0)
                    run = para.add_run()
                    run.add_picture(image_stream, width=width or Inches(5.5))
                    return True
            except Exception as e:
                logger.warning(f"Failed to add image: {e}")
            return False

        def process_element(element, doc, prev_was_image: bool = False):
            """Process a single element and its children recursively"""
            if not hasattr(element, 'name') or not element.name:
                return prev_was_image

            name = element.name.lower() if element.name else ""

            if name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
                level = int(name[1])
                text = element.get_text().strip()
                if text:
                    doc.add_heading(text, level=level)
                return False
            elif name == "p":
                text = element.get_text().strip()
                img_src = element.find("img")
                if img_src and img_src.get("src"):
                    if save_inline_image(doc, img_src["src"], is_standalone=True):
                        if text:
                            para = doc.add_paragraph(text)
                            para.paragraph_format.space_before = Pt(2)
                            para.paragraph_format.space_after = Pt(6)
                        return True
                elif text:
                    para = doc.add_paragraph()
                    para.add_run(text)
                    return False
                return prev_was_image
            elif name in ["ul", "ol"]:
                for li in element.find_all("li", recursive=False):
                    text = li.get_text().strip()
                    if text:
                        doc.add_paragraph(text, style="List Bullet")
                return False
            elif name == "table":
                self._add_table_to_docx(doc, element)
                return False
            elif name == "img":
                src = element.get("src", "")
                if src:
                    save_inline_image(doc, src, is_standalone=True)
                    return True
            elif name in ["div", "section", "article", "span"]:
                last_was_image = prev_was_image
                for child in element.children:
                    if hasattr(child, 'name') and child.name:
                        last_was_image = process_element(child, doc, last_was_image)
                return last_was_image
            return prev_was_image

        last_was_image = False
        for element in body.children:
            last_was_image = process_element(element, doc, last_was_image)

        if image_counter[0] == 0:
            for img in body.find_all("img"):
                src = img.get("src", "")
                if src:
                    save_inline_image(doc, src, is_standalone=True)

        if len(doc.paragraphs) <= 1 and not doc.tables and image_counter[0] == 0:
            for element in body.find_all(["p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "img"], recursive=True):
                if element.name == "img":
                    src = element.get("src", "")
                    if src:
                        save_inline_image(doc, src, is_standalone=True)
                else:
                    text = element.get_text().strip()
                    if text and element.name in ["p"]:
                        doc.add_paragraph(text)
                    elif text and element.name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
                        level = int(element.name[1])
                        doc.add_heading(text, level=level)
                    elif text and element.name == "li":
                        doc.add_paragraph(text, style="List Bullet")

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(path)

        file_size = path.stat().st_size
        logger.info(f"DOCX saved to: {path} (size: {file_size} bytes, images: {image_counter[0]})")

        if file_size < 1000:
            logger.warning(f"DOCX file size is suspiciously small ({file_size} bytes), content may be empty")

        return str(path)
    
    def _add_table_to_docx(self, doc, table_element):
        """Add table to DOCX"""
        try:
            from docx import Document
            from docx.oxml.ns import qn
            from docx.oxml import OxmlElement
        except ImportError:
            return

        rows = table_element.find_all("tr")
        if not rows:
            return

        cols = max(len(row.find_all(["td", "th"])) for row in rows)
        if cols == 0:
            return

        table = doc.add_table(rows=len(rows), cols=cols)
        table.style = 'Light Shading Accent 1'

        for i, row in enumerate(rows):
            cells = row.find_all(["td", "th"])
            for j, cell in enumerate(cells):
                if j < cols:
                    cell_text = cell.get_text().strip()
                    table.rows[i].cells[j].text = cell_text
    
    async def _convert_to_pdf(self, html_content: str, output_path: str) -> str:
        """Convert HTML to PDF"""
        modified_html = self._prepare_html_for_pdf(html_content)
        try:
            result = await self._convert_to_pdf_alternative(modified_html, output_path)
        except Exception as e:
            logger.warning(f"xhtml2pdf failed: {e}, switching to reportlab")
            result = None

        if result:
            file_size = Path(result).stat().st_size
            if file_size > 10000:
                with open(result, 'rb') as f:
                    content = f.read()
                text = content.decode('latin-1', errors='replace')
                if '/FontFile' in text:
                    return result

        logger.info("Using reportlab for PDF generation (xhtml2pdf cannot embed CJK fonts on Windows)")
        return await self._convert_to_pdf_reportlab(html_content, output_path)

    def _prepare_html_for_pdf(self, html_content: str) -> str:
        """Prepare HTML content for PDF conversion with proper font support"""
        import re
        import os

        font_face_rules = []
        font_family_fallbacks = []

        font_configs = [
            ('C:/Windows/Fonts/msyh.ttc', 'PDF-YaHei', 0, ['Microsoft YaHei']),
            ('C:/Windows/Fonts/msyhbd.ttc', 'PDF-YaHei-Bold', 0, []),
            ('C:/Windows/Fonts/simsun.ttc', 'PDF-SimSun', 0, ['SimSun', 'SimSun-ExtB']),
            ('C:/Windows/Fonts/simhei.ttf', 'PDF-SimHei', None, ['SimHei']),
            ('C:/Windows/Fonts/mingliub.ttc', 'PDF-MingLiu', 0, ['MingLiU', 'PMingLiU']),
            ('C:/Windows/Fonts/msgothic.ttc', 'PDF-MSGothic', 0, ['MS Gothic']),
            ('C:/Windows/Fonts/msmincho.ttc', 'PDF-MSMincho', 0, ['MS Mincho']),
            ('C:/Windows/Fonts/malgun.ttf', 'PDF-MalgunGothic', None, ['Malgun Gothic']),
            ('C:/Windows/Fonts/malgunbd.ttf', 'PDF-MalgunGothic-Bold', None, []),
            ('C:/Windows/Fonts/msyh.ttc', 'PDF-YaHei-fallback', 1, []),
        ]

        seen_faces = set()
        for font_path, font_name, subfont_index, aliases in font_configs:
            if os.path.exists(font_path) and font_path not in seen_faces:
                seen_faces.add(font_path)
                bare_path = font_path.replace('\\', '/')
                font_face_rules.append(f'''    @font-face {{
        font-family: "{font_name}";
        src: url("{bare_path}");
        -pdf-font-object: "{font_name}";
    }}''')
                font_family_fallbacks.append(f'"{font_name}"')
                for alias in aliases:
                    font_family_fallbacks.append(f'"{alias}"')

        all_fonts = list(dict.fromkeys(font_family_fallbacks))
        font_family_value = ", ".join(all_fonts + ["Arial", "Helvetica", "sans-serif"])

        if '@font-face' not in html_content:
            font_css = f'''
<style>
{chr(10).join(font_face_rules)}

body, p, div, span, td, th, h1, h2, h3, h4, h5, h6, li, tr, table {{
    font-family: {font_family_value};
}}
table {{
    border-collapse: collapse;
    width: 100%;
}}
td, th {{
    border: 1px solid #ccc;
    padding: 8px;
}}
img {{
    max-width: 100%;
    height: auto;
}}
</style>'''
            if '<head>' in html_content:
                html_content = html_content.replace('<head>', '<head>' + font_css)
            elif '<html>' in html_content:
                html_content = html_content.replace('<html>', '<html><head>' + font_css + '</head>')
            else:
                html_content = font_css + html_content
        return html_content

    async def _convert_to_pdf_alternative(self, html_content: str, output_path: str) -> str:
        """Convert HTML to PDF using xhtml2pdf"""
        try:
            from xhtml2pdf import pisa
        except ImportError:
            logger.warning("xhtml2pdf not available, using reportlab fallback")
            return await self._convert_to_pdf_reportlab(html_content, output_path)

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(path, "wb") as pdf_file:
                pisaStatus = pisa.CreatePDF(
                    html_content.encode('utf-8') if isinstance(html_content, str) else html_content,
                    dest=pdf_file,
                    encoding='utf-8'
                )

            file_size = path.stat().st_size
            logger.info(f"PDF saved to: {path} (size: {file_size} bytes) using xhtml2pdf")

            if hasattr(pisaStatus, 'err') and pisaStatus.err:
                logger.warning(f"xhtml2pdf reported errors ({pisaStatus.err} errors), trying reportlab fallback")
                return await self._convert_to_pdf_reportlab(html_content, output_path)

            if file_size < 1000:
                logger.warning(f"xhtml2pdf output too small ({file_size} bytes), trying reportlab fallback")
                return await self._convert_to_pdf_reportlab(html_content, output_path)

            return str(path)
        except Exception as e:
            logger.warning(f"xhtml2pdf conversion failed: {e}, trying reportlab fallback")
            return await self._convert_to_pdf_reportlab(html_content, output_path)

    async def _convert_to_pdf_reportlab(self, html_content: str, output_path: str) -> str:
        """Fallback method to convert HTML to PDF using reportlab"""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, KeepTogether
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm
            from reportlab.lib import colors
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from bs4 import BeautifulSoup
            import base64
            import io as io_module
            import re
            import os
        except ImportError:
            raise ImportError("reportlab and beautifulsoup4 are required for PDF conversion")

        soup = BeautifulSoup(html_content, "lxml")
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        page_width, page_height = A4
        left_margin = 20*mm
        right_margin = 20*mm
        top_margin = 20*mm
        bottom_margin = 20*mm
        content_width = page_width - left_margin - right_margin

        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            leftMargin=left_margin,
            rightMargin=right_margin,
            topMargin=top_margin,
            bottomMargin=bottom_margin
        )

        styles = getSampleStyleSheet()

        font_normal = 'Helvetica'
        font_bold = 'Helvetica-Bold'
        font_italic = 'Helvetica-Oblique'

        registered_fonts = []

        font_paths = [
            ('C:/Windows/Fonts/msyh.ttc', 'PDF-YaHei', 0),
            ('C:/Windows/Fonts/msyhbd.ttc', 'PDF-YaHei-Bold', 0),
            ('C:/Windows/Fonts/msyhl.ttc', 'PDF-YaHei-Light', 0),
            ('C:/Windows/Fonts/simsun.ttc', 'PDF-SimSun', 0),
            ('C:/Windows/Fonts/simhei.ttf', 'PDF-SimHei', None),
            ('C:/Windows/Fonts/mingliub.ttc', 'PDF-MingLiu', 0),
            ('C:/Windows/Fonts/msgothic.ttc', 'PDF-MSGothic', 0),
            ('C:/Windows/Fonts/msmincho.ttc', 'PDF-MSMincho', 0),
            ('C:/Windows/Fonts/malgun.ttf', 'PDF-MalgunGothic', None),
            ('C:/Windows/Fonts/malgunbd.ttf', 'PDF-MalgunGothic-Bold', None),
            ('C:/Windows/Fonts/msyh.ttc', 'PDF-YaHei-fallback', 1),
        ]

        for font_path, font_name, subfont_index in font_paths:
            if os.path.exists(font_path):
                try:
                    if subfont_index is not None:
                        pdfmetrics.registerFont(TTFont(font_name, font_path, subfontIndex=subfont_index))
                    else:
                        pdfmetrics.registerFont(TTFont(font_name, font_path))
                    registered_fonts.append(font_name)
                except Exception as e:
                    logger.warning(f"Failed to register font {font_name} from {font_path}: {e}")
            else:
                logger.debug(f"Font not found: {font_path}")

        if registered_fonts:
            logger.info(f"Registered fonts for PDF: {registered_fonts}")
        else:
            logger.warning("No CJK fonts registered, PDF will use Helvetica (CJK text may not render)")

        preferred_order = ['PDF-YaHei', 'PDF-SimSun', 'PDF-MingLiu', 'PDF-MSGothic', 'PDF-MalgunGothic']
        for preferred in preferred_order:
            if preferred in registered_fonts:
                font_normal = preferred
                font_bold = preferred
                font_italic = preferred
                logger.info(f"Using primary font: {font_normal}")
                break

        if font_normal == 'Helvetica':
            logger.info("No Windows CJK fonts found, trying Linux font paths")
            linux_fonts = [
                '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
                '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
                '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
            ]
            for lfont in linux_fonts:
                if os.path.exists(lfont):
                    try:
                        pdfmetrics.registerFont(TTFont('PDF-CJK', lfont))
                        font_normal = 'PDF-CJK'
                        font_bold = 'PDF-CJK'
                        font_italic = 'PDF-CJK'
                        registered_fonts.append('PDF-CJK')
                        logger.info(f"Registered Linux CJK font: {lfont}")
                        break
                    except Exception as e:
                        logger.warning(f"Failed to register {lfont}: {e}")

        def _select_font_for_text(text):
            """Select best font for text based on Unicode ranges"""
            if not text:
                return font_normal
            for c in text:
                if '\uAC00' <= c <= '\uD7AF' or '\u1100' <= c <= '\u11FF' or '\u3130' <= c <= '\u318F':
                    if 'PDF-MalgunGothic' in registered_fonts:
                        return 'PDF-MalgunGothic'
                    break
            for c in text:
                if '\u3040' <= c <= '\u309F' or '\u30A0' <= c <= '\u30FF':
                    if 'PDF-MSGothic' in registered_fonts:
                        return 'PDF-MSGothic'
                    break
            return font_normal

        _style_cache = {}
        def _get_style_for_font(font_name, base_style, parent_style, **kwargs):
            """Get or create a ParagraphStyle for a specific font"""
            cache_key = (font_name, base_style)
            if cache_key in _style_cache:
                return _style_cache[cache_key]
            style = ParagraphStyle(
                f'{base_style}_{font_name}',
                parent=parent_style,
                fontName=font_name,
                **kwargs
            )
            _style_cache[cache_key] = style
            return style

        _normal_base = ParagraphStyle(
            '_NormalBase',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            spaceAfter=6,
        )

        _heading_base = ParagraphStyle(
            '_HeadingBase',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#444444'),
            spaceAfter=8,
            leading=18,
        )

        _subheading_base = ParagraphStyle(
            '_SubHeadingBase',
            parent=styles['Heading3'],
            fontSize=12,
            textColor=colors.HexColor('#555555'),
            spaceAfter=6,
            leading=16,
        )

        _title_base = ParagraphStyle(
            '_TitleBase',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#333333'),
            spaceAfter=10,
            leading=20,
        )

        body = soup.find("body")
        if not body:
            body = soup

        story = []
        last_was_image = False

        def process_element(element, story, prev_was_image):
            """Process a single element recursively"""
            nonlocal last_was_image
            if not hasattr(element, 'name') or not element.name:
                return False

            name = element.name.lower() if element.name else ""

            if name in ["h1"]:
                text = element.get_text().strip()
                if text:
                    story.append(Spacer(1, 8))
                    story.append(Paragraph(text, _get_style_for_font(font_bold, 'Title', _title_base)))
                    story.append(Spacer(1, 4))
                    last_was_image = False
            elif name in ["h2", "h3"]:
                text = element.get_text().strip()
                if text:
                    if not last_was_image:
                        story.append(Spacer(1, 6))
                    if name == "h3":
                        style = _get_style_for_font(font_bold, 'SubHeading', _subheading_base)
                    else:
                        style = _get_style_for_font(font_bold, 'Heading', _heading_base)
                    story.append(Paragraph(text, style))
                    story.append(Spacer(1, 4))
                    last_was_image = False
            elif name == "p":
                text = element.get_text().strip()
                img = element.find("img")
                if img:
                    src = img.get("src", "")
                    if src.startswith("data:image/"):
                        match = re.match(r'data:image/(\w+);base64,(.+)', src)
                        if match:
                            b64_data = match.group(2)
                            try:
                                image_bytes = base64.b64decode(b64_data)
                                img_io = io_module.BytesIO(image_bytes)

                                from PIL import Image as PILImage
                                pil_img = PILImage.open(img_io)
                                orig_width, orig_height = pil_img.size
                                aspect = orig_height / orig_width if orig_width > 0 else 1

                                max_width = content_width
                                img_width = max_width
                                img_height = img_width * aspect

                                if img_height > page_height * 0.5:
                                    img_height = page_height * 0.5
                                    img_width = img_height / aspect

                                if last_was_image:
                                    story.append(Spacer(1, 2))
                                story.append(Image(img_io, width=img_width, height=img_height))
                                story.append(Spacer(1, 4))
                                last_was_image = True
                            except Exception as e:
                                logger.warning(f"Failed to add image to PDF: {e}")
                                last_was_image = False
                    if text:
                        font_name = _select_font_for_text(text)
                        style = _get_style_for_font(font_name, 'Normal', _normal_base)
                        story.append(Paragraph(text, style))
                elif text:
                    if not last_was_image:
                        story.append(Spacer(1, 4))
                    font_name = _select_font_for_text(text)
                    style = _get_style_for_font(font_name, 'Normal', _normal_base)
                    story.append(Paragraph(text, style))
                    last_was_image = False
            elif name == "img":
                src = element.get("src", "")
                if src.startswith("data:image/"):
                    match = re.match(r'data:image/(\w+);base64,(.+)', src)
                    if match:
                        b64_data = match.group(2)
                        try:
                            image_bytes = base64.b64decode(b64_data)
                            img_io = io_module.BytesIO(image_bytes)

                            from PIL import Image as PILImage
                            pil_img = PILImage.open(img_io)
                            orig_width, orig_height = pil_img.size
                            aspect = orig_height / orig_width if orig_width > 0 else 1

                            max_width = content_width
                            img_width = max_width
                            img_height = img_width * aspect

                            if img_height > page_height * 0.5:
                                img_height = page_height * 0.5
                                img_width = img_height / aspect

                            if last_was_image:
                                story.append(Spacer(1, 2))
                            story.append(Image(img_io, width=img_width, height=img_height))
                            story.append(Spacer(1, 4))
                            last_was_image = True
                        except Exception as e:
                            logger.warning(f"Failed to add image to PDF: {e}")
                            last_was_image = False
            elif name in ["ul", "ol"]:
                if not last_was_image:
                    story.append(Spacer(1, 4))
                for li in element.find_all("li", recursive=False):
                    text = li.get_text().strip()
                    if text:
                        font_name = _select_font_for_text(text)
                        style = _get_style_for_font(font_name, 'Normal', _normal_base)
                        story.append(Paragraph(f"\u2022 {text}", style))
                        story.append(Spacer(1, 2))
                story.append(Spacer(1, 4))
                last_was_image = False
            elif name == "table":
                rows = element.find_all("tr")
                if rows:
                    table_data = []
                    max_col_widths = []

                    for row in rows:
                        cells = row.find_all(["td", "th"])
                        row_data = []
                        for cell in cells:
                            cell_text = cell.get_text().strip()
                            row_data.append(cell_text)
                        if row_data:
                            table_data.append(row_data)

                    if table_data:
                        num_cols = max(len(row) for row in table_data) if table_data else 0
                        if num_cols > 0:
                            col_width = content_width / num_cols
                            col_widths = [col_width] * num_cols

                            _all_table_text = ' '.join(' '.join(row) for row in table_data)
                            _table_font = _select_font_for_text(_all_table_text)

                            for row in table_data:
                                for i, cell_text in enumerate(row):
                                    from reportlab.pdfbase.pdfmetrics import stringWidth
                                    cell_w = stringWidth(cell_text, _table_font, 9) + 12
                                    if i >= len(max_col_widths):
                                        max_col_widths.append(cell_w)
                                    elif cell_w > max_col_widths[i]:
                                        max_col_widths[i] = cell_w

                            total_max = sum(max_col_widths) if max_col_widths else content_width
                            if total_max > content_width and max_col_widths:
                                scale = content_width / total_max
                                col_widths = [w * scale for w in max_col_widths]
                            else:
                                col_widths = max_col_widths if max_col_widths else [content_width / num_cols] * num_cols

                            t = Table(table_data, colWidths=col_widths, repeatRows=1)
                            table_style = TableStyle([
                                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A90A4')),
                                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                                ('FONTNAME', (0, 0), (-1, 0), font_bold),
                                ('FONTNAME', (0, 1), (-1, -1), _table_font),
                                ('FONTSIZE', (0, 0), (-1, -1), 9),
                                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                                ('TOPPADDING', (0, 0), (-1, -1), 6),
                                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
                                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                            ])
                            t.setStyle(table_style)

                            if not last_was_image:
                                story.append(Spacer(1, 6))
                            story.append(KeepTogether([t]))
                            story.append(Spacer(1, 8))
                            last_was_image = False
            elif name in ["div", "section", "article", "span"]:
                for child in element.children:
                    if hasattr(child, 'name') and child.name:
                        process_element(child, story, last_was_image)
            return False

        for element in body.children:
            process_element(element, story, last_was_image)

        if len(story) == 0:
            for element in body.find_all(["p", "h1", "h2", "h3"], recursive=True):
                text = element.get_text().strip()
                if text:
                    if element.name == "p":
                        font_name = _select_font_for_text(text)
                        style = _get_style_for_font(font_name, 'Normal', _normal_base)
                        story.append(Paragraph(text, style))
                    elif element.name == "h1":
                        story.append(Paragraph(text, _get_style_for_font(font_bold, 'Title', _title_base)))
                    elif element.name in ["h2", "h3"]:
                        s = _get_style_for_font(font_bold, 'Heading', _heading_base) if element.name == "h2" else _get_style_for_font(font_bold, 'SubHeading', _subheading_base)
                        story.append(Paragraph(text, s))
                    story.append(Spacer(1, 4))

        doc.build(story)

        file_size = path.stat().st_size
        logger.info(f"PDF saved to: {path} (size: {file_size} bytes) using reportlab")

        if file_size < 1000:
            logger.warning(f"PDF file size is suspiciously small ({file_size} bytes)")

        return str(path)

    def get_supported_formats(self) -> list[str]:
        """Get supported output formats"""
        return ["html", "docx", "pdf"]
