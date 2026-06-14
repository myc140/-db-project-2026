from __future__ import annotations

import re
import sqlite3

from .queries import (
    QueryResult,
    college_overview,
    compare_courses,
    compare_credits,
    course_info,
    major_credits,
    majors_by_course,
    required_courses,
    search_courses,
)

KNOWN_MAJORS = (
    "计算机科学与技术",
    "人工智能",
    "网络空间安全",
    "数据科学与大数据技术",
)


def _major_from_text(text: str) -> str:
    for major in KNOWN_MAJORS:
        if major in text:
            return major
    return "计算机科学与技术"


def _quoted_or_after_keyword(text: str, keyword: str) -> str:
    quoted = re.findall(r"[《\"]([^》\"]+)[》\"]", text)
    if quoted:
        return quoted[0]
    if keyword in text:
        tail = text.split(keyword, 1)[1]
        tail = re.sub(r"(的|有哪些|信息|学分|学时|所有专业|课程|列表|？|\\?)", " ", tail)
        tail = tail.strip()
        if tail:
            return tail
    return _major_from_text(text)


def answer_question(conn: sqlite3.Connection, question: str) -> QueryResult:
    text = question.strip()
    major = _major_from_text(text)

    if "跨校" in text or "两校" in text or "对比" in text:
        if "学分" in text:
            return compare_credits(conn, major)
        return compare_courses(conn, major)
    if "必修" in text:
        return required_courses(conn, major)
    if "总学分" in text or "毕业最低学分" in text or ("学分要求" in text and "课程" not in text):
        return major_credits(conn, major)
    if "开设" in text and "专业" in text:
        course = _quoted_or_after_keyword(text, "开设")
        return majors_by_course(conn, course)
    if "学院" in text and ("概览" in text or "所有专业" in text):
        if "计算机与人工智能学院" in text:
            return college_overview(conn, "计算机与人工智能学院")
        if "信息管理与工程学院" in text:
            return college_overview(conn, "信息管理与工程学院")
        return college_overview(conn, "学院")
    if "搜索" in text or "模糊" in text or "关键词" in text:
        keyword = _quoted_or_after_keyword(text, "搜索")
        return search_courses(conn, keyword)
    if "课程" in text and ("学分" in text or "学时" in text or "信息" in text):
        course = _quoted_or_after_keyword(text, "课程")
        return course_info(conn, course)
    return search_courses(conn, text)

