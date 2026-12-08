# Learning Agent · 确认门控的个性化学习 Agent

> 简历项目（Python）· 作者：唐正雪 · 状态：MVP 已跑通，扩展开发中（Codex + Antigravity 并行，Muse 监督验收）

一个解决「AI 推送了 ≠ 我学会了」的学习 Agent。它管理八股主题、手撕题和错题，
核心是一套**确认门控状态机**：内容推送后只进入待确认状态，只有学习者答对自测题
或明确确认，才标记为已学完；队首未确认时，系统拒绝推送新主题。

## 简历写法（定稿口径，只写已实现）

- 用 Python 设计并实现确认门控学习 Agent：主题状态机（未推送→待确认→需重答→已确认）、
  SQLite 持久化（主题/错题本/手撕台账三表）、关键词判题与错题自动入本、
  连续答对 2 次才销账的回炉机制、手撕题已学避重、基于待确认队列的每日计划生成。
- 单元测试覆盖 4 条核心规则：推送不等于完成、答错入错题本、答对才确认、已学题不重布。
- 扩展中：FastAPI 接口层 + LLM 判题（关键词判题为无密钥降级路径）+ 简单 Web 看板。

面试深挖准备：为什么用状态机不用一个布尔字段（需重答态丢了就没法回炉）、
为什么错题要连续对 2 次才销账（防背答案）、SQLite 选型与后续换 PostgreSQL 的条件。

## 架构

```
seed.json（真实学习数据）
   ↓
Store（SQLite 三表） ← Engine（状态机/判题/排题/计划） → CLI（seed / plan / queue）
                            ↑
              [扩展] FastAPI API 层 + Web 看板（Antigravity 负责）
              [扩展] LLM 判题器 + 每日推送调度（Codex 负责）
```

## 快速运行

```bash
PYTHONPATH=src python3 -m learning_agent.cli seed
PYTHONPATH=src python3 -m learning_agent.cli plan
# 输出示例：follow_up=[Spring Transaction, JVM GC], new_topic=null（被未确认队首挡住，符合设计）, coding=[LC3, LC1]
```

## 分工

| 角色 | 负责 | 交付物 |
|---|---|---|
| Muse（监督） | 定接口契约、拆任务、验收、跑测试、记台账 | CONTRACT.md、SUPERVISOR.md |
| Codex | 后端扩展：LLM 判题器、推送调度、测试补全 | 见 prompts/CODEX.md |
| Antigravity | 全栈扩展：FastAPI 接口、Web 看板、Docker | 见 prompts/ANTIGRAVITY.md |
| 陛下 | 把两份任务单分别粘贴到两个工具里启动；验收演示 | 约 1 分钟 |

## API 演示

启动本地服务（首次启动若数据库为空会自动从 `data/seed.json` 初始化，看板地址 `http://127.0.0.1:8000/`）：

```bash
PYTHONPATH=src uvicorn learning_agent.api:app --host 127.0.0.1 --port 8000
```

或使用 Docker 启动：

```bash
docker build -t learning-agent .
docker run -p 8000:8000 learning-agent
```

四个核心端点的 `curl` 示例与预期返回（基于 `data/seed.json`）：

1. 获取每日学习计划 `GET /api/plan`：

```bash
curl -s http://127.0.0.1:8000/api/plan
```

预期返回：

```json
{"follow_up":["Spring Transaction","JVM GC"],"new_topic":null,"error_reviews":[],"coding":["Longest Substring Without Repeating Characters","Two Sum"]}
```

2. 获取待确认队列 `GET /api/queue`：

```bash
curl -s http://127.0.0.1:8000/api/queue
```

预期返回：

```json
[{"name":"Spring Transaction","status":"needs_retry"},{"name":"JVM GC","status":"pushed_pending"}]
```

3. 提交自测判题 `POST /api/quiz`：

```bash
curl -s -X POST http://127.0.0.1:8000/api/quiz \
  -H "Content-Type: application/json" \
  -d '{"topic_name":"Spring Transaction","answer":"不会回滚，因为同类调用没有走代理"}'
```

预期返回：

```json
{"passed":true,"message":"confirmed"}
```

4. 显式确认主题 `POST /api/confirm`：

```bash
curl -s -X POST http://127.0.0.1:8000/api/confirm \
  -H "Content-Type: application/json" \
  -d '{"topic_name":"JVM GC"}'
```

预期返回：

```json
{"topic_name":"JVM GC","status":"confirmed"}
```
