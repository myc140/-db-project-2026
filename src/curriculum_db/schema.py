from __future__ import annotations

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schools (
    school_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    short_name TEXT NOT NULL UNIQUE,
    source_url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS colleges (
    college_id INTEGER PRIMARY KEY,
    school_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    FOREIGN KEY (school_id) REFERENCES schools(school_id) ON DELETE CASCADE,
    UNIQUE (school_id, name)
);

CREATE TABLE IF NOT EXISTS majors (
    major_id INTEGER PRIMARY KEY,
    college_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    code TEXT,
    degree TEXT,
    standard_years INTEGER,
    min_credits REAL NOT NULL CHECK (min_credits > 0),
    source_file TEXT NOT NULL,
    notes TEXT DEFAULT '',
    FOREIGN KEY (college_id) REFERENCES colleges(college_id) ON DELETE CASCADE,
    UNIQUE (college_id, name)
);

CREATE TABLE IF NOT EXISTS curriculum_modules (
    module_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS courses (
    course_id INTEGER PRIMARY KEY,
    code TEXT NOT NULL,
    name_cn TEXT NOT NULL,
    name_en TEXT DEFAULT '',
    credits REAL NOT NULL CHECK (credits >= 0),
    weekly_hours REAL DEFAULT 0 CHECK (weekly_hours >= 0),
    total_hours INTEGER DEFAULT 0 CHECK (total_hours >= 0),
    lecture_hours INTEGER DEFAULT 0 CHECK (lecture_hours >= 0),
    practice_hours INTEGER DEFAULT 0 CHECK (practice_hours >= 0),
    course_nature TEXT NOT NULL,
    department TEXT DEFAULT '',
    source_school TEXT NOT NULL,
    source_file TEXT NOT NULL,
    UNIQUE (source_school, code, name_cn, credits, total_hours, course_nature)
);

CREATE TABLE IF NOT EXISTS major_courses (
    major_course_id INTEGER PRIMARY KEY,
    major_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    module_id INTEGER NOT NULL,
    requirement_type TEXT NOT NULL CHECK (requirement_type IN ('必修', '限选', '选修')),
    grade TEXT DEFAULT '',
    term TEXT DEFAULT '',
    is_common INTEGER NOT NULL DEFAULT 0 CHECK (is_common IN (0, 1)),
    remark TEXT DEFAULT '',
    FOREIGN KEY (major_id) REFERENCES majors(major_id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE,
    FOREIGN KEY (module_id) REFERENCES curriculum_modules(module_id) ON DELETE CASCADE,
    UNIQUE (major_id, course_id, module_id, requirement_type)
);

CREATE INDEX IF NOT EXISTS idx_courses_name_cn ON courses(name_cn);
CREATE INDEX IF NOT EXISTS idx_courses_code ON courses(code);
CREATE INDEX IF NOT EXISTS idx_major_courses_major ON major_courses(major_id);
CREATE INDEX IF NOT EXISTS idx_major_courses_course ON major_courses(course_id);
CREATE INDEX IF NOT EXISTS idx_majors_name ON majors(name);
"""

