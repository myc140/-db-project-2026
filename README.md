# 培养方案数据库系统

本项目完成数据库课程项目 2026 的题目三：培养方案数据库系统。范围选择为西南财经大学计算机与人工智能学院 2025 级计算机类培养方案，并整合上海财经大学公开培养方案样例数据用于跨校对比。

## 数据来源

- 西南财经大学教务处：`https://jwc.swufe.edu.cn/info/1005/37211.htm`
- 上海财经大学信息公开网：`https://gongkai.sufe.edu.cn/27/a5/c12262a206757/page.htm`

西财侧从官方 ZIP 中的 `11计算机与人工智能学院/20252025计算机类(2025计算机类).pdf` 抽取课程表。上财公开 PDF 使用了特殊字体编码，普通 PDF 文本抽取结果为乱码；项目将公开 PDF 保存到 `data/raw/sufe/`，并把可用于演示的跨校对比课程样例以人工校验 CSV 形式纳入同一数据库，清洗口径在报告中说明。

## 运行

```powershell
uv sync
uv run python -m curriculum_db.download_data
uv run plan-db build
uv run plan-db overview --college 计算机与人工智能学院
uv run plan-db required --major 人工智能
uv run plan-db course --name 数据库原理与应用
uv run plan-db majors-by-course --course 自然语言处理
uv run plan-db search --keyword 数据
uv run plan-db compare-credits --major 计算机科学与技术
uv run plan-db ask "对比两校计算机科学与技术专业的总学分要求"
```

数据库默认生成到 `data/processed/curriculum.sqlite`。

> `plan-db build` 会在缺少西财原始 PDF 时自动调用下载逻辑；单独执行 `uv run python -m curriculum_db.download_data` 可以提前下载并解压官方附件。仓库不提交大体积原始 PDF/ZIP 和解压目录，但保留下载脚本、解析代码与跨校样例 CSV。

## 已实现查询

- 查询某专业的必修课列表
- 查询某门课程的学分、学时信息
- 查询某专业的总学分要求
- 查询开设某门课程的所有专业
- 查询某学院下所有专业的培养方案概览
- 支持关键词模糊搜索课程名称
- 跨校对比相同专业总学分要求
- 跨校对比相同专业课程设置异同
- 规则型中文自然语言查询接口

## 测试

```powershell
uv run pytest
uv run plan-db self-check
```

## 目录

- `src/curriculum_db/`：数据库构建、查询、CLI、自然语言路由
- `data/raw/`：下载的原始网页/PDF/ZIP
- `data/seeds/`：跨校样例与手工校验补充数据
- `data/processed/`：生成的 SQLite 数据库
- `reports/`：报告、PPT 和 Word 生成脚本
- `tests/`：自动化测试
