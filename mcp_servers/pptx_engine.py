"""
Executive PowerPoint Presentation Engine
Uses python-pptx to generate high-design, 16:9 widescreen enterprise presentations.
"""

from typing import List, Dict, Any, Optional
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor


# Theme Palette: Modern Corporate Slate & Tech Blue
PALETTE = {
    "bg_dark": RGBColor(15, 23, 42),       # #0F172A (Navy slate)
    "bg_light": RGBColor(248, 250, 252),   # #F8FAFC (Soft gray/white)
    "card_bg": RGBColor(255, 255, 255),    # #FFFFFF
    "card_border": RGBColor(226, 232, 240),# #E2E8F0
    "primary": RGBColor(37, 99, 235),      # #2563EB (Tech Blue)
    "primary_dark": RGBColor(30, 58, 138), # #1E3A8A
    "accent_emerald": RGBColor(16, 185, 129), # #10B981
    "accent_rose": RGBColor(244, 63, 94),  # #F43F5E
    "text_dark": RGBColor(15, 23, 42),     # #0F172A
    "text_muted": RGBColor(100, 116, 139), # #64748B
    "text_light": RGBColor(241, 245, 249), # #F1F5F9
}


class PresentationBuilder:
    def __init__(self, title: str = "Executive Analysis Deck"):
        self.prs = Presentation()
        # Set standard 16:9 widescreen
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.blank_layout = self.prs.slide_layouts[6]
        self.title = title

    def _set_slide_bg(self, slide, color: RGBColor):
        """Creates a full-bleed colored background rectangle."""
        bg = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), self.prs.slide_width, self.prs.slide_height
        )
        bg.fill.solid()
        bg.fill.fore_color.rgb = color
        bg.line.fill.background()
        return bg

    def _add_header(self, slide, title_text: str, subtitle_text: Optional[str] = None):
        """Adds a unified styled header across standard content slides."""
        # Header banner text box
        header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(11.7), Inches(1.1))
        tf = header_box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        p = tf.paragraphs[0]
        p.text = title_text
        p.font.size = Pt(24)
        p.font.bold = True
        p.font.color.rgb = PALETTE["text_dark"]
        p.font.name = "Arial"

        if subtitle_text:
            p2 = tf.add_paragraph()
            p2.text = subtitle_text
            p2.font.size = Pt(12)
            p2.font.color.rgb = PALETTE["text_muted"]
            p2.font.name = "Arial"
            p2.space_before = Pt(4)

        # Subtle divider line
        divider = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.5), Inches(11.7), Inches(0.02)
        )
        divider.fill.solid()
        divider.fill.fore_color.rgb = PALETTE["card_border"]
        divider.line.fill.background()

    def add_title_slide(self, title: str, subtitle: str, author: str = "DataToDeck", date_str: str = "August 2026"):
        """Hero Dark Title Slide with Tech Accent."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._set_slide_bg(slide, PALETTE["bg_dark"])

        # Accent Bar
        accent = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(1.2), Inches(2.2), Inches(0.8), Inches(0.08)
        )
        accent.fill.solid()
        accent.fill.fore_color.rgb = PALETTE["primary"]
        accent.line.fill.background()

        # Title & Subtitle Box
        box = slide.shapes.add_textbox(Inches(1.2), Inches(2.5), Inches(10.8), Inches(3.2))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        p1 = tf.paragraphs[0]
        p1.text = title
        p1.font.size = Pt(36)
        p1.font.bold = True
        p1.font.color.rgb = PALETTE["text_light"]
        p1.font.name = "Arial"

        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(18)
        p2.font.color.rgb = PALETTE["text_muted"]
        p2.font.name = "Arial"
        p2.space_before = Pt(14)

        # Metadata Footer
        foot_box = slide.shapes.add_textbox(Inches(1.2), Inches(6.0), Inches(10.8), Inches(0.6))
        tf_foot = foot_box.text_frame
        p_foot = tf_foot.paragraphs[0]
        p_foot.text = f"Prepared by: {author}  •  {date_str}"
        p_foot.font.size = Pt(12)
        p_foot.font.color.rgb = PALETTE["text_muted"]

        return slide

    def add_executive_summary_slide(self, title: str, bullets: List[str], highlight_text: Optional[str] = None):
        """Executive Summary with key takeaways and optional highlighted banner card."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._set_slide_bg(slide, PALETTE["bg_light"])
        self._add_header(slide, title, "High-Level Findings & Strategic Overview")

        # Main Card Container
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.8), Inches(11.7), Inches(4.9)
        )
        card.fill.solid()
        card.fill.fore_color.rgb = PALETTE["card_bg"]
        card.line.color.rgb = PALETTE["card_border"]
        card.line.width = Pt(1)

        # Bullets inside Card
        box = slide.shapes.add_textbox(Inches(1.2), Inches(2.1), Inches(11.0), Inches(3.2))
        tf = box.text_frame
        tf.word_wrap = True

        for i, bullet in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"•  {bullet}"
            p.font.size = Pt(14)
            p.font.color.rgb = PALETTE["text_dark"]
            p.font.name = "Arial"
            p.space_after = Pt(12)

        if highlight_text:
            # Highlight Callout Box at bottom of card
            h_box = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.2), Inches(5.4), Inches(10.9), Inches(1.0)
            )
            h_box.fill.solid()
            h_box.fill.fore_color.rgb = RGBColor(239, 246, 255) # Light blue
            h_box.line.color.rgb = PALETTE["primary"]
            h_box.line.width = Pt(1)

            htf = h_box.text_frame
            htf.word_wrap = True
            hp = htf.paragraphs[0]
            hp.text = f"⚡ Strategic Takeaway: {highlight_text}"
            hp.font.size = Pt(12)
            hp.font.bold = True
            hp.font.color.rgb = PALETTE["primary_dark"]
            hp.alignment = PP_ALIGN.CENTER

        return slide

    def add_kpi_dashboard_slide(self, title: str, subtitle: str, kpis: List[Dict[str, Any]]):
        """
        KPI Metric Dashboard with stylish metric cards.
        Each KPI: {"metric": "$12.4M", "label": "Annual Recurring Revenue", "change": "+18.2% YoY", "status": "positive"/"negative"/"neutral"}
        """
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._set_slide_bg(slide, PALETTE["bg_light"])
        self._add_header(slide, title, subtitle)

        num_cards = len(kpis)
        if num_cards == 0:
            return slide

        total_width = 11.7
        gap = 0.3
        card_width = (total_width - (gap * (num_cards - 1))) / num_cards
        card_height = 4.2
        start_x = 0.8
        start_y = 2.0

        for i, kpi in enumerate(kpis):
            x = start_x + i * (card_width + gap)
            # Card shape
            card = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(start_y), Inches(card_width), Inches(card_height)
            )
            card.fill.solid()
            card.fill.fore_color.rgb = PALETTE["card_bg"]
            card.line.color.rgb = PALETTE["card_border"]
            card.line.width = Pt(1)

            # Top accent bar on card
            top_bar = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(start_y), Inches(card_width), Inches(0.1)
            )
            top_bar.fill.solid()
            status = kpi.get("status", "neutral")
            if status == "positive":
                top_bar.fill.fore_color.rgb = PALETTE["accent_emerald"]
            elif status == "negative":
                top_bar.fill.fore_color.rgb = PALETTE["accent_rose"]
            else:
                top_bar.fill.fore_color.rgb = PALETTE["primary"]
            top_bar.line.fill.background()

            # Content inside Card
            tb = slide.shapes.add_textbox(Inches(x + 0.25), Inches(start_y + 0.5), Inches(card_width - 0.5), Inches(3.2))
            tf = tb.text_frame
            tf.word_wrap = True

            # Label
            p_lbl = tf.paragraphs[0]
            p_lbl.text = kpi.get("label", "").upper()
            p_lbl.font.size = Pt(11)
            p_lbl.font.bold = True
            p_lbl.font.color.rgb = PALETTE["text_muted"]
            p_lbl.space_after = Pt(14)

            # Big Number Metric
            p_val = tf.add_paragraph()
            p_val.text = str(kpi.get("metric", "0"))
            p_val.font.size = Pt(32)
            p_val.font.bold = True
            p_val.font.color.rgb = PALETTE["text_dark"]
            p_val.space_after = Pt(12)

            # Change badge
            change = kpi.get("change")
            if change:
                p_chg = tf.add_paragraph()
                p_chg.text = f"Trend: {change}"
                p_chg.font.size = Pt(12)
                p_chg.font.bold = True
                if status == "positive":
                    p_chg.font.color.rgb = PALETTE["accent_emerald"]
                elif status == "negative":
                    p_chg.font.color.rgb = PALETTE["accent_rose"]
                else:
                    p_chg.font.color.rgb = PALETTE["primary"]

        return slide

    def add_chart_analysis_slide(self, title: str, chart_image_path: str, insights: List[str], key_takeaway: Optional[str] = None):
        """Side-by-side Slide: Left side embedded Chart, Right side analytical breakdown."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._set_slide_bg(slide, PALETTE["bg_light"])
        self._add_header(slide, title, "Visual Data Analysis & Insights")

        # Left Card (Chart Container)
        chart_card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.8), Inches(6.4), Inches(4.9)
        )
        chart_card.fill.solid()
        chart_card.fill.fore_color.rgb = PALETTE["card_bg"]
        chart_card.line.color.rgb = PALETTE["card_border"]
        chart_card.line.width = Pt(1)

        # Embed Image if it exists
        if chart_image_path and os.path.exists(chart_image_path):
            slide.shapes.add_picture(
                chart_image_path, Inches(1.0), Inches(2.0), width=Inches(6.0)
            )
        else:
            # Fallback placeholder
            tb_ph = slide.shapes.add_textbox(Inches(1.5), Inches(3.5), Inches(5.0), Inches(1.0))
            tf_ph = tb_ph.text_frame
            p = tf_ph.paragraphs[0]
            p.text = f"[Chart unavailable: {chart_image_path}]"
            p.font.size = Pt(13)
            p.font.color.rgb = PALETTE["text_muted"]

        # Right Card (Analysis Bullets)
        right_card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.5), Inches(1.8), Inches(5.0), Inches(4.9)
        )
        right_card.fill.solid()
        right_card.fill.fore_color.rgb = PALETTE["card_bg"]
        right_card.line.color.rgb = PALETTE["card_border"]
        right_card.line.width = Pt(1)

        tb_right = slide.shapes.add_textbox(Inches(7.8), Inches(2.1), Inches(4.4), Inches(4.2))
        tf_right = tb_right.text_frame
        tf_right.word_wrap = True

        p_h = tf_right.paragraphs[0]
        p_h.text = "Key Observations"
        p_h.font.size = Pt(14)
        p_h.font.bold = True
        p_h.font.color.rgb = PALETTE["primary"]
        p_h.space_after = Pt(10)

        for ins in insights:
            p = tf_right.add_paragraph()
            p.text = f"•  {ins}"
            p.font.size = Pt(12)
            p.font.color.rgb = PALETTE["text_dark"]
            p.space_after = Pt(8)

        if key_takeaway:
            p_tk = tf_right.add_paragraph()
            p_tk.text = f"💡 Impact: {key_takeaway}"
            p_tk.font.size = Pt(11)
            p_tk.font.bold = True
            p_tk.font.color.rgb = PALETTE["primary_dark"]
            p_tk.space_before = Pt(10)

        return slide

    def add_table_slide(self, title: str, subtitle: str, headers: List[str], rows: List[List[str]]):
        """Structured presentation table slide."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._set_slide_bg(slide, PALETTE["bg_light"])
        self._add_header(slide, title, subtitle)

        # Card container for table
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.8), Inches(11.7), Inches(4.9)
        )
        card.fill.solid()
        card.fill.fore_color.rgb = PALETTE["card_bg"]
        card.line.color.rgb = PALETTE["card_border"]
        card.line.width = Pt(1)

        num_rows = min(len(rows) + 1, 9)
        num_cols = len(headers)

        table_shape = slide.shapes.add_table(
            num_rows, num_cols, Inches(1.1), Inches(2.1), Inches(11.1), Inches(4.2)
        )
        table = table_shape.table

        # Format Headers
        for c, h in enumerate(headers):
            cell = table.cell(0, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = PALETTE["bg_dark"]
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]
            p.text = str(h).upper()
            p.font.size = Pt(11)
            p.font.bold = True
            p.font.color.rgb = PALETTE["text_light"]
            p.alignment = PP_ALIGN.CENTER

        # Format Data Rows
        for r, row in enumerate(rows[:num_rows - 1]):
            for c, val in enumerate(row[:num_cols]):
                cell = table.cell(r + 1, c)
                cell.fill.solid()
                if r % 2 == 1:
                    cell.fill.fore_color.rgb = RGBColor(248, 250, 252)
                else:
                    cell.fill.fore_color.rgb = RGBColor(255, 255, 255)
                cell.text_frame.word_wrap = True
                p = cell.text_frame.paragraphs[0]
                p.text = str(val)
                p.font.size = Pt(11)
                p.font.color.rgb = PALETTE["text_dark"]
                p.alignment = PP_ALIGN.CENTER

        return slide

    def add_recommendations_slide(self, title: str, recommendations: List[Dict[str, str]]):
        """
        Actionable Recommendations slide with prioritized cards.
        Each item: {"title": "...", "desc": "...", "impact": "High"/"Medium"}
        """
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._set_slide_bg(slide, PALETTE["bg_light"])
        self._add_header(slide, title, "Strategic Recommendations & Next Actions")

        n = len(recommendations)
        if n == 0:
            return slide

        card_h = (4.7 - (0.2 * (n - 1))) / n
        start_y = 1.9

        for i, rec in enumerate(recommendations):
            y = start_y + i * (card_h + 0.2)
            card = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(y), Inches(11.7), Inches(card_h)
            )
            card.fill.solid()
            card.fill.fore_color.rgb = PALETTE["card_bg"]
            card.line.color.rgb = PALETTE["card_border"]
            card.line.width = Pt(1)

            # Left accent badge
            badge = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.1), Inches(y + 0.15), Inches(1.5), Inches(card_h - 0.3)
            )
            badge.fill.solid()
            badge.fill.fore_color.rgb = RGBColor(239, 246, 255)
            badge.line.color.rgb = PALETTE["primary"]
            badge.line.width = Pt(1)

            btf = badge.text_frame
            bp = btf.paragraphs[0]
            bp.text = f"Action #{i+1}\nImpact: {rec.get('impact', 'High')}"
            bp.font.size = Pt(10)
            bp.font.bold = True
            bp.font.color.rgb = PALETTE["primary"]
            bp.alignment = PP_ALIGN.CENTER

            # Text details
            tb = slide.shapes.add_textbox(Inches(2.8), Inches(y + 0.1), Inches(9.4), Inches(card_h - 0.2))
            tf = tb.text_frame
            tf.word_wrap = True

            p1 = tf.paragraphs[0]
            p1.text = rec.get("title", "")
            p1.font.size = Pt(13)
            p1.font.bold = True
            p1.font.color.rgb = PALETTE["text_dark"]

            p2 = tf.add_paragraph()
            p2.text = rec.get("desc", "")
            p2.font.size = Pt(11)
            p2.font.color.rgb = PALETTE["text_muted"]
            p2.space_before = Pt(4)

        return slide

    def save(self, filepath: str):
        """Saves the presentation deck to destination file."""
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        self.prs.save(filepath)
        return filepath
