# 实验 1：最小 Agent Loop 与可观测基线

先把“一次执行发生了什么”变成可查询的事实，再增加长期运行能力。没有这层基线，后续的恢复、记忆和评估都只能依赖模型自述。

## 阅读

- [Building effective AI agents](https://www.anthropic.com/research/building-effective-agents)
- [Writing effective tools for agents — with agents](https://www.anthropic.com/research/writing-tools-for-agents)

阅读时只回答两个问题：什么时候固定 workflow 已经足够，以及工具返回什么信息最有利于 Agent 选择下一步。

## 要实现什么

实现一个单进程研究助理，输入一个问题后可以：

1. 选择 `search`、`read`、`write_report` 三个假工具中的一个；
2. 记录每次模型调用和工具调用；
3. 达到结束条件、预算上限或不可恢复错误时停止；
4. 输出带来源引用的报告。

先用内存中的假工具和固定测试数据，不接真实网络。状态机至少包含 `queued`、`running`、`waiting_tool`、`succeeded`、`failed`。

## 必须留下的证据

- 每次 Run 有稳定的 `trace_id`；
- 每个模型决策记录输入版本、输出、token、耗时；
- 每个工具调用记录参数、结果引用、错误和耗时；
- 结束记录明确区分完成、预算耗尽和失败；
- 报告中的每条事实能追到工具结果。

日志是观察记录，不是恢复状态；本实验不要从日志反推任务状态。

## 故障注入

- `search` 返回空结果；
- `read` 返回超长内容；
- 工具返回格式错误；
- 模型连续选择同一失败工具；
- 模型声称完成，但没有调用 `write_report`。

## 验收

准备 10 个固定输入并重复运行。以下条件全部满足才通过：

- 10 个 Run 都进入一个终态，没有无限循环；
- 超过最大步数时进入 `failed`，原因是结构化错误码；
- 缺少来源的报告不能进入 `succeeded`；
- trace 可以重建调用顺序，但不包含完整机密或超长工具正文；
- 同一测试失败时，能从 trace 定位到模型决策、工具行为或状态机中的一层。

## 不做什么

本实验不加入数据库、队列、多 Agent、向量库或 MCP。它们不能修复一个没有明确结束条件和可观察状态的 Agent Loop。
