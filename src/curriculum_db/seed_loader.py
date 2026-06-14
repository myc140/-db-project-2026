from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from .db import init_db
from .models import CourseRecord, MajorSeed
from .paths import SEED_DIR
from .swufe_parser import (
    SWUFE_COLLEGE,
    SWUFE_MAJORS,
    SWUFE_SCHOOL,
    SWUFE_SHORT,
    SWUFE_SOURCE_URL,
    parse_swufe_courses,
)

SCHOOLS = {
    "SWUFE": ("西南财经大学", "https://jwc.swufe.edu.cn/info/1005/37211.htm"),
    "SUFE": ("上海财经大学", "https://gongkai.sufe.edu.cn/27/a5/c12262a206757/page.htm"),
}


def _scalar(conn: sqlite3.Connection, sql: str, params: tuple[object, ...]) -> int:
    row = conn.execute(sql, params).fetchone()
    if row is None:
        raise RuntimeError(f"missing row for {sql}")
    return int(row[0])


def _insert_school(conn: sqlite3.Connection, short_name: str) -> int:
    name, url = SCHOOLS[short_name]
    conn.execute(
        """
        INSERT INTO schools(name, short_name, source_url)
        VALUES (?, ?, ?)
        ON CONFLICT(short_name) DO UPDATE SET name=excluded.name, source_url=excluded.source_url
        """,
        (name, short_name, url),
    )
    return _scalar(conn, "SELECT school_id FROM schools WHERE short_name = ?", (short_name,))


def _insert_college(conn: sqlite3.Connection, school_id: int, name: str) -> int:
    conn.execute(
        """
        INSERT INTO colleges(school_id, name)
        VALUES (?, ?)
        ON CONFLICT(school_id, name) DO NOTHING
        """,
        (school_id, name),
    )
    return _scalar(
        conn,
        "SELECT college_id FROM colleges WHERE school_id = ? AND name = ?",
        (school_id, name),
    )


def _insert_major(conn: sqlite3.Connection, seed: MajorSeed) -> int:
    school_id = _insert_school(conn, seed.school_short_name)
    college_id = _insert_college(conn, school_id, seed.college_name)
    conn.execute(
        """
        INSERT INTO majors(college_id, name, code, degree, standard_years, min_credits, source_file, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(college_id, name) DO UPDATE SET
            code=excluded.code,
            degree=excluded.degree,
            standard_years=excluded.standard_years,
            min_credits=excluded.min_credits,
            source_file=excluded.source_file,
            notes=excluded.notes
        """,
        (
            college_id,
            seed.name,
            seed.code,
            seed.degree,
            seed.standard_years,
            seed.min_credits,
            seed.source_file,
            seed.notes,
        ),
    )
    return _scalar(
        conn,
        "SELECT major_id FROM majors WHERE college_id = ? AND name = ?",
        (college_id, seed.name),
    )


def _insert_module(conn: sqlite3.Connection, name: str) -> int:
    conn.execute(
        "INSERT INTO curriculum_modules(name) VALUES (?) ON CONFLICT(name) DO NOTHING",
        (name,),
    )
    return _scalar(conn, "SELECT module_id FROM curriculum_modules WHERE name = ?", (name,))


def _insert_course(conn: sqlite3.Connection, course: CourseRecord) -> int:
    conn.execute(
        """
        INSERT INTO courses(
            code, name_cn, name_en, credits, weekly_hours, total_hours,
            lecture_hours, practice_hours, course_nature, department,
            source_school, source_file
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(source_school, code, name_cn, credits, total_hours, course_nature) DO UPDATE SET
            name_en=excluded.name_en,
            weekly_hours=excluded.weekly_hours,
            lecture_hours=excluded.lecture_hours,
            practice_hours=excluded.practice_hours,
            department=excluded.department,
            source_file=excluded.source_file
        """,
        (
            course.code,
            course.name_cn,
            course.name_en,
            course.credits,
            course.weekly_hours,
            course.total_hours,
            course.lecture_hours,
            course.practice_hours,
            course.course_nature,
            course.department,
            course.source_school,
            course.source_file,
        ),
    )
    return _scalar(
        conn,
        """
        SELECT course_id
        FROM courses
        WHERE source_school = ? AND code = ? AND name_cn = ? AND credits = ? AND total_hours = ? AND course_nature = ?
        """,
        (
            course.source_school,
            course.code,
            course.name_cn,
            course.credits,
            course.total_hours,
            course.course_nature,
        ),
    )


def _link_course_to_majors(
    conn: sqlite3.Connection,
    course: CourseRecord,
    course_id: int,
    major_ids: dict[tuple[str, str], int],
) -> None:
    module_id = _insert_module(conn, course.module)
    requirement_type = course.course_nature
    if requirement_type not in {"必修", "限选", "选修"}:
        requirement_type = "必修" if "实践" in course.module or "核心" in course.module else "选修"
    for major_name in course.major_names:
        major_id = major_ids[(course.source_school, major_name)]
        conn.execute(
            """
            INSERT INTO major_courses(
                major_id, course_id, module_id, requirement_type,
                grade, term, is_common, remark
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(major_id, course_id, module_id, requirement_type) DO UPDATE SET
                grade=excluded.grade,
                term=excluded.term,
                is_common=excluded.is_common,
                remark=excluded.remark
            """,
            (
                major_id,
                course_id,
                module_id,
                requirement_type,
                course.grade,
                course.term,
                1 if course.common_for_all_majors else 0,
                course.remark,
            ),
        )


def _load_sufe_seed(path: Path = SEED_DIR / "sufe_courses.csv") -> tuple[list[MajorSeed], list[CourseRecord]]:
    majors: dict[tuple[str, str, str], MajorSeed] = {}
    courses: list[CourseRecord] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp)
        for row in reader:
            major_key = (row["school_short_name"], row["college_name"], row["major_name"])
            majors.setdefault(
                major_key,
                MajorSeed(
                    school_short_name=row["school_short_name"],
                    college_name=row["college_name"],
                    name=row["major_name"],
                    code=row["major_code"],
                    degree=row["degree"],
                    standard_years=int(row["standard_years"]),
                    min_credits=float(row["min_credits"]),
                    source_file="sufe_undergraduate_plans.pdf / sufe_courses.csv",
                    notes="上财公开PDF文本层乱码，课程样例由人工校验后录入。",
                ),
            )
            courses.append(
                CourseRecord(
                    code=row["course_code"],
                    name_cn=row["course_name_cn"],
                    name_en=row["course_name_en"],
                    credits=float(row["credits"]),
                    weekly_hours=float(row["weekly_hours"]),
                    total_hours=int(float(row["total_hours"])),
                    lecture_hours=int(float(row["lecture_hours"])),
                    practice_hours=int(float(row["practice_hours"])),
                    course_nature=row["course_nature"],
                    department=row["department"],
                    module=row["module"],
                    grade=row["grade"],
                    term=row["term"],
                    source_school=row["school_short_name"],
                    source_file="sufe_courses.csv",
                    major_names=(row["major_name"],),
                    remark=row["remark"],
                )
            )
    return list(majors.values()), courses


def build_database(conn: sqlite3.Connection) -> dict[str, int]:
    init_db(conn)
    conn.execute("DELETE FROM major_courses")
    conn.execute("DELETE FROM courses")
    conn.execute("DELETE FROM curriculum_modules")
    conn.execute("DELETE FROM majors")
    conn.execute("DELETE FROM colleges")
    conn.execute("DELETE FROM schools")

    major_seeds = list(SWUFE_MAJORS)
    swufe_courses = parse_swufe_courses()
    sufe_majors, sufe_courses = _load_sufe_seed()
    major_seeds.extend(sufe_majors)

    major_ids: dict[tuple[str, str], int] = {}
    for seed in major_seeds:
        major_ids[(seed.school_short_name, seed.name)] = _insert_major(conn, seed)

    for course in [*swufe_courses, *sufe_courses]:
        course_id = _insert_course(conn, course)
        _link_course_to_majors(conn, course, course_id, major_ids)

    conn.commit()
    return {
        "schools": conn.execute("SELECT COUNT(*) FROM schools").fetchone()[0],
        "colleges": conn.execute("SELECT COUNT(*) FROM colleges").fetchone()[0],
        "majors": conn.execute("SELECT COUNT(*) FROM majors").fetchone()[0],
        "courses": conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
        "major_courses": conn.execute("SELECT COUNT(*) FROM major_courses").fetchone()[0],
    }
