# 实验 2：Durable Runtime

长期运行的关键是让执行进程可丢弃，让事件、Session 和任务状态可恢复。Always-on Agent 大部分时间应当休眠，由事件或定时器唤醒。

## 阅读

- [Building always-on agents](https://claude.com/resources/articles/building-always-on-agents)
- [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)
- [Harness design for long-running application development](https://www.anthropic.com/research/harness-design-long-running-apps)
- [Scaling Managed Agents: Decoupling the brain from the hands](https://www.anthropic.com/research/managed-agents)

## 要实现什么

把实验 1 改成事件驱动 Runtime：

1. HTTP handler 只验证并写入 durable inbox，随后立即响应；
2. scheduler 把到期 timer 转成 inbox event；
3. 单个 worker 领取事件并获取有期限的 lease；
4. harness 从追加式 session log 恢复上下文并运行 Agent Loop；
5. 每次外部副作用前后写 checkpoint；
6. outbox 可靠地发送报告或通知。

单机实现可用 SQLite。`event_id` 或上游消息 ID 作为去重键；副作用使用独立的 idempotency key。

## 恢复不变量

- inbox 是待处理事件的事实来源，唤醒信号丢失不等于事件丢失；
- session log 只追加，harness 和 sandbox 不保存唯一状态；
- lease 到期后其他 worker 可以接管；
- checkpoint 表示已持久化的执行边界，不能只保存自然语言摘要；
- outbox 发送和业务状态提交之间不能留下“已完成但永远没通知”的缝隙；
- Session 可以绑定多个 Run，一次 Run 失败不应破坏历史。

## 故障注入

在下列位置随机终止进程，再重启 worker：

- 领取事件之后、标记运行之前；
- 工具产生结果之后、写 checkpoint 之前；
- checkpoint 之后、提交副作用之前；
- 副作用成功之后、记录成功之前；
- outbox 取出消息之后、确认发送之前。

另外同时投递两个相同事件，并让 scheduler 重复触发一个 timer。

## 验收

- 100 次随机 kill 后，每个事件最终进入 `succeeded`、`failed` 或 `needs_human`；
- 同一事件最多产生一次业务副作用；
- 重启只依赖数据库和标准 sandbox 初始化，不依赖旧进程内存；
- 租约过期事件能被另一 worker 接管；
- 重复 timer 不产生重复报告；
- 任一终态都能从 session event 和 checkpoint 解释，不靠读取 worker 日志猜测。

## 设计复盘

画出 session、harness、sandbox 三者的接口。若替换任一实现会迫使另外两者读取它的私有数据库或容器文件，说明边界仍然耦合。
