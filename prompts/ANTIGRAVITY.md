# 给 Antigravity（反重力）的任务单（整段复制粘贴给它即可启动）

你在为唐正雪开发简历项目 learning-agent（Python）。先读仓库根目录的
README.md、CONTRACT.md、SUPERVISOR.md 和 src/learning_agent/ 全部代码，
严格遵守 CONTRACT.md 的端点契约和红线，然后按顺序完成：

新建 src/learning_agent/api.py：用 FastAPI 实现四个端点
GET /api/plan、GET /api/queue、POST /api/quiz、POST /api/confirm，
全部转调 LearningEngine 的现有方法，不许自己另写判题/状态逻辑。
数据从 data/seed.json 初始化到 SQLite。用 uvicorn 能本地跑起来。

做一个单页 Web 看板（ FastAPI 静态页或模板均可）：一页展示
待确认队列、错题本、手撕台账三块，状态用中文标签：
needs_retry 显示「需重答」、pushed_pending 显示「待确认」。
用 seed 数据时必须能看到 Spring=需重答、JVM=待确认。

写 Dockerfile（python:3.11-slim，装 fastapi/uvicorn，启动 api），
并在 README 末尾补一段「API 演示」：四个端点的 curl 示例和预期返回。

完成标准：本地启动后四个端点 curl 全部返回正确 JSON；原有 4 个单元测试仍全过。
交付时输出三样：改动文件清单、curl 演示结果原文、测试运行结果原文。
不要改 core 引擎的接口签名，不要把待确认状态显示成已完成。

【提交要求】三项全部完成后，不要停下来等人工操作：自己执行 git add / commit / push，
提交到分支 `antigravity/a-group`（没有就新建），commit message 写明 A1-A3 完成情况。
监督方（Muse）会从 GitHub 拉取这个分支验收；验收若打回，会在同分支留 REWORK.md，
届时只需按 REWORK.md 再跑一轮并再次 push，不需要重新交代背景。
