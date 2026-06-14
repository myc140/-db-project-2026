from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MajorSeed:
    school_short_name: str
    college_name: str
    name: str
    code: str
    degree: str
    standard_years: int
    min_credits: float
    source_file: str
    notes: str = ""


@dataclass(frozen=True)
class CourseRecord:
    code: str
    name_cn: str
    name_en: str
    credits: float
    weekly_hours: float
    total_hours: int
    lecture_hours: int
    practice_hours: int
    course_nature: str
    department: str
    module: str
    grade: str
    term: str
    source_school: str
    source_file: str
    common_for_all_majors: bool = False
    major_names: tuple[str, ...] = ()
    remark: str = ""

