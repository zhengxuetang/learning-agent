# 给 Codex 的任务单（整段复制粘贴给 Codex 即可启动）

你在为唐正雪开发简历项目 learning-agent（Python）。先读仓库根目录的
README.md、CONTRACT.md、SUPERVISOR.md 和 src/learning_agent/ 全部代码，
严格遵守 CONTRACT.md 的冻结接口和红线，然后按顺序完成：

新建 src/learning_agent/llm_grader.py：类 LLMGrader，方法
grade(question, reference_points, answer) -> (bool, str)。
有环境变量 LLM_API_KEY 时调用大模型判题；没有时降级为关键词判题
（answer 必须包含全部 reference_points 才算过），不许抛异常。
再给 LearningEngine 增加可选参数 grader=None：注入时 grade_quiz 优先用
LLMGrader，未注入时保持现有逻辑一字不改。

新建 src/learning_agent/push.py：函数 render_daily_push(engine) -> str，
按 engine.daily_plan() 生成推送文案：待确认队列非空时只写跟进项和自测题，
绝不出现新主题；队列为空时才写新主题。配单元测试验证这两种情况。

在 Engine 补 review_error(source, passed) 方法：错题回炉答对 streak+1，
连续对 2 次 archived=True；答错 streak 清零。补对应测试。

完成标准：原有 4 个测试 + 你新增的测试全部通过。
交付时输出三样：改动文件清单、新增测试清单、测试运行结果原文。
不要改 CONTRACT.md 冻结的签名，不要新增 TopicStatus 状态值。
