# 自我检测记录

检测时间：2026-06-14

## 任务要求对照

- 选择题目三：已完成。
- 学院范围：选择西南财经大学计算机与人工智能学院。
- 数据预处理：已下载西财官方 ZIP/PDF，解析 `20252025计算机类(2025计算机类).pdf`；上财公开 PDF 已下载，因文本层乱码，跨校样例采用人工校验 CSV 入库。
- 数据库设计：已实现 `schools`、`colleges`、`majors`、`courses`、`curriculum_modules`、`major_courses` 六张核心表，含主键、外键、唯一约束和索引。
- 至少 4 类典型查询：已实现 6 类典型查询。
- 用户界面：已实现 CLI。
- 跨校对比：已实现同名专业总学分对比和课程设置异同对比。
- 自然语言查询接口：已实现规则型中文查询路由。
- PPT：已生成 7 页瑞士风 PPT，包含 3 张配图。
- Word：已生成到桌面 `C:\Users\Lenovo\Desktop\培养方案数据库系统报告.docx`。

## 自动化检测

执行命令：

```powershell
uv run plan-db build
uv run pytest
uv run plan-db self-check
```

结果：

- `pytest`：4 passed。
- `plan-db self-check`：所有检查项 OK。
- 数据库规模：2 所学校、2 个学院、6 个专业、122 门课程、360 条专业课程关联。
- PPT 校验：7 页，3 张图片。
- Word 校验：桌面文件存在，约 199KB。

## 已知限制

- 上海财经大学 PDF 文本层为特殊字体编码，普通 PDF 文本抽取结果为乱码；本项目保留原 PDF，并使用人工校验样例 CSV 完成跨校对比演示。
- 当前系统为 CLI，未实现 Web UI；题目允许 CLI 或简单 Web 界面。
- Word 封面姓名、学号仍为“待填写”，需要收到用户姓名和学号后可重新生成。
