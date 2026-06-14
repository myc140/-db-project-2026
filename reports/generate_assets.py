from __future__ import annotations

import sqlite3
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from curriculum_db.paths import DEFAULT_DB_PATH, GENERATED_REPORT_DIR

FONT = "C:/Windows/Fonts/msyh.ttc"
BOLD = "C:/Windows/Fonts/simhei.ttf"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(BOLD if bold else FONT, size)


def ensure_dir() -> Path:
    GENERATED_REPORT_DIR.mkdir(parents=True, exist_ok=True)
    return GENERATED_REPORT_DIR


def draw_er(path: Path) -> None:
    img = Image.new("RGB", (1600, 900), "#f7f7f2")
    d = ImageDraw.Draw(img)
    red = "#e33b2f"
    black = "#111111"
    gray = "#888888"
    boxes = {
        "schools": (80, 100, 390, 260, "学校\nschool_id PK\nname\nshort_name"),
        "colleges": (520, 100, 830, 260, "学院\ncollege_id PK\nschool_id FK\nname"),
        "majors": (960, 100, 1270, 290, "专业\nmajor_id PK\ncollege_id FK\nname\nmin_credits"),
        "courses": (80, 520, 390, 740, "课程\ncourse_id PK\ncode\nname_cn\ncredits\nhours"),
        "modules": (520, 560, 830, 720, "课程模块\nmodule_id PK\nname"),
        "major_courses": (960, 470, 1320, 760, "专业课程关联\nmajor_course_id PK\nmajor_id FK\ncourse_id FK\nmodule_id FK\nrequirement_type"),
    }
    d.text((80, 35), "ER Schema", fill=black, font=font(48, True))
    d.rectangle((58, 42, 70, 180), fill=red)
    for _, (x1, y1, x2, y2, text) in boxes.items():
        d.rounded_rectangle((x1, y1, x2, y2), radius=4, fill="white", outline=black, width=3)
        lines = text.split("\n")
        d.text((x1 + 24, y1 + 20), lines[0], fill=black, font=font(30, True))
        d.line((x1 + 24, y1 + 62, x2 - 24, y1 + 62), fill=red, width=4)
        d.multiline_text((x1 + 24, y1 + 82), "\n".join(lines[1:]), fill=black, font=font(22), spacing=8)
    arrows = [
        ((390, 180), (520, 180), "1:N"),
        ((830, 180), (960, 180), "1:N"),
        ((1110, 290), (1110, 470), "1:N"),
        ((390, 630), (960, 610), "N:1"),
        ((830, 640), (960, 640), "N:1"),
    ]
    for (x1, y1), (x2, y2), label in arrows:
        d.line((x1, y1, x2, y2), fill=gray, width=4)
        d.text(((x1 + x2) // 2 - 20, (y1 + y2) // 2 - 28), label, fill=red, font=font(22, True))
    img.save(path)


def draw_module_stats(conn: sqlite3.Connection, path: Path) -> None:
    rows = conn.execute(
        """
        SELECT cm.name, COUNT(DISTINCT c.course_id) AS n
        FROM curriculum_modules cm
        JOIN major_courses mc ON mc.module_id = cm.module_id
        JOIN courses c ON c.course_id = mc.course_id
        JOIN schools s ON s.short_name = c.source_school
        WHERE s.short_name = 'SWUFE'
        GROUP BY cm.name
        ORDER BY n DESC
        """
    ).fetchall()
    img = Image.new("RGB", (1600, 900), "#f7f7f2")
    d = ImageDraw.Draw(img)
    d.text((80, 45), "SWUFE Course Modules", fill="#111111", font=font(46, True))
    d.rectangle((60, 52, 72, 190), fill="#e33b2f")
    max_n = max(row["n"] for row in rows)
    y = 150
    for row in rows:
        name, n = row["name"], row["n"]
        width = int(1050 * n / max_n)
        d.text((100, y + 8), name, fill="#111111", font=font(28, True))
        d.rectangle((420, y, 420 + width, y + 44), fill="#111111")
        d.rectangle((420, y, 420 + width, y + 44), outline="#111111")
        d.text((440 + width, y + 4), str(n), fill="#e33b2f", font=font(30, True))
        y += 78
    d.text((100, 815), "统计口径：西财计算机类 PDF 入库课程，按课程模块去重计数", fill="#555555", font=font(24))
    img.save(path)


def draw_credit_compare(conn: sqlite3.Connection, path: Path) -> None:
    rows = conn.execute(
        """
        SELECT s.short_name, m.name, m.min_credits
        FROM majors m
        JOIN colleges co ON co.college_id = m.college_id
        JOIN schools s ON s.school_id = co.school_id
        WHERE m.name IN ('计算机科学与技术', '数据科学与大数据技术')
        ORDER BY m.name, s.short_name
        """
    ).fetchall()
    img = Image.new("RGB", (1600, 900), "#f7f7f2")
    d = ImageDraw.Draw(img)
    d.text((80, 45), "Credit Requirement", fill="#111111", font=font(46, True))
    d.rectangle((60, 52, 72, 190), fill="#e33b2f")
    groups: dict[str, list[sqlite3.Row]] = {}
    for row in rows:
        groups.setdefault(row["name"], []).append(row)
    x0 = 210
    colors = {"SWUFE": "#111111", "SUFE": "#e33b2f"}
    for i, (major, items) in enumerate(groups.items()):
        base_x = x0 + i * 620
        d.text((base_x, 150), major, fill="#111111", font=font(30, True))
        for j, row in enumerate(items):
            h = int(row["min_credits"] * 3.2)
            x = base_x + 80 + j * 190
            y = 720 - h
            d.rectangle((x, y, x + 120, 720), fill=colors[row["short_name"]])
            d.text((x + 10, y - 45), str(int(row["min_credits"])), fill=colors[row["short_name"]], font=font(32, True))
            d.text((x + 8, 735), row["short_name"], fill="#111111", font=font(26, True))
    d.line((120, 720, 1480, 720), fill="#111111", width=3)
    d.text((120, 805), "单位：毕业最低学分；上财为公开 PDF 人工校验样例数据", fill="#555555", font=font(24))
    img.save(path)


def main() -> None:
    out = ensure_dir()
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    conn.row_factory = sqlite3.Row
    draw_er(out / "er_schema.png")
    draw_module_stats(conn, out / "module_stats.png")
    draw_credit_compare(conn, out / "credit_compare.png")
    print(out)


if __name__ == "__main__":
    main()
