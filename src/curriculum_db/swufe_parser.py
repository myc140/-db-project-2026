from __future__ import annotations

import re
from pathlib import Path

import pdfplumber

from .models import CourseRecord, MajorSeed
from .paths import RAW_DIR

SWUFE_SOURCE_URL = "https://jwc.swufe.edu.cn/info/1005/37211.htm"
SWUFE_SCHOOL = "西南财经大学"
SWUFE_SHORT = "SWUFE"
SWUFE_COLLEGE = "计算机与人工智能学院"
SWUFE_SOURCE_FILE = "20252025计算机类(2025计算机类).pdf"

SWUFE_MAJORS = (
    MajorSeed(
        school_short_name=SWUFE_SHORT,
        college_name=SWUFE_COLLEGE,
        name="计算机科学与技术",
        code="080901",
        degree="工学学士",
        standard_years=4,
        min_credits=151,
        source_file=SWUFE_SOURCE_FILE,
    ),
    MajorSeed(
        school_short_name=SWUFE_SHORT,
        college_name=SWUFE_COLLEGE,
        name="人工智能",
        code="080717T",
        degree="工学学士",
        standard_years=4,
        min_credits=150,
        source_file=SWUFE_SOURCE_FILE,
    ),
    MajorSeed(
        school_short_name=SWUFE_SHORT,
        college_name=SWUFE_COLLEGE,
        name="网络空间安全",
        code="080911TK",
        degree="工学学士",
        standard_years=4,
        min_credits=150,
        source_file=SWUFE_SOURCE_FILE,
    ),
    MajorSeed(
        school_short_name=SWUFE_SHORT,
        college_name=SWUFE_COLLEGE,
        name="数据科学与大数据技术",
        code="080910T",
        degree="工学学士",
        standard_years=4,
        min_credits=150,
        source_file=SWUFE_SOURCE_FILE,
    ),
)

MODULE_ALIASES = {
    "思想政治课程板块": "思想政治课程",
    "综合素质类课程": "通识基础课",
    "外语类课程": "通识基础课",
    "人工智能通识课程": "通识基础课",
    "数学类课程": "通识基础课",
    "体育课程": "通识基础课",
    "哲学智慧与思维表达": "通识核心课",
    "文史经典与文化传承": "通识核心课",
    "艺术创作与审美体验": "通识核心课",
    "世界文明与全球视野": "通识核心课",
    "科技探索与技术创新": "通识核心课",
    "学科基础课模块": "学科基础课",
    "大类平台课模块": "大类平台课",
    "计算机科学与技术专业核心课": "专业核心课",
    "人工智能专业核心课": "专业核心课",
    "网络空间安全专业核心课": "专业核心课",
    "数据科学与大数据技术专业核心课": "专业核心课",
    "专业选修课模块": "专业选修课",
    "其他实验与实践课": "实验与实践课",
    "毕业实习": "实验与实践课",
    "毕业论文": "实验与实践课",
}

MAJOR_CORE_MODULE_TO_MAJOR = {
    "计算机科学与技术专业核心课": ("计算机科学与技术",),
    "人工智能专业核心课": ("人工智能",),
    "网络空间安全专业核心课": ("网络空间安全",),
    "数据科学与大数据技术专业核心课": ("数据科学与大数据技术",),
}

MAJOR_SPECIFIC_COURSE_HINTS = {
    "计算机科学与技术毕业实习": ("计算机科学与技术",),
    "人工智能毕业实习": ("人工智能",),
    "网络空间安全毕业实习": ("网络空间安全",),
    "数据科学与大数据技术毕业实习": ("数据科学与大数据技术",),
    "计算机科学与技术毕业论文": ("计算机科学与技术",),
    "人工智能毕业论文": ("人工智能",),
    "网络空间安全毕业论文": ("网络空间安全",),
    "数据科学与大数据技术毕业论文": ("数据科学与大数据技术",),
}

ALL_SWUFE_MAJOR_NAMES = tuple(seed.name for seed in SWUFE_MAJORS)
COURSE_CODE_RE = re.compile(r"^[A-Z]{2,5}\s*\d{2,5}[A-Z]?$")


def find_swufe_pdf() -> Path:
    candidates = [
        p
        for p in (RAW_DIR / "swufe" / "unzipped").rglob("*.pdf")
        if p.parent.name.startswith("11") and "计算机" in p.name
    ]
    if not candidates:
        from .download_data import ensure_raw_data

        ensure_raw_data()
        candidates = [
            p
            for p in (RAW_DIR / "swufe" / "unzipped").rglob("*.pdf")
            if p.parent.name.startswith("11") and "计算机" in p.name
        ]
    if not candidates:
        raise FileNotFoundError("未找到西财计算机与人工智能学院培养方案 PDF")
    return candidates[0]


def _clean_cell(value: str | None) -> str:
    if not value:
        return ""
    value = value.replace("\u3000", " ")
    return re.sub(r"\s+", " ", value).strip()


def _compact_code(value: str) -> str:
    return re.sub(r"\s+", "", value)


def _name_parts(raw_name: str) -> tuple[str, str]:
    parts = [line.strip() for line in (raw_name or "").splitlines() if line.strip()]
    if not parts:
        return "", ""
    cn_parts: list[str] = []
    en_parts: list[str] = []
    for part in parts:
        if re.search(r"[\u4e00-\u9fff]", part):
            cn_parts.append(part.replace(" ", ""))
        else:
            en_parts.append(part)
    name_cn = "".join(cn_parts) if cn_parts else parts[0]
    name_en = " ".join(en_parts)
    return name_cn, name_en


def _to_float(value: str) -> float:
    value = _clean_cell(value)
    if not value:
        return 0.0
    return float(value)


def _to_int(value: str) -> int:
    value = _clean_cell(value)
    if not value:
        return 0
    return int(float(value))


def _nature(value: str) -> str:
    text = _clean_cell(value)
    if "必修" in text:
        return "必修"
    if "限选" in text:
        return "限选"
    if "选修" in text:
        return "选修"
    return text or "必修"


def _department(value: str) -> str:
    text = _clean_cell(value)
    if "计算机" in text and "人工智能" in text:
        return SWUFE_COLLEGE
    if "马克思主义" in text:
        return "马克思主义学院"
    if "外国语" in text:
        return "外国语学院"
    if "人文与艺术" in text:
        return "人文与艺术学院"
    if "公共管理" in text:
        return "公共管理学院"
    if "经济学院" in text:
        return "经济学院"
    if "体育" in text:
        return "体育学院"
    if "统计" in text and "数据科学" in text:
        return "统计与数据科学学院"
    if "武装部" in text:
        return "武装部"
    return text


def _detect_module(row: list[str | None], current: str) -> str:
    text = " ".join(_clean_cell(cell) for cell in row if cell)
    text = text.replace(" ", "")
    for marker, module in MODULE_ALIASES.items():
        if marker in text:
            return marker
    return current


def _target_majors(module_marker: str, course_name: str, module: str) -> tuple[str, ...]:
    if module_marker in MAJOR_CORE_MODULE_TO_MAJOR:
        return MAJOR_CORE_MODULE_TO_MAJOR[module_marker]
    for hint, names in MAJOR_SPECIFIC_COURSE_HINTS.items():
        if hint in course_name:
            return names
    return ALL_SWUFE_MAJOR_NAMES


def parse_swufe_courses(pdf_path: Path | None = None) -> list[CourseRecord]:
    pdf_path = pdf_path or find_swufe_pdf()
    records: list[CourseRecord] = []
    module_marker = ""
    seen: set[tuple[str, str, str, tuple[str, ...]]] = set()

    with pdfplumber.open(pdf_path) as pdf:
        for page_index, page in enumerate(pdf.pages, start=1):
            if page_index < 9:
                continue
            for table in page.extract_tables() or []:
                for row in table:
                    if not row:
                        continue
                    module_marker = _detect_module(row, module_marker)
                    code = _compact_code(_clean_cell(row[0] if len(row) > 0 else ""))
                    if not COURSE_CODE_RE.match(code):
                        continue
                    raw_name = row[1] if len(row) > 1 else ""
                    name_cn, name_en = _name_parts(raw_name or "")
                    if not name_cn or "合计" in name_cn or "CourseName" in name_cn:
                        continue
                    try:
                        credits = _to_float(row[2])
                        weekly = _to_float(row[3])
                        total = _to_int(row[4])
                        lecture = _to_int(row[5])
                        practice = _to_int(row[6])
                    except (ValueError, IndexError):
                        continue
                    if credits <= 0 and total <= 0:
                        continue
                    module = MODULE_ALIASES.get(module_marker, module_marker or "未分类")
                    nature = _nature(row[7] if len(row) > 7 else "")
                    department = _department(row[8] if len(row) > 8 else "")
                    grade = _clean_cell(row[9] if len(row) > 9 else "")
                    term = _clean_cell(row[10] if len(row) > 10 else "")
                    majors = _target_majors(module_marker, name_cn, module)
                    key = (code, name_cn, module, majors)
                    if key in seen:
                        continue
                    seen.add(key)
                    records.append(
                        CourseRecord(
                            code=code,
                            name_cn=name_cn,
                            name_en=name_en,
                            credits=credits,
                            weekly_hours=weekly,
                            total_hours=total,
                            lecture_hours=lecture,
                            practice_hours=practice,
                            course_nature=nature,
                            department=department,
                            module=module,
                            grade=grade,
                            term=term,
                            source_school=SWUFE_SHORT,
                            source_file=SWUFE_SOURCE_FILE,
                            common_for_all_majors=len(majors) == len(ALL_SWUFE_MAJOR_NAMES),
                            major_names=majors,
                        )
                    )
    return records
