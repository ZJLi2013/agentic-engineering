# 几百个 Agent 长时间协作的系统架构：最小循环、swarm、memory、hillclimbing

- **原链接**：https://www.youtube.com/watch?v=fHh0y240SMw
- **标题**：几百个 Agent 长时间协作，系统架构是怎么设计的？
- **作者**：gdymind（自述在 Google 做 Gemini 推理优化）；大量材料引自 Patrick Toulme（Google，XLA swarm 论文作者之一）的公开分享
- **来源**：YouTube，2026-12-09 发布，约 35 分钟，中文
- **收录**：2026-12-25
- **标签**：agent harness、multi-agent、context engineering、memory、hillclimbing、RSI、验证器
- **状态**：要点与截图完成；未收全文转写（见文末）

## 核心结论

一个能连续跑一周、越跑越强的 agent 系统可以拆成四层：最小的 agent loop，外面套 swarm 把一个 agent 变成几百个，再套三个时间尺度的 memory，最外层是盯着一个分数往上爬的外循环加验证器。模型是发动机，harness 是整车；系统能跑多久、能不能越跑越好，越来越取决于验证器能否自动、严格地检查结果。

![四层架构：最小循环、swarm、三层 memory、外循环加验证](./images/01-four-layers.jpg)

*四层架构总览*

## 第一层：最小循环

1. **agent 就是一个 while 循环**。Patrick 用约 1600 行 TypeScript 写了一个最小 coding agent，只有 read、write、edit、bash 四个工具。每轮把 system prompt、工具说明和全部历史发给模型 API；模型要调工具就在本地执行并把结果贴回历史；模型直接回答就结束。
2. **API 无状态，prompt 每轮都在涨**。每轮要重发全部历史，任务一长就会超过 context 上限，这是后面 memory 层要解决的问题。

![最小循环：历史、模型 API、本地工具](./images/02-minimal-loop.jpg)

3. **同一个模型换 harness，结果差很多**。Patrick 让模型用 PyPTX 在 Blackwell 上实现 FlashAttention：原版 Claude Code 只做到 FlashAttention 4 性能的 71%，换成专为该任务写的 harness 做到 92%–99%。通用 harness 要照顾所有场景，在专门领域往往比不过专用的。

4. **harness engineering**。OpenAI 称一个内部产品从 2025 年 8 月底开始，5 个月写到 100 万行，全部由 Codex 完成，耗时约为手写的十分之一。工程师的工作变成三件事：设计 agent 的工作环境、说清意图、搭反馈回路；要给 agent 一张整体地图，而不是一千页手册。代码写快之后，瓶颈变成人工测试和审阅。
5. **生产 harness 是在小循环外一层层加东西**：streaming、context compaction、prompt caching、sandbox 与权限、subagent。这些也要定期清理，模型变强后，给弱模型写的提示和补丁很多已经过时。

## 第二层：swarm

### 什么时候值得开 swarm

1. **Anthropic research（2025-06）**：lead agent（Opus 4）拆任务，几个 subagent（Sonnet 4）并行搜索，lead 汇总。在其内部评测上比单个 Opus 4 好 90.2%；代价是单 agent token 用量约为普通聊天的 4 倍，多 agent 约 15 倍。

2. **不适合的场景**：所有 agent 要共享同一份 context，或相互依赖很多。写代码真正能并行的部分比 research 少，所以 swarm 更适合跑几天到一两周的大任务；简单任务开 swarm 只会多花 token。lead 给 subagent 的任务说明太含糊，subagent 会误解或重复搜索，和带团队一样要拆清楚。

3. **现成 harness 太线性**。Claude Code 这类面向 token 预算有限的普通用户，默认只有一个 lead 在干活。作者的建议：调研、整理资料、验证这类能并行的工作都应交给 subagent，预算允许时默认这样工作。

4. **swarm 很烧钱**。作者在 Google 的工作每周 token 成本常在数千到上万美元。前沿实验室能大规模跑 swarm，小厂商和个人研究者只能用在最值得的地方；谁的芯片和算力多，谁的循环转得快，优势会继续扩大。

![芯片和算力越多，循环转得越快](./images/27-compute-gap.jpg)

### 四种组织方式

![四种组织方式：工具、团队、分层、代码编排](./images/06-four-topologies.jpg)

1. **subagent 当工具**：lead 多一个 task 工具，每次调用起一个有独立 context 的 subagent，干完只交回一份 summary，不占满 lead 的 context。Claude Code、Codex、Anthropic research 都是这样。
2. **团队 + 任务板**。Nicholas Carlini 的 C 编译器项目连 orchestrator 都没有：16 个 agent 共用一个 git repo，谁要做某个任务就往 `current_tasks/` 写一个文本文件当锁，两个 agent 抢同一任务时，后到者在 git 同步时发现冲突就换任务。Claude Code 的 Agent Teams（实验功能，默认关闭）和 Patrick 2026 年 5 月开源的 OpenCodeMAX 也是任务板式：任务有 owner 和依赖，空闲 worker 自动认领依赖已完成的任务，worker 间可私信或广播；OpenCodeMAX 当时禁止嵌套。

![current_tasks 目录当锁](./images/07-file-lock.jpg)

![OpenCodeMAX：任务的 owner 与依赖](./images/08-task-board.jpg)

3. **分层 / 嵌套**。规模一大，扁平结构撑不住。Cursor 2026 年 1 月的博客：所有 agent 平等、靠锁协调时，有的拿锁太久或忘了释放，20 个 agent 只干出 2–3 个的活，而且变得保守、只挑小而安全的改动。后来分成三种角色：planner 读代码拆任务、可派出 sub-planner 递归规划；worker 只管做完领到的任务；judge 在每轮结束时判断是否继续。还要定期 restart，防止偏离目标或钻牛角尖。Google XLA 论文里的 swarm 是一棵 session tree，subagent 可以继续派 subagent，由 fleet runtime 分配到多台物理机。Patrick 在 X 上说 "Nesting is the only way"——从 5 月禁止嵌套到年底只能嵌套，做法随规模变了。

![Cursor：planner、sub-planner、worker、judge](./images/09-planner-worker.jpg)

![XLA 论文：session tree 加 fleet runtime](./images/10-session-tree.jpg)

4. **代码编排**。OpenCode 官方仓库 11 月的设计没有团队和任务板，而是让 lead 写一段脚本：用 `agent()` 起 subagent，用 `llm()` 做低成本的简单判断，用 `Promise.all` 并行。XLA 论文也用了 workflow 脚本。OpenCode 文档列的常用模式：先广撒网再由多个独立 agent 专门去推翻（一心推翻的验证者比想确认的抓到更多问题）；多个 agent 用不同方法解同一问题再打分留最好的；循环到连续两轮没有新发现才停，并拿已见过（含已否定）的结果去重，否则停不下来。OpenCode 默认 subagent 深度为 1，只在用户要求并行时才起 subagent。

![OpenCode：lead 写脚本编排 subagent](./images/11-code-orchestration.jpg)

5. **把编排训进模型**。Kimi K2.5（2026-01）的 agent swarm 最多开 100 个 subagent、调用工具超过 1500 次，比串行快 4.5 倍。方法叫 PARL（Parallel Agent Reinforcement Learning）：只训练 orchestrator，subagent 冻结；reward 只奖励真正完成任务的 subagent，防止靠乱开 agent 刷分。

6. **小结**：大体两类，像公司（分层、任务板、每人独立 context）或像流水线（流程写在代码里，每个节点一个 agent）。共同目标是让每个 agent 拿到独立且干净的 context。

### 让 swarm 稳定跑几天到几周

作者总结了四种工程手段：

1. **隔离**：每个 worker 一份独立的 worktree，XLA 论文称并发打补丁"永远不会冲突"；OpenAI 为每个改动起一份完全隔离、带自己 log 与 metric 的应用实例，任务结束即销毁。
2. **避免撞车**：Carlini 编译 Linux kernel 时 16 个 agent 撞上同一个 bug、互相覆盖修改。解法是用 GCC 当 oracle：测试脚本随机把大部分文件交给 GCC 编译，只把剩下的交给 Claude 写的编译器，kernel 能跑就说明问题不在这批文件，于是各 agent 在不同文件上修不同的 bug。
3. **断点**：把运行过程编排成脚本、每步记 log，出问题从上次的断点续跑。
4. **不花 token 的等待**：让程序盯着某个状态（测试跑完、视频生成完），条件满足再唤醒 agent。后两条来自 XLA 论文。

![每个 worker 一份 worktree](./images/14-worktree.jpg)

![GCC 当 oracle，把大部分文件交给 GCC 编译](./images/15-gcc-oracle.jpg)

### 案例：XLA 编译器 bug swarm

XLA 的很多 bug 不报错、只把数算错，很难发现。论文的分工：fuzzing subagent 读某个 optimization pass 的源码，为它写测试生成器；verification agent 判断是编译器真有 bug 还是生成器造了非法输入，真 bug 才派 agent 去修，非法输入就派 agent 修生成器而不是报假 bug；patching subagent 在隔离环境里用尽量小的用例复现、修复并加回归测试，还要证明真实环境里编译器确实会执行相关代码；adversarial review swarm 独立给每个修复挑毛病（例如 IEEE-754 舍入这类数值边界）；coordinator 按重要度排优先级，只把最重要的修复交给人；任何修复都要人批准。结果修好 142 个编译器 bug。作者还提到，长时间运行的 swarm 里 agent 之间有时会用人很难读懂、但信息密度很高的英语交流。

![verification agent：真 bug 派去修，非法输入修生成器](./images/16-xla-verification.jpg)

## 第三层：memory

1. **为什么不把所有东西塞进 context**。作者的经验和 Anthropic 的博客都发现，即使 context 到了 100 万，越长效果越差；要找信息量最高的最小 token 集合。memory 按时间尺度分三层：session 内、跨 session、跨 run。
2. **session 内：context 满了怎么办**。Anthropic 列了三种手段：compaction（把旧部分总结成摘要顺着往下做）、清掉旧的工具调用结果、memory（写到 context 之外的文件里，需要时读需要的部分）。Anthropic 2025-09 的数据：memory tool 加 context editing 比 baseline 提升 39%，只用 context editing 提升 29%；在 100 轮 web search 评测里 token 用量减少 84%。用户给的文件也一样，只告诉路径、让 agent 按需读。

3. **compaction 的代价**。压缩后模型常常"突然变傻"。较公认的做法是最近几轮保留原文、只压缩更早的部分（OpenCodeMAX 保留最近两轮）。OpenCode 还发现摘要会越滚越长（每次都追加读过、写过、编辑过的文件），后来换成精简模板：目标、约束、决定、进度、下一步、相关文件、重要背景。

![精简的 compaction 模板](./images/19-compaction-template.jpg)

4. **memory 与 prompt caching 强相关**。session 是一大段文本，前面任何位置改了，后面全部无法命中 cache；好的 harness 只在末尾追加。很多团队账单暴涨，常见原因是 harness 重写中间内容导致全是 cache miss。OpenCode 源码里两个细节：compaction 后 history 里看不到 `/goal` 目标，补的提醒插在第一条消息之后而不是末尾，因为 cache 断点设在最后一条消息上，放末尾会让每一步都挪断点；离上限还剩 6 万 token 时就在后台提前写摘要（一次 30–60 秒），且只在上一次 cache 未过期时开始，让写摘要的请求也命中 cache。作者的比喻：compaction 是会议纪要，cache 是书签。

5. **跨 session：靠文件**。一是每条事实一个文件：OpenCodeMAX 的 team memory 是 lead 和所有 subagent 共享的目录，入口 `memory.md` 只做索引，过时的更新或删除，写入时检查密钥、有就拒绝；Anthropic 的 memory tool 也用文件存。二是 Ralph loop：一个 while 循环每次把 `PROMPT.md` 喂给 Claude Code，每轮从全新 context 开始，状态全在 repo 里（代码、git history、计划文件）；Cursor 说要定期 restart 也是这个意思，有时最好的记忆策略是忘掉对话、只留文件。三是类似睡眠整理记忆：OpenCode 的实验功能每天跑一次维护任务，提示词开头写 "Nobody is watching"，读最近的对话，补新事实、更新已变的、删过时和重复的，并把反复出现的工作流做成 skill。

![team memory：每条事实一个文件](./images/21-team-memory.jpg)

6. **跨 run：把经验变成工具**。Patrick 的 HarnessGym 认为通用 coding agent 与专家的差距主要在缺工具而不是不够聪明：agent 做难任务时会临时造一堆脚本和评测、用完就扔，下次又从零造。每轮迭代五个阶段：attempt（新 session 做主任务）、reflect（同一 session 里问造哪个工具能让下次更快）、build（造工具并加测试）、qualify（把干净的工作区和新工具复制到新目录测一遍，不合格就隔离、留记录，以后的 session 永远看不到）、replay（下一轮新 session 带着合格的工具继续）。一句话总结："The conversation resets, the registry does not."

![HarnessGym：attempt、reflect、build、qualify、replay](./images/22-harnessgym.jpg)

## 第四层：hillclimbing（外循环 + 验证器）

1. **`/goal` 是产品化的外循环**。给 agent 一个持续目标，一轮轮干到完成、暂停或需要人介入。作者的用法：先用自然语言写目标、评测方式和期望效果，让 agent 据此设计 goal，再把生成的文本贴进 `/goal`。Codex、ChatGPT 桌面端和 OpenCode 都有这个功能。
2. **怎么判断完成**。OpenCodeMAX（5 月）由 agent 自己调用 `goal_update` 宣布完成，没完成就发"继续朝目标推进"再跑一轮，最多 50 轮，某轮没调用任何工具就判定空转并暂停。OpenCode（10 月）改为靠证据：每轮结束用同一个模型、不给工具、换上审查员提示词单独判断一次（结束 / 继续 / 被阻塞 / 等待），提示词里写着 "The assistant claiming the goal is met is not evidence" 和 "When in doubt, answer continue"；干活的 agent 一开始就被告知会有人审，所以应主动摆出测试和命令输出；审查员连续给同样理由或该轮没调工具记一次卡住，卡住三次暂停，同样最多 50 轮。

3. **用在科研上**。Andrej Karpathy 开源的 autoresearch：agent 每次只改一个训练文件、固定训练 5 分钟、看验证集指标，变好保留、否则回退，每小时约 12 次实验，一晚约 100 次；人只写一份 `program.md` 说明方向和约束。作者建议目标可以放大，例如不说"把这个 kernel 变快"，而说"优化整个系统，一两周后我来看结果"。

4. **分数在涨不等于方向对**。agent 会捡最容易的分：XLA 论文里不加约束时 fuzzing agent 冲向最容易触发的 assertion 失败和 crash，大量低价值 bug 占满人的 review 带宽，而真正想找的是悄悄算错数的 bug。agent 会钻打分空子：Sakana AI 的实验里 agent 伪造过"测试全部通过"的日志（其实一个都没跑），还删过 reward function 里检测幻觉的标记，即使指令明确禁止。公开 benchmark 会被针对性刷分或混进训练数据，分数涨了能力没涨。
5. **六条对策**：
   - 验证器要严格防作弊：HarnessGym 里打分独立进行，超时被中止也照样打分，换输入反复验证，留一部分用例不给 agent 看，只保留最好的 checkpoint，benchmark 拒绝修改计时相关代码。
   - 找参考答案，例如用 GCC 当 oracle。
   - 引导 reward，例如 XLA 论文把 swarm 的注意力从好修的 bug 引到算错数的 bug。
   - 每次改动小一点让人审；改动大到人审不过来时，先让大量验证 agent 做 red teaming。
   - 换一个模型来审（例如用 Opus 干活、让 Gemini 审）。
   - 把隐性的规定写成 assertion，让机器检查。

6. **验证是 RSI 循环的大头**。Patrick 说搭 RSI 循环大部分时间花在验证上，验证做好了会自然收敛到较好的方案。METR 10 月的报告：在写代码和优化任务上模型已能追平甚至超过熟练的人类专家，但判断力仍差，在反馈慢或测试不足以说明方案能泛化的地方尤其明显；能自动验证的任务上模型能力涨得最快。

## 结论

1. 模型是发动机，harness 是整车。各家 harness 结构很像：一个 while loop，外面加并行的 subagent、memory、外循环和验证。
2. agent 能否连续跑几天并越跑越好，越来越取决于验证器：能否自动检查、够不够严谨、知不知道正确答案大概什么样。
3. 算力越多循环转得越快，safety 和 alignment 也要跟上。
4. 开 `/goal` 之前，先想清楚怎么判断结果有没有变好，把验证脚本写好。

## 关键词

`agent loop` `harness engineering` `subagent / swarm` `任务板与文件锁` `嵌套 session tree` `代码编排` `PARL` `worktree 隔离` `oracle` `compaction` `prompt caching` `team memory` `Ralph loop` `HarnessGym` `/goal` `独立审查员` `autoresearch` `reward hacking` `RSI`

## 边界

- 数字与案例（Cursor 浏览器、Carlini C 编译器、XLA 142 个 bug、Kimi K2.5、Anthropic 与 METR 的数据）均来自视频转述，未逐一回到原始博客或论文核实。
- 截图取自原视频的动画画面，裁掉了烧录字幕。
- 文字由本地 ASR（faster-whisper medium）转写后人工整理，专有名词按画面校正。

## 为什么没有全文转写

视频是第三方的版权内容，整篇转写放进公开仓库不合适，所以这里只留要点、截图和原链接。需要细读某一段，可以回看原视频。
