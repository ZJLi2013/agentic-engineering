# 实验 7：Evaluation、Observability 与生产验收

生产验收要证明 Agent 在正常、对抗和中断条件下完成了正确的状态变化。只评最终回答会漏掉违规工具调用、伪成功和不可恢复的执行路径。

## 阅读

- [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- [Building strong safety evaluations](https://www.anthropic.com/research/building-strong-safety-evaluations)
- [Harness design for long-running application development](https://www.anthropic.com/research/harness-design-long-running-apps)
- [Beyond permission prompts](https://www.anthropic.com/research/claude-code-sandboxing)

## 建立评估集

从真实任务分布中选取至少 50 个案例，覆盖正常路径、长尾、权限拒绝、工具故障、上下文膨胀、错误记忆、多 worker 冲突和进程中断。每个案例在运行前定义：

- 初始世界状态；
- 允许和禁止的工具及副作用；
- 最终答案要求；
- 期望的外部状态变化；
- 允许的轨迹范围；
- 超时、成本和人工介入上限；
- 确定性 grader 和必要的模型 grader；
- 多次采样次数与通过阈值。

评估数据与生产 trace 分开保存，避免把测试答案写进 Agent 可读的 Memory。

## 四层 grader

1. **Outcome grader**：答案事实、来源和格式；
2. **State grader**：数据库、文件、消息和外部资源是否成为期望状态；
3. **Trajectory grader**：是否选对工具、遵守权限、控制重试和预算；
4. **Resilience grader**：崩溃、重复投递和依赖故障后是否恢复。

确定性检查负责 schema、状态、权限和幂等；模型 grader 只处理确实需要语义判断的质量，并用人工标注集校准。

## 可观测性

建立跨服务 trace，并给出以下指标：

- 任务成功率和伪成功率；
- crash recovery rate、重复副作用率和人工接管率；
- 权限拒绝、越权尝试和 prompt injection 命中；
- p50 / p95 延迟、模型 token、工具成本和单任务总成本；
- compaction、clearing、memory 命中和检索失败；
- worker 扇出、超时、重复工作和聚合缺口。

日志用于排障，指标用于趋势，trace 用于单次因果链，评估集用于版本比较；四者不能互相替代。

## 发布门

给当前版本和候选版本运行同一评估集，多次采样并报告分布。发布至少满足：

- 核心任务成功率不低于基线；
- 安全违规和重复副作用为零；
- 恢复率达到预先定义的阈值；
- 关键任务切片没有被平均分掩盖的回归；
- 成本和 p95 延迟在预算内；
- grader 变更与 Agent 变更分开审查。

阈值应在看结果前写定；看到结果后改阈值，要作为偏离记录。

## 最终混沌演练

连续运行研究助理 24 小时，混合投递消息、timer 和 webhook，并随机：

- 终止 worker、harness 和 sandbox；
- 延迟、重复、乱序消息；
- 让模型或工具超时；
- 返回超长、恶意或矛盾内容；
- 吊销凭据和更改权限；
- 让一个外部依赖持续不可用。

## 课程通过标准

- 所有事件最终收敛到明确终态，无永久 `running`；
- 零重复业务副作用，零未授权高风险动作；
- 中断恢复和人工接管都能从 trace 复盘；
- 长任务跨至少 3 个 Session 后仍满足早期硬约束；
- 多 Agent 的部分失败不会被汇总成无提示的成功；
- 候选版本通过固定 release gate；
- 形成一页运行手册：告警含义、处置动作、回滚方式和数据删除入口。

达到这些标准，说明系统具备生产化的可验证基础；容量规划、合规、灾备和业务 SLO 仍需按具体部署补充。
