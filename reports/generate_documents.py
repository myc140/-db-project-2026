from __future__ import annotations

import os
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches as PptInches
from pptx.util import Pt as PptPt

from curriculum_db.paths import GENERATED_REPORT_DIR, PROJECT_ROOT, REPORT_DIR

TITLE = "培养方案数据库系统"
SUBTITLE = "西南财经大学计算机与人工智能学院 | 题目三"
AUTHOR = os.environ.get("PROJECT_AUTHOR", "莫宇晨")
STUDENT_ID = os.environ.get("PROJECT_STUDENT_ID", "42411072")

BLACK = RGBColor(17, 17, 17)
RED = RGBColor(227, 59, 47)
PAPER = RGBColor(247, 247, 242)
GRAY = RGBColor(96, 96, 96)


def _ppt_text(slide, text: str, left: float, top: float, width: float, height: float, size: int, bold: bool = False, color=BLACK):
    box = slide.shapes.add_textbox(PptInches(left), PptInches(top), PptInches(width), PptInches(height))
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = text
    p.font.name = "Microsoft YaHei"
    p.font.size = PptPt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    return box


def _add_band(slide, label: str) -> None:
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = PAPER
    slide.shapes.add_shape(1, PptInches(0.42), PptInches(0.5), PptInches(0.08), PptInches(1.35)).fill.solid()
    slide.shapes[-1].fill.fore_color.rgb = RED
    slide.shapes[-1].line.fill.background()
    _ppt_text(slide, label, 0.62, 0.44, 2.0, 0.3, 12, True, RED)


def build_pptx() -> Path:
    prs = Presentation()
    prs.slide_width = PptInches(13.333)
    prs.slide_height = PptInches(7.5)
    blank = prs.slide_layouts[6]

    slides = [
        ("01", "培养方案\n数据库系统", ["题目三 | 计算机与人工智能学院", f"{AUTHOR}  {STUDENT_ID}"]),
        ("02", "任务范围", ["西财：2025级计算机类，覆盖4个专业", "上财：公开培养方案样例，进入同一Schema", "目标：结构化入库、典型查询、跨校对比、自然语言接口"]),
        ("03", "数据预处理", ["下载官方ZIP/PDF", "PDF表格抽取：课程代码、名称、学分、学时、性质", "模块识别：通识、学科基础、大类平台、专业核心、实践", "上财PDF文本层乱码，保留原PDF并录入人工校验样例CSV"]),
        ("04", "关系模型", ["学校、学院、专业、课程、课程模块、专业课程关联", "主键、外键、唯一约束和索引保证可复现导入"]),
        ("05", "查询系统", ["必修课列表、课程学分学时、总学分要求", "开课专业反查、学院概览、关键词模糊搜索", "CLI命令和规则型中文自然语言查询"]),
        ("06", "跨校对比", ["相同专业总学分对比", "课程设置异同对比", "同义课程归一化：数据库、数据结构、机器学习等"]),
        ("07", "自检结果", ["2所学校 / 2个学院 / 6个专业", "122门课程 / 360条专业课程关联", "pytest与plan-db self-check全部通过"]),
    ]

    for idx, (num, title, bullets) in enumerate(slides):
        slide = prs.slides.add_slide(blank)
        _add_band(slide, num)
        _ppt_text(slide, title, 0.85, 0.9, 5.4, 1.4, 40 if idx else 48, True)
        y = 2.35 if idx else 3.05
        for bullet in bullets:
            slide.shapes.add_shape(1, PptInches(0.9), PptInches(y + 0.12), PptInches(0.11), PptInches(0.11)).fill.solid()
            slide.shapes[-1].fill.fore_color.rgb = RED
            slide.shapes[-1].line.fill.background()
            _ppt_text(slide, bullet, 1.18, y, 5.4, 0.45, 20, False, BLACK)
            y += 0.62
        if idx == 3:
            slide.shapes.add_picture(str(GENERATED_REPORT_DIR / "er_schema.png"), PptInches(6.15), PptInches(0.72), width=PptInches(6.75))
        elif idx == 5:
            slide.shapes.add_picture(str(GENERATED_REPORT_DIR / "credit_compare.png"), PptInches(6.45), PptInches(0.9), width=PptInches(6.2))
        elif idx == 6:
            slide.shapes.add_picture(str(GENERATED_REPORT_DIR / "module_stats.png"), PptInches(6.2), PptInches(0.86), width=PptInches(6.45))
        else:
            _ppt_text(slide, "DB\n2026", 9.0, 4.7, 3.0, 1.0, 54, True, RED)
            _ppt_text(slide, "Curriculum Query System", 8.95, 5.65, 3.0, 0.35, 16, False, GRAY)
    out = GENERATED_REPORT_DIR / "培养方案数据库系统_瑞士风汇报.pptx"
    prs.save(out)
    return out


def build_docx() -> Path:
    source = REPORT_DIR / "report_text.md"
    desktop = Path.home() / "Desktop"
    desktop.mkdir(parents=True, exist_ok=True)
    out = desktop / "培养方案数据库系统报告.docx"
    doc = Document()
    styles = doc.styles
    styles["Normal"].font.name = "Microsoft YaHei"
    styles["Normal"].font.size = Pt(10.5)
    title = doc.add_heading(TITLE, 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"姓名：{AUTHOR}    学号：{STUDENT_ID}    题目名称：{TITLE}").bold = True
    doc.add_paragraph("")
    for line in source.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=1)
        elif line.startswith("- "):
            doc.add_paragraph(line[2:].strip(), style="List Bullet")
        elif line.startswith("```"):
            continue
        else:
            doc.add_paragraph(line)
    for image in ["er_schema.png", "module_stats.png", "credit_compare.png"]:
        doc.add_paragraph("")
        doc.add_picture(str(GENERATED_REPORT_DIR / image), width=Inches(5.8))
    doc.save(out)
    return out


def main() -> None:
    GENERATED_REPORT_DIR.mkdir(parents=True, exist_ok=True)
    pptx = build_pptx()
    docx = build_docx()
    print(pptx)
    print(docx)


if __name__ == "__main__":
    main()
