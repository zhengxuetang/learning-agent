# 接口契约（Codex 与 Antigravity 都必须遵守，改契约先经监督批准）

## 已冻结的核心接口（不许改签名）
- `Store(db_path)`：`upsert_topic / topics / add_error / errors / upsert_problem / problems`
- `LearningEngine(store)`：`pending_queue() / next_to_push(curriculum) / push(topic) / grade_quiz(topic, answer, correct_note="") -> (bool, str) / confirm_explicitly(topic) / assign_problem(candidates) / daily_plan()`
- 数据模型：`Topic / ErrorItem / CodingProblem`，状态枚举 `TopicStatus` 四值不变。

## Antigravity 的 API 层必须对接的端点（按此实现，不要自创路径）
- `GET /api/plan` → `LearningEngine.daily_plan()` 的 JSON
- `GET /api/queue` → 待确认队列 `[{name, status}]`
- `POST /api/quiz` body `{topic_name, answer}` → `{passed: bool, message: str}`，内部调用 `grade_quiz`
- `POST /api/confirm` body `{topic_name}` → 调用 `confirm_explicitly`

## Codex 的 LLM 判题器契约
- 新文件 `src/learning_agent/llm_grader.py`，类 `LLMGrader`，方法 `grade(question, reference_points: list[str], answer: str) -> tuple[bool, str]`
- 无 API 密钥时必须降级为关键词判题（与 Engine 现有逻辑一致），不许抛异常中断主流程。
- 不许修改 `engine.py` 的现有判题路径；LLM 判题作为可选注入：`LearningEngine(store, grader=None)`。

## 通用红线
- 不改已通过的 4 个测试；新增功能必须新增测试。
- 不引入契约外的新状态值；不把 pushed 写成 confirmed。
- 每个任务完成时输出：改了哪些文件、新增哪些测试、测试运行结果原文。
