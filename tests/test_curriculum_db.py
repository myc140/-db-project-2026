from __future__ import annotations

import sqlite3

from curriculum_db.db import init_db
from curriculum_db.nlq import answer_question
from curriculum_db.queries import (
    college_overview,
    compare_courses,
    compare_credits,
    course_info,
    major_credits,
    majors_by_course,
    required_courses,
    search_courses,
)
from curriculum_db.seed_loader import build_database


def make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    init_db(conn)
    build_database(conn)
    return conn


def test_build_database_counts() -> None:
    with make_db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM schools").fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM majors").fetchone()[0] >= 6
        assert conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0] >= 50
        assert conn.execute("SELECT COUNT(*) FROM major_courses").fetchone()[0] >= 150


def test_required_courses_and_course_info() -> None:
    with make_db() as conn:
        required = required_courses(conn, "人工智能")
        assert any(row["课程名称"] == "自然语言处理" for row in required.rows)
        info = course_info(conn, "数据库原理与应用")
        assert info.rows[0]["学分"] == 3.0
        assert info.rows[0]["总学时"] == 51


def test_major_credit_and_course_searches() -> None:
    with make_db() as conn:
        credits = major_credits(conn, "数据科学与大数据技术")
        assert {row["毕业最低学分"] for row in credits.rows} >= {150.0, 160.0}
        offered = majors_by_course(conn, "自然语言处理")
        assert len(offered.rows) >= 3
        search = search_courses(conn, "数据")
        assert len(search.rows) >= 10
        overview = college_overview(conn, "计算机与人工智能学院")
        assert len(overview.rows) == 4


def test_cross_school_and_nlq() -> None:
    with make_db() as conn:
        credit_cmp = compare_credits(conn, "计算机科学与技术")
        assert len(credit_cmp.rows) == 2
        course_cmp = compare_courses(conn, "计算机科学与技术")
        assert any(row["对比结论"] == "共同课程" for row in course_cmp.rows)
        nl_result = answer_question(conn, "对比两校计算机科学与技术专业的总学分要求")
        assert len(nl_result.rows) == 2

