from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from .db import connect
from .nlq import answer_question
from .paths import DEFAULT_DB_PATH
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
from .seed_loader import build_database


def _print_table(result: QueryResult, show_sql: bool = False) -> None:
    print(f"\n{result.title}")
    if show_sql:
        print("\nSQL:")
        print(" ".join(result.sql.split()))
        print("Params:", result.params)
    if not result.rows:
        print("无结果")
        return
    headers = list(result.rows[0].keys())
    rows = [[str(row[h]) if row[h] is not None else "" for h in headers] for row in result.rows]
    widths = [len(h) for h in headers]
    for row in rows:
        widths = [max(width, len(cell)) for width, cell in zip(widths, row)]
    header_line = " | ".join(h.ljust(width) for h, width in zip(headers, widths))
    sep_line = "-+-".join("-" * width for width in widths)
    print(header_line)
    print(sep_line)
    for row in rows:
        print(" | ".join(cell.ljust(width) for cell, width in zip(row, widths)))


def _db_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite 数据库路径")
    parser.add_argument("--show-sql", action="store_true", help="输出实际执行的 SQL")


def _open(args: argparse.Namespace) -> sqlite3.Connection:
    return connect(Path(args.db))


def cmd_build(args: argparse.Namespace) -> int:
    conn = _open(args)
    stats = build_database(conn)
    print("数据库已生成：", Path(args.db).resolve())
    for key, value in stats.items():
        print(f"{key}: {value}")
    return 0


def cmd_required(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(required_courses(conn, args.major, args.school), args.show_sql)
    return 0


def cmd_course(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(course_info(conn, args.name), args.show_sql)
    return 0


def cmd_credits(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(major_credits(conn, args.major), args.show_sql)
    return 0


def cmd_majors_by_course(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(majors_by_course(conn, args.course), args.show_sql)
    return 0


def cmd_overview(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(college_overview(conn, args.college), args.show_sql)
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(search_courses(conn, args.keyword), args.show_sql)
    return 0


def cmd_compare_credits(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(compare_credits(conn, args.major), args.show_sql)
    return 0


def cmd_compare_courses(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(compare_courses(conn, args.major), args.show_sql)
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        _print_table(answer_question(conn, args.question), args.show_sql)
    return 0


def cmd_self_check(args: argparse.Namespace) -> int:
    with _open(args) as conn:
        checks: list[tuple[str, bool, str]] = []
        counts = {
            name: conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            for name in ["schools", "colleges", "majors", "courses", "major_courses"]
        }
        checks.append(("学校数量 >= 2", counts["schools"] >= 2, str(counts["schools"])))
        checks.append(("专业数量 >= 6", counts["majors"] >= 6, str(counts["majors"])))
        checks.append(("课程数量 >= 50", counts["courses"] >= 50, str(counts["courses"])))
        checks.append(("专业课程关联 >= 150", counts["major_courses"] >= 150, str(counts["major_courses"])))

        query_checks = [
            ("人工智能必修课", required_courses(conn, "人工智能")),
            ("数据库原理与应用课程信息", course_info(conn, "数据库原理与应用")),
            ("人工智能总学分", major_credits(conn, "人工智能")),
            ("自然语言处理开设专业", majors_by_course(conn, "自然语言处理")),
            ("学院概览", college_overview(conn, "计算机与人工智能学院")),
            ("关键词搜索", search_courses(conn, "数据")),
            ("跨校学分对比", compare_credits(conn, "计算机科学与技术")),
            ("跨校课程对比", compare_courses(conn, "计算机科学与技术")),
            ("自然语言查询", answer_question(conn, "对比两校计算机科学与技术专业的课程设置")),
        ]
        for name, result in query_checks:
            checks.append((name, len(result.rows) > 0, f"{len(result.rows)} rows"))

        failed = [item for item in checks if not item[1]]
        for name, ok, detail in checks:
            print(f"[{'OK' if ok else 'FAIL'}] {name}: {detail}")
        return 1 if failed else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="培养方案数据库系统 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("build", help="构建 SQLite 数据库")
    _db_arg(p)
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("required", help="查询某专业必修课列表")
    _db_arg(p)
    p.add_argument("--major", required=True)
    p.add_argument("--school", choices=["SWUFE", "SUFE"])
    p.set_defaults(func=cmd_required)

    p = sub.add_parser("course", help="查询课程学分学时信息")
    _db_arg(p)
    p.add_argument("--name", required=True)
    p.set_defaults(func=cmd_course)

    p = sub.add_parser("credits", help="查询专业总学分要求")
    _db_arg(p)
    p.add_argument("--major", required=True)
    p.set_defaults(func=cmd_credits)

    p = sub.add_parser("majors-by-course", help="查询开设某门课程的所有专业")
    _db_arg(p)
    p.add_argument("--course", required=True)
    p.set_defaults(func=cmd_majors_by_course)

    p = sub.add_parser("overview", help="查询学院下所有专业概览")
    _db_arg(p)
    p.add_argument("--college", required=True)
    p.set_defaults(func=cmd_overview)

    p = sub.add_parser("search", help="课程名称关键词模糊搜索")
    _db_arg(p)
    p.add_argument("--keyword", required=True)
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("compare-credits", help="跨校对比专业总学分")
    _db_arg(p)
    p.add_argument("--major", required=True)
    p.set_defaults(func=cmd_compare_credits)

    p = sub.add_parser("compare-courses", help="跨校对比课程设置异同")
    _db_arg(p)
    p.add_argument("--major", required=True)
    p.set_defaults(func=cmd_compare_courses)

    p = sub.add_parser("ask", help="规则型中文自然语言查询")
    _db_arg(p)
    p.add_argument("question")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("self-check", help="运行项目自检")
    _db_arg(p)
    p.set_defaults(func=cmd_self_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

