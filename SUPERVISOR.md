# 监督台账（Muse 维护）

监督职责（2026-12-07 22:03 陛下修正）：Muse 只做监督——选模型、派任务、定验收标准、跑测试验收、打回重做、记台账；**不出方案、不写代码**，方案和代码由被挑选的模型产出。M0 基线代码为角色修正前已建，保留作脚手架，后续 C/A 任务一律由模型产出、Muse 验收。
原「陛下粘贴任务单」为手动方案，已被自动对接方案取代（见下）。

## 自动对接状态（2026-12-07 22:03 核查）
- Codex：本机已装 Codex CLI 0.164.0（/opt/hatch-image/bin/codex），支持 `codex exec` 非交互派活、`codex review` 审查、可用 `-m` 选模型。**2026-12-07 22:15 已用 ChatGPT 账号设备授权登录成功**（`codex login status` = Logged in using ChatGPT），自动对接已打通。
- 派活记录：2026-12-07 22:16 第 1 单已派出——规划模型通读仓库后产出 PLAN_BY_MODEL.md（只出方案不写代码，覆盖 C1-C3 与 A1-A3 的依赖顺序/文件清单/测试/验收点）。方案回来后由 Muse 审，通过再派编程模型按方案写 C1。
- 2026-12-07 23:38 恢复记录：第 1 单运行被运行时重启打断，日志 0 字节、PLAN_BY_MODEL.md 未生成、仓库无改动，确认无任何产出后已于 23:39 重新派发（输出改存 ~/workspace/learning-agent-runs/plan1.log）。
- 2026-12-08 00:57 巡检发现：第 1 单重派进程卡住 1 小时 19 分，CPU 为 0，日志只有 “Reading additional input from stdin...”。已 kill 该进程。
- **根因（2026-12-08 01:0X 核查）**：本机自带 Codex CLI 0.164.0（/opt/hatch-image/bin/codex）缺 `codex-code-mode-host` 可执行文件，工具执行层无法启动——禁用 code_mode_host 同样 fail closed；0.164.0 在本机**无法读文件、无法写文件**，不是额度问题、不是模型问题。
- **修复（同夜）**：从 npm 装 @openai/codex 0.174.0 到 ~/.local（自带 code-mode-host），探针验证通过——能读 README 前 5 行并正确输出。**今后所有派活一律用 `~/.local/node_modules/.bin/codex`，禁止用 /opt/hatch-image/bin/codex。** 巡检 cron 的派活命令已同步改成该路径。
- 2026-12-08 01:0X 第 1 单第 3 次派发（修复后新二进制，stdin 已关闭 < /dev/null，日志 plan3.log），等待方案产出。
- 2026-12-08 01:04 方案验收通过：PLAN_BY_MODEL.md 已产出（150 行，18,648 字节），审查结论——顺序 C1→C2→C3→A1→A2→A3 正确，冻结接口/四状态值/四条基线测试均保留，C1 降级语义与契约一致，A1-A3 明确由 Antigravity 分支做；无须打回。已按方案派发 C1（LLM 判题器）给编程模型，日志 c1.log。
- 2026-12-08 01:06 C1 验收通过：llm_grader.py（LLM_API_KEY 缺省走关键词判题、异常降级）+ engine 仅改构造器与判题分发，冻结签名未动；我方实测全套测试 18 passed（含 4 条基线）。注：本机 pytest 需用 `PYTHONPATH=src:/home/hatch/.local/lib/python3.12/site-packages python3 -m pytest -q`（pip 装到用户目录后默认路径不含它）。已派发 C2（每日推送渲染器），日志 c2.log。
- 2026-12-08 01:08 C2 验收通过：push.py 仅读 daily_plan()/pending_queue() 生成 07:00 文摘，无持久化写操作；待确认队列非空时不推新主题，空队列才推新主题，空计划给明确空态；我方实测全套测试 23 passed（4 基线 + 14 C1 + 5 新）。已派发 C3（错题回炉销账），日志 c3.log。
- 2026-12-08 01:09 C3 验收通过：Store.review_error 为单条参数化 UPDATE（事务内，streak 由库内值递增，连续 2 次归档，答错清零，未知/已归档源为 no-op）；engine 仅新增 review_error 委托方法；我方实测全套测试 27 passed。**Codex 后端组 C1-C3 全部完成并验收通过。**
- 2026-12-08 01:10 GitHub 推送待办：方案 + C1-C3 已在本地提交（67f8e5e），但两次 snapshot push 均被服务重启打断，经 list_commits 核查 GitHub main 仍在 f8122aa、未落地；下轮巡检重试推送，勿重复本地提交。Antigravity 克隆前须确认 main 已含 C1-C3。
- 2026-12-08 03:46 推送仍阻塞：第 3 次 push-files 尝试同样被服务重启打断，核查 main 仍为 f8122aa；另有 01:55 的一路 push 进程已消失且未落地。本地提交 67f8e5e 安全。后续每轮巡检重试一次；若到白天仍失败，改走浏览器经 GitHub 网页上传文件。Antigravity 暂勿启动 A 组。
- 2026-12-08 05:40 推送阻塞根因查明：不是服务故障，是 **push-files 每次都需要陛下在审批卡上点批准**。01:55 那张卡（connector-attempt-8c4b…）因陛下睡着无人批准，已于 03:45 超时作废；后续几次尝试同样无人批准。本地提交 67f8e5e 安全，远程仍为 f8122aa。解决办法：下次巡检重试时会重新弹出审批卡，陛下点批准即落地；或陛下醒后说一声，我当场触发一次推送、卡片出现时立即批准。
- 2026-12-08 10:11 陛下在本旁聊明确授权：以后 GitHub 上 learning-agent 相关操作不需要审核、可直接执行。该授权已记入台账与 MEMORY；但系统的正式「免审许可」只能在主聊登记（旁聊登记被系统拒绝），已请陛下在主聊再说一句以便永久生效。当前 09:44 巡检发起的推送进程（PID 1748）仍在等审批卡 67e77ac9…，该卡为系统级审批、Muse 无法代点，需陛下点最后一次；点后推送即落地。
- 2026-12-08 10:13 **推送成功落地**：陛下已在主聊正式确认免审并登记为长期许可；09:44 那次推送随即完成（EXIT:0），远程 main 更新为 bc82f34「Codex backend C1-C3…」，已读回验证 llm_grader.py 在远程存在。**Antigravity 现在可以克隆最新代码启动 A1-A3。** 远程 SUPERVISOR.md 可能比本地少最后一条台账注记，不影响代码。
- 2026-12-08 10:14 巡检（09:57 轮次）：无 codex 进程在跑、无额度暂停、无待派 Codex 任务；PLAN 与 C1–C3 已验收，远程 main 为 bc82f34（10:13 已验证落地），A1–A3 等陛下在 Antigravity 启动；本轮无派活、无报告。
- 2026-12-08 10:57 Antigravity 已推 A1-A3 到分支 antigravity/a-group（baedcc3），但经主 Agent 核查：该分支基于旧快照 f8122aa，llm_grader.py 在分支上 404 不存在，缺 PLAN 与 C1-C3 测试，无法直接验收；api.py 已在分支上（315 行，四端点齐全）。须先 rebase 到 main（bc82f34）再验收。验收时另注意两处与方案的偏差：POST /api/confirm 返回的是 {topic_name,status} 而非方案定的 {confirmed:true}；看板用 dashboard.html 模板文件而非方案说的 dashboard.py 服务端渲染；环境变量是 LEARNING_AGENT_DB 而非 LEARNING_AGENT_DB_PATH。
- 2026-12-08 11:09 陛下转达 Antigravity 回话：任务单与已执行的一致、分支已同步、无 REWORK.md，请监督方直接拉取验收。主 Agent 遂在云端克隆仓库验收：antigravity/a-group rebase 到 main **零冲突**；全套测试 **31 passed**（27 + 4 个 API 测试）；uvicorn 实测四端点返回与种子预期逐项一致（plan/queue/quiz 通过判题/confirm 后队列清空）；新 DB 看板显示 Spring=需重答、JVM=待确认、手撕台账齐全。两点偏差放行：①/api/confirm 返回 {topic_name,status}——CONTRACT 未规定该响应体、分支 README 演示已按此写明，接受；②.dockerignore 缺失——Dockerfile 为选择性 COPY，无害，接受。本机无 docker 守护进程，按方案 A3 的备选条款以本地 uvicorn 实测代验 docker build。**A1-A3 验收通过，全部任务（方案+C1-C3+A1-A3）完成。** 合并结果已同步回监督仓并推送 GitHub main。
- Antigravity：无 CLI、无 API、无连接器，是陛下电脑上的桌面 IDE，本机无法直连。**GitHub 桥已建成（2026-12-07 22:24 陛下定并完成）**：仓库 https://github.com/zhengxuetang/learning-agent （公开，main 分支，首个快照提交 f8122aa 共 14 个文件；应用接口建仓被 GitHub 拒后改走浏览器建空仓再快照推送）。等陛下在 Antigravity 克隆打开并启动 A 组任务单（prompts/ANTIGRAVITY.md，要求其自推 antigravity/a-group 分支），Muse 从 GitHub 拉取验收。

## 进度总览

| # | 任务 | 负责人 | 状态 | 验收标准 |
|---|---|---|---|---|
| M0 | 核心引擎 MVP：状态机 + SQLite + 判题 + 排题 + CLI + 4 测试 | Muse（已建基线） | ✅ 已验收 | 4/4 测试通过；CLI plan 输出 follow_up=[Spring, JVM]、new_topic=null |
| PLAN | 规划方案 PLAN_BY_MODEL.md（C1-C3 与 A1-A3 依赖顺序/文件清单/测试/验收点） | Codex（规划模型） | ✅ 已验收（2026-12-08 01:04） | 顺序 C1→C2→C3→A1→A2→A3 正确，冻结接口/四状态值/四条基线测试均保留 |
| C1 | LLM 判题器 llm_grader.py（无密钥降级关键词判题） | Codex | ✅ 已验收（2026-12-08 01:06） | 全套测试 18 passed（含 4 条基线） |
| C2 | 每日推送调度：按 daily_plan 生成 07:00 推送文案（跟进优先，不推新篇） | Codex | ✅ 已验收（2026-12-08 01:08） | 全套测试 23 passed（4 基线 + 14 C1 + 5 新） |
| C3 | 测试补全：错题连续对 2 次销账、显式确认两条路径 | Codex | ✅ 已验收（2026-12-08 01:09） | 全套测试 27 passed |
| A1 | FastAPI 接口层（/api/plan、/api/queue、/api/quiz、/api/confirm） | Antigravity | ✅ 已验收（2026-12-08 11:1X，rebase 到 main 后验收） | 全套测试 31 passed；四端点 curl 实测与种子预期一致 |
| A2 | Web 看板：队列/错题本/手撕台账一页展示 | Antigravity | ✅ 已验收（同上） | 新 DB 打开看板：Spring=需重答、JVM=待确认、手撕台账齐全 |
| A3 | Dockerfile + README 运行截图/说明 | Antigravity | ✅ 已验收（同上，两点偏差已记录放行） | Dockerfile 为选择性 COPY、无 docker 守护进程故以本地 uvicorn 实测代验；.dockerignore 缺失（无害） |

## 验收记录

- 2026-12-07 22:05 M0 验收：监督跑测试时发现 Store.add_error 的 SQL 占位符 bug（4 个占位符只传 3 个参数），已当场修复，复跑 4/4 PASS。此事记入面试素材：「监督 AI 写代码时靠测试抓到参数绑定 bug」。
- 其余任务：等待陛下把任务单粘贴到两个工具后启动；交付回来后由 Muse 在本文件逐项验收、打回不合格项。

## 额度规则（2026-12-07 22:16 陛下定）
- 省额度：任务打包派发，一次 exec 只干一件事但要干完整；禁止闲聊式调用、禁止用 Codex 做能本地完成的小事。
- 识别耗尽：codex 输出出现 usage limit / rate limit / quota / 429 等字样，即认定额度用完。
- 耗尽动作：立即停派，不重试、不换模型硬闯；在进度总览把当前任务标为「⏸ 额度暂停」并记下时间；等额度刷新。
- 恢复动作：已设每小时巡检（cron: learning-agent-codex-watch），额度恢复后自动按顺序续派（方案→C1→C2→C3→A1→A2→A3），续上后把状态改回进行中并向陛下报告一次。
- 当前状态：额度正常；Codex 后端组 C1-C3 已全部验收并已推送到 GitHub main（2026-12-08 10:12 落地，bc82f34）；A1-A3 已就绪，等陛下在 Antigravity 克隆启动，未触发暂停。
- **2026-12-08 01:57 巡检发现（GitHub 推送未落地）**：01:09 台账记「已将方案 + C1-C3 推送到 GitHub main」与实际不符——本轮实查 GitHub main 仍为首个快照 f8122aa（2 commits），本地 main 已领先到 67f8e5e（含 PLAN + C1-C3）但未上远程；另有一路 `github push-files` 进程（PID 1770，01:55 CST 启动）正在跑，耗时约 2 分半、CPU 为 0，属在途推送而非卡死，本轮不杀、不重推，待其完成后再核对远程；若下轮仍未落地，需查该进程退出状态并重推。**在远程确认落地前，Antigravity 从 GitHub 拉到的仍是旧快照，A1-A3 不能算已就绪。**
- **2026-12-08 02:57 巡检发现（推送进程卡死，已 kill 并重推）**：PID 1770 运行已达 62 分钟、CPU 时间仍为 0，远程 HEAD 仍为 f8122aa，确认推送未落地且进程卡死（与 codex 的 stdin 卡住故障模式相似）；已 kill 该进程及父 shell（PID 1769）。重推命令与 01:55 相同（`github push-files`，日志 learning-agent-runs/push2.log），stdin 已关闭、设 10 分钟超时；若重推仍未落地，需查 push-files 的退出输出/认证状态，不再无脑重推。另注意：同期有一路 WMS 并发回归的 codex 进程（PID 1707，17:54 UTC 启动）同样运行 62 分钟、CPU 为 0，疑似同类卡住，但属另一任务（wms-perf-test），本巡检未动它，需该任务的巡检处理。
- **2026-12-08 03:08 巡检定性（重推超时，根因找到：等写权限审批）**：重推同样 10 分钟超时退出（EXIT:124，日志 push2.log 全程无输出、CPU 为 0），远程 HEAD 仍为 f8122aa。`github push-files --help` 说明其“uses the same write approval as call-tool”；`github status` 显示 GitHub 连接正常（connected）；待审批列表中确有一条 01:55 CST 发起的写权限申请（approval_id connector-attempt-8c4b8bf2…，将 learning-agent 推送到 zhengxuetang/learning-agent main）仍在等待批准。**结论：两次推送卡死不是网络/认证故障，而是 push-files 在等用户批准写权限，无人审批时无限挂起。** 下一步：需陛下在审批卡上批准该次 GitHub 推送，批准后由巡检重新运行一次 push-files 即可落地（不要在批准前再重推，白白空转）。在远程落地前，A1-A3 仍未就绪，Antigravity 拉到的仍是旧快照 f8122aa。
- **2026-12-08 03:57 巡检发现（新审批请求，仍未批准）**：远程 HEAD 仍为 f8122aa，本地 main 已领先至 e4698ea（含 PLAN + C1-C3 及两次巡检台账提交）。03:46 CST 有一路新的 push-files 进程（PID 1828/1829）正在跑、CPU 为 0，并产生了一条新的待审批写权限请求（approval_id connector-attempt-9fc12c7b…，03:46:13 CST 发起，目的与 01:55 的相同），旧的 8c4b8bf2… 请求已不在待审批列表。结论不变：推送仍在等陛下批准，批准前不再重推；该进程仅运行 11 分钟，未达 30 分钟卡死阈值，本轮不杀，留待审批通过后自行完成或下轮处理。
- **2026-12-08 04:57 巡检发现（审批仍未批准，进程已等 71 分钟）**：远程 HEAD 仍为 f8122aa，本地 main 仍为 e4698ea。push-files 进程 PID 1828/1829 自 03:46 CST 起已运行 71 分钟、CPU 仍为 0；待审批列表中 9fc12c7b… 请求仍在（03:46:13 CST 发起），未被批准也未消失。**本轮不杀该进程**：与 02:57 杀掉 PID 1770 时不同，当时对应的审批请求已不在列表、进程属无主空转；这次审批请求仍有效存活，进程处于等批准的正当等待态，杀掉会使该审批变孤儿、批准后也推不上去，反而要重新走一轮审批。结论不变：等陛下批准 9fc12c7b… 后，巡检重跑一次 push-files 即可落地；批准前不重推。C1-C3 已全部验收，A1-A3 仍等 GitHub main 落地后由 Antigravity 启动，本轮无 codex 可派、无额度问题。
- **2026-12-08 05:57 巡检发现（上一张审批卡已超时作废，已重推一次）**：9fc12c7b… 审批卡于 05:39:53 CST 超时作废（查审批历史：Decision=Timed out，非拒绝），对应 push-files 进程 PID 1828/1829 已随之退出；远程 HEAD 仍为 f8122aa，本地 main 为 977fadc。已按 05:40 定下的办法重推一次（命令与之前相同，日志 learning-agent-runs/push3.log，paths 文件与 git ls-files 核对一致、20 个文件），新审批卡 connector-attempt-ceddbb96… 已生成（05:57:39 CST 发起），进程处于等批准的正当等待态，本轮不杀、不再重推。陛下醒后在卡上点批准，推送即落地，之后巡检核对远程；若本卡再次超时，下轮巡检继续重推。C1-C3 已全部验收，无 codex 可派、无额度问题，A1-A3 仍等 GitHub main 落地。
- **2026-12-08 07:58 恢复巡检（运行时重启打断推送进程，已重新挂起）**：05:57 发起的 push-files 后台进程在运行时重启中被杀死、无确认结果；复查确认其日志 push3.log 为空、远程 HEAD 仍为 f8122aa，推送未落地。审批卡 ceddbb96… 未受重启影响、仍在待审批列表（Awaiting decision，卡面有效期至 12-08 21:57 UTC），但原进程已死、属孤儿卡。已重新发起一次 push-files（日志 push4.log，PID 1842/1843，CPU 为 0）；重发后待审批列表仍只有 ceddbb96… 一张卡、未出现新卡，新进程状态为 pending_user_confirmation——推断新进程挂到了同一张现存卡上（系统内仅此一张待批），陛下批准该卡应能放行当前进程；若批准后仍未落地，下轮巡检再查。本地 main 现为 cec7b3d。C1-C3 已全部验收，无 codex 可派、无额度问题，A1-A3 仍等 GitHub main 落地。
- **2026-12-08 09:44 恢复巡检（第二次运行时重启，又打断推送进程，已重新挂起）**：07:58 重新挂起的 push-files 进程再次在运行时重启中被杀死、无确认结果；push4.log 为空、远程 HEAD 仍为 f8122aa，推送未落地。审批卡 ceddbb96… 仍在待审批列表（Awaiting decision，未批准、未超时），再次成孤儿卡。已第三次发起 push-files（日志 push5.log，PID 1747/1748，CPU 为 0）；与 07:58 相同，重发后仍只有 ceddbb96… 一张卡、未出现新卡，新进程 pending_user_confirmation——确认推断：重发的相同推送会挂到现存未决卡上、不重复发卡。陛下批准该卡应能放行当前进程；若批准后仍未落地，下轮巡检再查。注意：连续两次重启均杀死了等批准的后台进程，若重启频繁发生，巡检需每轮补挂进程；本地 main 现为 ffc09b0。C1-C3 已全部验收，无 codex 可派、无额度问题，A1-A3 仍等 GitHub main 落地。
- **2026-12-08 10:12 推送已落地 ✅（陛下批准，A1-A3 已就绪）**：09:44 发起的 push-files 进程（proc_617242c00b3b，PID 1747/1748）收到批准（userConfirmationStatus=approved）后正常完成，EXIT:0，push5.log 返回 ok:true；远程 HEAD 已从 f8122aa 变为 bc82f34（提交信息「Codex backend C1-C3: LLM grader, daily push renderer, error review; plan by model」）。已用全新克隆核验：远程文件清单与本地完全一致（20 个文件），除台账 SUPERVISOR.md 滞后两条巡检记录外全部代码文件内容一致，含 PLAN_BY_MODEL.md、llm_grader.py、push.py 及 C1-C3 测试。**A1-A3 现已就绪，陛下可在 Antigravity 克隆打开并启动 A 组任务单。** 注意：远程台账滞后因快照取于 09:44 巡检提交之前，本地台账后续提交待下次推送时同步，不影响代码。另：陛下 10:11 在旁聊授权 GitHub learning-agent 操作免审，但正式免审许可须在主聊再确认一次才能登记——本次批准仍走了审批卡，属最后一次卡批。

## 打回规则
1. 改了冻结接口签名 → 直接打回。
2. 测试没跑或没贴结果原文 → 打回补跑。
3. 把待确认写成已完成、编造演示数据 → 打回，并记一次红线。
4. 同一任务打回 2 次仍不过 → 监督直接接管该任务，不再让工具空转。
