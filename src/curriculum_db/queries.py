from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class QueryResult:
    title: str
    sql: str
    params: tuple[object, ...]
    rows: list[sqlite3.Row]


def _rows(conn: sqlite3.Connection, sql: str, params: Iterable[object] = ()) -> list[sqlite3.Row]:
    return list(conn.execute(sql, tuple(params)).fetchall())


def required_courses(conn: sqlite3.Connection, major_name: str, school_short_name: str | None = None) -> QueryResult:
    school_filter = "AND s.short_name = ?" if school_short_name else ""
    params: list[object] = [major_name]
    if school_short_name:
        params.append(school_short_name)
    sql = f"""
        SELECT s.short_name AS 学校, m.name AS 专业, cm.name AS 模块, c.code AS 课程代码,
               c.name_cn AS 课程名称, c.credits AS 学分, c.total_hours AS 总学时,
               c.lecture_hours AS 课堂学时, c.practice_hours AS 实践学时,
               mc.grade AS 年级, mc.term AS 学期
        FROM major_courses mc
        JOIN majors m ON m.major_id = mc.major_id
        JOIN colleges co ON co.college_id = m.college_id
        JOIN schools s ON s.school_id = co.school_id
        JOIN courses c ON c.course_id = mc.course_id
        JOIN curriculum_modules cm ON cm.module_id = mc.module_id
        WHERE m.name = ? AND mc.requirement_type = '必修' {school_filter}
        ORDER BY s.short_name, cm.module_id, c.code
    """
    return QueryResult(f"{major_name} 必修课列表", sql, tuple(params), _rows(conn, sql, params))


def course_info(conn: sqlite3.Connection, course_name: str) -> QueryResult:
    sql = """
        SELECT s.short_name AS 学校, c.code AS 课程代码, c.name_cn AS 课程名称,
               c.name_en AS 英文名, c.credits AS 学分, c.weekly_hours AS 周学时,
               c.total_hours AS 总学时, c.lecture_hours AS 课堂学时,
               c.practice_hours AS 实践学时, c.course_nature AS 课程性质,
               c.department AS 开课学院
        FROM courses c
        JOIN schools s ON s.short_name = c.source_school
        WHERE c.name_cn LIKE ?
        ORDER BY s.short_name, c.code
    """
    params = (f"%{course_name}%",)
    return QueryResult(f"{course_name} 学分学时信息", sql, params, _rows(conn, sql, params))


def major_credits(conn: sqlite3.Connection, major_name: str) -> QueryResult:
    sql = """
        SELECT s.name AS 学校, s.short_name AS 学校简称, co.name AS 学院,
               m.name AS 专业, m.code AS 专业代码, m.degree AS 授予学位,
               m.standard_years AS 标准学制, m.min_credits AS 毕业最低学分
        FROM majors m
        JOIN colleges co ON co.college_id = m.college_id
        JOIN schools s ON s.school_id = co.school_id
        WHERE m.name LIKE ?
        ORDER BY s.short_name, m.name
    """
    params = (f"%{major_name}%",)
    return QueryResult(f"{major_name} 总学分要求", sql, params, _rows(conn, sql, params))


def majors_by_course(conn: sqlite3.Connection, course_name: str) -> QueryResult:
    sql = """
        SELECT DISTINCT s.short_name AS 学校, co.name AS 学院, m.name AS 专业,
               c.name_cn AS 课程名称, c.credits AS 学分, cm.name AS 模块,
               mc.requirement_type AS 修读性质
        FROM major_courses mc
        JOIN majors m ON m.major_id = mc.major_id
        JOIN colleges co ON co.college_id = m.college_id
        JOIN schools s ON s.school_id = co.school_id
        JOIN courses c ON c.course_id = mc.course_id
        JOIN curriculum_modules cm ON cm.module_id = mc.module_id
        WHERE c.name_cn LIKE ?
        ORDER BY s.short_name, co.name, m.name, c.name_cn
    """
    params = (f"%{course_name}%",)
    return QueryResult(f"开设 {course_name} 的专业", sql, params, _rows(conn, sql, params))


def college_overview(conn: sqlite3.Connection, college_name: str) -> QueryResult:
    sql = """
        SELECT s.name AS 学校, co.name AS 学院, m.name AS 专业, m.code AS 专业代码,
               m.min_credits AS 毕业最低学分,
               COUNT(DISTINCT mc.course_id) AS 入库课程数,
               ROUND(SUM(CASE WHEN mc.requirement_type = '必修' THEN c.credits ELSE 0 END), 1) AS 已入库必修学分,
               ROUND(SUM(CASE WHEN mc.requirement_type != '必修' THEN c.credits ELSE 0 END), 1) AS 已入库选修学分
        FROM majors m
        JOIN colleges co ON co.college_id = m.college_id
        JOIN schools s ON s.school_id = co.school_id
        LEFT JOIN major_courses mc ON mc.major_id = m.major_id
        LEFT JOIN courses c ON c.course_id = mc.course_id
        WHERE co.name LIKE ?
        GROUP BY s.name, co.name, m.name, m.code, m.min_credits
        ORDER BY s.short_name, m.name
    """
    params = (f"%{college_name}%",)
    return QueryResult(f"{college_name} 培养方案概览", sql, params, _rows(conn, sql, params))


def search_courses(conn: sqlite3.Connection, keyword: str) -> QueryResult:
    sql = """
        SELECT DISTINCT s.short_name AS 学校, c.code AS 课程代码, c.name_cn AS 课程名称,
               c.credits AS 学分, c.total_hours AS 总学时, c.course_nature AS 课程性质,
               c.department AS 开课学院
        FROM courses c
        JOIN schools s ON s.short_name = c.source_school
        WHERE c.name_cn LIKE ? OR c.name_en LIKE ? OR c.code LIKE ?
        ORDER BY s.short_name, c.name_cn
    """
    params = (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%")
    return QueryResult(f"课程关键词搜索：{keyword}", sql, params, _rows(conn, sql, params))


def compare_credits(conn: sqlite3.Connection, major_name: str) -> QueryResult:
    sql = """
        SELECT s.name AS 学校, s.short_name AS 学校简称, co.name AS 学院,
               m.name AS 专业, m.min_credits AS 毕业最低学分
        FROM majors m
        JOIN colleges co ON co.college_id = m.college_id
        JOIN schools s ON s.school_id = co.school_id
        WHERE m.name = ?
        ORDER BY s.short_name
    """
    params = (major_name,)
    return QueryResult(f"跨校总学分对比：{major_name}", sql, params, _rows(conn, sql, params))


def compare_courses(conn: sqlite3.Connection, major_name: str) -> QueryResult:
    sql = """
        WITH major_course_names AS (
            SELECT s.short_name AS school, m.name AS major, c.name_cn AS course_name,
                   CASE
                       WHEN c.name_cn LIKE '数据结构%' THEN '数据结构'
                       WHEN c.name_cn LIKE '数据库%' THEN '数据库'
                       WHEN c.name_cn LIKE '机器学习%' THEN '机器学习'
                       WHEN c.name_cn LIKE '程序设计%' THEN '程序设计'
                       WHEN c.name_cn LIKE '面向对象程序设计%' THEN '面向对象程序设计'
                       ELSE c.name_cn
                   END AS normalized_name,
                   c.credits AS credits, mc.requirement_type AS requirement_type
            FROM major_courses mc
            JOIN majors m ON m.major_id = mc.major_id
            JOIN colleges co ON co.college_id = m.college_id
            JOIN schools s ON s.school_id = co.school_id
            JOIN courses c ON c.course_id = mc.course_id
            WHERE m.name = ?
        )
        SELECT normalized_name AS 对比课程,
               GROUP_CONCAT(DISTINCT CASE WHEN school = 'SWUFE' THEN course_name END) AS 西财原课程名,
               MAX(CASE WHEN school = 'SWUFE' THEN requirement_type END) AS 西财性质,
               MAX(CASE WHEN school = 'SWUFE' THEN credits END) AS 西财学分,
               GROUP_CONCAT(DISTINCT CASE WHEN school = 'SUFE' THEN course_name END) AS 上财原课程名,
               MAX(CASE WHEN school = 'SUFE' THEN requirement_type END) AS 上财性质,
               MAX(CASE WHEN school = 'SUFE' THEN credits END) AS 上财学分,
               CASE
                   WHEN SUM(CASE WHEN school = 'SWUFE' THEN 1 ELSE 0 END) > 0
                    AND SUM(CASE WHEN school = 'SUFE' THEN 1 ELSE 0 END) > 0 THEN '共同课程'
                   WHEN SUM(CASE WHEN school = 'SWUFE' THEN 1 ELSE 0 END) > 0 THEN '仅西财'
                   ELSE '仅上财'
               END AS 对比结论
        FROM major_course_names
        GROUP BY normalized_name
        ORDER BY 对比结论, normalized_name
    """
    params = (major_name,)
    return QueryResult(f"跨校课程设置对比：{major_name}", sql, params, _rows(conn, sql, params))
