# 实验 3：Context Engineering

上下文管理的目标是在有限预算内保留当前决策需要的信息。优先减少无关输入，再分别处理可重取工具结果、不可重取对话和跨 Session 信息。

## 阅读

- [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)
- [Context engineering: memory, compaction, and tool clearing](https://platform.claude.com/cookbook/tool-use-context-engineering-context-engineering-tools)
- [Code execution with MCP: Building more efficient agents](https://www.anthropic.com/research/code-execution-with-mcp)

## 要实现什么

为实验 2 的 harness 增加 context budget manager。每次模型调用前输出一份预算清单：

- 固定系统指令；
- 当前用户目标和硬约束；
- 最近对话；
- 当前任务状态和未决问题；
- 按需加载的工具定义；
- 工具结果；
- 检索内容；
- 预留输出空间。

实现三种独立动作：

1. **Tool-result clearing**：把较早、可重新获取的大结果替换成短引用，保留工具调用记录；
2. **Compaction**：把不可简单重取的历史压成结构化摘要，保留目标、决定、证据、未决事项和禁止事项；
3. **Just-in-time loading**：先暴露工具或 Skill 的简短元数据，命中任务后再加载完整定义。

## 对照实验

构造一个需要 30 次工具调用的固定任务，对比四组：

- 无管理；
- 只 clearing；
- 只 compaction；
- clearing、compaction 和按需加载组合。

每组记录任务成功率、输入 token、缓存命中、工具重复调用、关键约束遗失和延迟。不要只比较 token；更便宜但丢约束的方案不算改进。

## 故障注入

- 在第 5 步给出一个后续才会用到的硬约束；
- 返回一个占上下文大部分的可重取工具结果；
- 让 compaction 连续发生两次；
- 清理一个后续确实需要的工具结果，验证 Agent 会重新获取；
- 注册 200 个无关工具，验证调用前不会全部进入 prompt。

## 验收

- 组合策略完成固定任务，且硬约束零遗失；
- 相比无管理组，平均输入 token 明显下降，并报告实际比例；
- clearing 后仍保留“调用过什么”和结果引用；
- compaction 摘要能通过结构化 schema 校验；
- 新 Session 不依赖 compaction 恢复长期信息；
- trace 能说明每次清理或压缩的触发阈值、删除量和保留内容。

## 常见误区

- 把整个聊天记录复制到 Memory，只是把上下文膨胀移到了外部存储；
- 每轮都重写摘要会破坏 prompt cache，并引入持续的信息漂移；
- 工具说明写得再短，也不能替代动态发现和按需加载；
- 代码执行减少中间结果流经模型，但执行环境仍需沙箱和权限控制。
