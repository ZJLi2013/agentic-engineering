# 实验 6：Multi-Agent 与分布式协作

只有能独立推进、并行结果有价值且可验证时，多 Agent 才值得额外成本。先证明并行优于单 Agent，再把进程内调用升级为可靠的分布式任务。

## 阅读

- [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)
- [Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/research/building-c-compiler)
- [Patterns and problems in multiagent systems](https://www.anthropic.com/research/multiagent-systems)
- [Building effective AI agents](https://www.anthropic.com/research/building-effective-agents)

## 第一阶段：Orchestrator-workers

让 orchestrator 把研究问题拆成 3–5 个可独立验证的子问题。每个 task contract 包含：

- 问题、输入引用和明确的非目标；
- 期望输出 schema；
- 来源和质量要求；
- 预算、deadline 和取消条件；
- task id、幂等键和父 trace；
- 失败时返回部分结果的格式。

worker 只获得任务需要的上下文。聚合器按来源覆盖、冲突和缺口合并结果，不能直接拼接 worker 文本。

## 第二阶段：跨进程与跨机器

用 durable mailbox 替换进程内函数调用，并增加：

- worker 身份和能力声明；
- 至少一次投递与消费端幂等；
- lease、heartbeat、超时接管和取消；
- task 状态机和追加式消息历史；
- 结果 schema 版本；
- 对重复、乱序和迟到消息的处理；
- 跨 trace 的因果关联。

这些机制才构成分布式协作。Orchestrator-workers 本身不是通用 A2A 协议。

## 对照实验

对 20 个固定研究问题比较：

- 单 Agent 顺序执行；
- 单 Agent 使用固定 workflow；
- orchestrator + 3 workers；
- orchestrator + 5 workers。

记录答案质量、来源覆盖、墙钟时间、token、失败率、重复工作和聚合错误。对共享上下文多、依赖链长的任务单独分组。

## 故障注入

- 两个 worker 领取同一任务；
- worker 完成后、确认消息前崩溃；
- worker 心跳正常但没有实质进展；
- worker 返回格式正确但来源不支持结论；
- orchestrator 产生重叠或互相依赖的拆分；
- 一个结果迟到并与已聚合结论冲突；
- worker 所在机器永久离线。

## 验收

- 重复投递不会产生重复副作用或重复计费记录；
- lease 到期任务能接管，旧 worker 的迟到结果不会覆盖新结果；
- 单个 worker 失败时，聚合结果明确标出缺口或进入失败状态；
- 每条最终结论能追到 worker、来源和父任务；
- 至少一类任务证明并行在质量或延迟上显著优于单 Agent；
- 对没有收益的任务保留单 Agent 路径，并写明选择条件；
- mailbox、身份、幂等和状态同步都有独立测试。

## 何时不要并行

任务需要所有 worker 共享不断变化的完整上下文、子任务强依赖、验证成本高于执行成本，或单次结果价值不足以覆盖多倍 token 时，优先使用单 Agent 或确定性 workflow。
