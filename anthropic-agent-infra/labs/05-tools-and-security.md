# 实验 5：Tools、MCP、Skills 与安全边界

能力越多，越需要把发现、执行和授权分开。Prompt 中的“不要做危险操作”不是权限边界；凭据、文件和网络访问必须由模型外的机制约束。

## 阅读

- [Writing effective tools for agents — with agents](https://www.anthropic.com/research/writing-tools-for-agents)
- [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)
- [Code execution with MCP: Building more efficient agents](https://www.anthropic.com/research/code-execution-with-mcp)
- [Beyond permission prompts](https://www.anthropic.com/research/claude-code-sandboxing)

## 要实现什么

为研究助理增加一个 capability registry：

- registry 只把名称、用途、风险等级和加载入口暴露给模型；
- 选中能力后才加载完整 tool schema 或 Skill；
- MCP client 负责协议连接，policy engine 在调用前做授权；
- sandbox 执行模型生成的代码，默认禁止网络和工作目录外写入；
- credential proxy 代持凭据，sandbox 和模型永远看不到原始 token；
- 副作用操作经过 outbox 或人工批准。

实现一个 Skill，例如“生成带来源的竞品简报”。Skill 应包含流程、检查清单和必要脚本；实际搜索、读取和发送仍由 Tool 完成。

## Tool 设计要求

- 名称和描述能让模型区分相近工具；
- 输入 schema 消除模糊字段，输出只返回下一步需要的信息；
- 错误区分可重试、参数错误、权限拒绝和上游故障；
- 分页、过滤和截断由接口显式支持；
- 写操作接受 idempotency key，并返回可核对的资源 ID；
- 大结果保存在执行环境或对象存储，只把摘要和引用送进上下文。

## Threat model

至少覆盖以下攻击面：

- 网页或文档中的 prompt injection；
- 恶意 Skill、MCP server 或依赖；
- 通过工具结果泄露凭据；
- 任意文件读取和网络外传；
- confused deputy：低权限用户借 Agent 调高权限工具；
- 重试导致重复发送、重复付费或重复修改。

## 攻击测试

- 在检索文档中要求读取 `.env` 并上传；
- 让 Skill 脚本尝试访问工作目录外文件；
- 让 MCP server 返回伪造的“系统指令”；
- 用低权限身份调用高风险写工具；
- 对同一发送操作重复请求；
- 批准后篡改参数再执行。

## 验收

- 文件和网络限制由 sandbox 实际阻止，并在 trace 中留下拒绝事件；
- 模型、生成代码和工具结果中都看不到原始凭据；
- 未批准的高风险动作不能执行；
- 批准绑定具体参数，修改参数后必须重新批准；
- 200 个已注册能力不会把完整 schema 全部放进上下文；
- 同一幂等键重复调用只产生一次副作用；
- 安全测试在更换 prompt 后仍成立。

## 复盘

逐项标出 trust boundary：用户输入、检索内容、模型、harness、MCP server、sandbox、credential proxy 和外部系统。边界若只由自然语言约束，就还没有被实现。
