# 实验 4：Memory Lifecycle

Memory 是对未来会需要什么的预测。可靠的长期记忆必须能追溯、合并、纠错和失效；向量检索只解决候选召回，不负责这些生命周期。

## 阅读

- [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory)
- [Introducing Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval)
- [Context engineering: memory, compaction, and tool clearing](https://platform.claude.com/cookbook/tool-use-context-engineering-context-engineering-tools)

## 要实现什么

在实验 3 上增加四层 Memory：

1. **原始层**：不可变的 session events、工具结果引用和用户纠正；
2. **笔记层**：从事件中形成的事实、偏好、过程和未完成任务；
3. **组织层**：主题索引、链接和可检索 chunk；
4. **工作入口**：每个新 Session 自动加载的短索引，只指向按需读取内容。

每条 memory item 至少保存来源、形成时间、置信度、版本、最后核验时间和失效条件。更新采用新版本或显式 supersede，不静默覆盖来源。

## 三条写入路径

- **Formation**：Session 中遇到高价值事实或明确纠正时写候选；
- **Consolidation**：合并重复笔记、建立链接，但保留来源；
- **Correction / Dreaming**：离线把笔记与原始记录重新核对，标记冲突、过期和错误。

离线整理不能只让模型“反思”。它必须读取原始证据，并把每次改动写成可审核记录。

## 检索实验

准备一组包含同名实体、跨文档指代和时间版本的资料。对比：

- 纯 embedding；
- embedding + BM25；
- contextualized chunk + embedding + BM25；
- 上一组再加 reranking。

以固定问题集衡量 Recall@k 和最终带来源答案的正确率。若资料很小，也增加“直接加载全部资料”的基线，避免无必要地引入 RAG。

## 故障注入

- 用户先给出偏好，后续明确纠正；
- 两个来源对同一事实冲突；
- 一条高频使用的旧笔记已经过期；
- consolidation 错误合并两个同名实体；
- 检索命中记忆，但原始来源已被撤销。

## 验收

- 新 Session 能恢复关键约束和未完成任务，但不会加载全部历史；
- 用户纠正后，旧记忆不再作为当前事实返回；
- 每个答案中的记忆都能追到原始 session event 或外部来源；
- dreaming 发现错误时产生修订记录，不改写原始证据；
- 检索对照报告同时给出召回和最终答案指标；
- 删除请求能定位并处理派生笔记、索引和缓存中的对应信息。

## 安全边界

Memory 可能包含个人信息和被注入的恶意指令。把检索内容当作不可信数据；写入、自动加载、保留期限和删除都应有独立策略。
