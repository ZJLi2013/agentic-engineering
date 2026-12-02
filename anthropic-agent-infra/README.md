# Anthropic Agent Infra：从 Always-on Agent 到生产级 Runtime

这是一条以“做出一个可恢复、可约束、可评估的长期运行 Agent”为终点的实践路线。它把 Anthropic Engineering、Research、Claude Cookbook 中分散的文章组织成 7 个递进实验；每一步都要求故障注入和机器可判定的验收，而不是读完文章或跑通一次演示。

## 最终要做出的系统

贯穿课程的项目是一个事件驱动的研究助理：

1. 接收用户消息、定时任务和 webhook；
2. 检索资料并调用外部工具；
3. 把任务拆给多个 worker，聚合带来源的结果；
4. 进程或机器中断后从持久状态恢复；
5. 对高风险动作实施权限、沙箱和人工批准；
6. 用 trace、状态变化和评估集证明任务确实完成。

实现语言和模型不限。建议从单机、SQLite 和一个模型开始；每个实验只增加当前验收需要的基础设施。

## 先分清五组概念

- **Run / Session / Checkpoint / Memory**：Run 是一次被唤醒后的执行；Session 是追加式事件历史；Checkpoint 是执行状态的恢复点；Memory 是供未来 Session 按需读取的长期信息。
- **Compaction / Tool-result clearing / Memory**：Compaction 有损压缩整段当前上下文；clearing 删除可重新取得的旧工具结果；Memory 在上下文外跨 Session 持久化。三者不能互相替代。
- **Tool / MCP / Skill**：Tool 是原子执行能力；MCP 是连接工具和数据源的协议；Skill 是完成一类任务所需的流程、知识和资源包。
- **Orchestrator-workers / Distributed agents / A2A**：任务拆分和并行汇总只解决协作模式；跨进程、跨机器还要补消息协议、身份、幂等、租约、状态同步和可靠投递。
- **Final-answer eval / Trajectory eval / State eval**：答案正确只覆盖结果；还要检查工具轨迹是否合规，以及外部世界的状态是否真的改变。

## 实践路线

按顺序完成。每个实验约 3–6 小时；第 7 个综合实验约 1–2 天。

1. [最小 Agent Loop 与可观测基线](./labs/01-agent-loop.md)：先固定事件、状态和 trace 的最小契约。
2. [Durable Runtime](./labs/02-durable-runtime.md)：加入 inbox、scheduler、session log、checkpoint、幂等和崩溃恢复。
3. [Context Engineering](./labs/03-context-engineering.md)：用预算驱动 compaction、tool-result clearing 和按需加载。
4. [Memory Lifecycle](./labs/04-memory.md)：实现形成、检索、合并、纠错和来源追踪。
5. [Tools、MCP、Skills 与安全边界](./labs/05-tools-and-security.md)：动态发现能力，并把权限落实到执行边界。
6. [Multi-Agent 与分布式协作](./labs/06-multi-agent.md)：从并行 worker 走到可重试的跨进程 mailbox。
7. [Evaluation、Observability 与生产验收](./labs/07-production-eval.md)：建立回归集、故障注入、release gate 和运行 SLO。

## 统一实现契约

各实验可以更换框架，但应保留以下可观察对象，避免后续只能靠聊天记录判断成败：

- `event`：`event_id`、`source`、`session_id`、`payload_ref`、`status`、`attempt`、时间戳；
- `session_event`：只追加，记录输入、模型输出、工具调用、状态变化和 checkpoint 引用；
- `task`：`task_id`、父任务、owner、依赖、租约、状态、幂等键；
- `tool_call`：工具名、参数摘要、权限决策、结果引用、耗时和错误；
- `memory_item`：内容、来源、形成时间、置信度、版本、失效条件；
- `trace`：一次 Run 的稳定 ID，并能关联上述对象。

机密、完整 prompt 和大块工具结果不应直接写进 trace；保存引用、摘要和受控存储位置。

## 最终验收

生产级在本课程中表示以下行为有证据成立，不表示“部署到了云上”：

- 同一事件重复投递不会产生重复副作用；
- worker 在工具调用前后、checkpoint 前后被杀死，任务仍能恢复或明确进入人工处置；
- 长任务跨至少 3 个 Session 后，关键约束和待办不丢失；
- 恶意检索内容不能越过文件、网络、凭据和高风险动作边界；
- 一个 worker 超时或返回坏结果时，聚合器不会把整项任务静默标成成功；
- 固定评估集同时检查最终答案、执行轨迹、外部状态和恢复能力；
- 每次发布都能比较成功率、恢复率、违规率、p95 延迟和单任务成本。

## 官方阅读路线

### Runtime 与长期任务

- [Building always-on agents](https://claude.com/resources/articles/building-always-on-agents)
- [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)
- [Harness design for long-running application development](https://www.anthropic.com/research/harness-design-long-running-apps)
- [Scaling Managed Agents: Decoupling the brain from the hands](https://www.anthropic.com/research/managed-agents)

### Context 与 Memory

- [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)
- [Context engineering: memory, compaction, and tool clearing](https://platform.claude.com/cookbook/tool-use-context-engineering-context-engineering-tools)
- [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory)
- [Introducing Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval)

### Multi-Agent

- [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)
- [Building effective AI agents](https://www.anthropic.com/research/building-effective-agents)
- [Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/research/building-c-compiler)
- [Patterns and problems in multiagent systems](https://www.anthropic.com/research/multiagent-systems)

### Tools、MCP 与 Skills

- [Writing effective tools for agents — with agents](https://www.anthropic.com/research/writing-tools-for-agents)
- [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)
- [Code execution with MCP: Building more efficient agents](https://www.anthropic.com/research/code-execution-with-mcp)

### Evaluation 与 Security

- [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- [Building strong safety evaluations](https://www.anthropic.com/research/building-strong-safety-evaluations)
- [Beyond permission prompts: making Claude Code more secure and autonomous](https://www.anthropic.com/research/claude-code-sandboxing)

## 使用边界

这份路线是基于官方材料的原创实践设计，不是 Anthropic 官方课程。文章中的架构和实验结果是设计输入，不自动构成生产保证；每个结论都要在自己的负载、模型、工具和风险边界下重新评估。
