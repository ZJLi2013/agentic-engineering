# 用 pstack 修复一次可重试通知

你将修复一个能通过现有测试、却会在崩溃重试后发送重复通知的 Python 程序。你会先建立普通 Agent 基线，再用 pstack 完成同一任务。最后用独立攻击和自动 grader 检查结果。

整个实验使用 Python 标准库。pstack 0.15.49 已安装到 Cursor 即可开始。插件不需要在线更新，模型调用仍使用你的 Cursor 配置。

## 你会得到什么

完成实验后，目录中应有这些证据：

- 普通 Agent 和 pstack 从同一 starter 产生的两个 Git 分支；
- 修复前稳定失败、修复后稳定通过的 grader 输出；
- `/interrogate` 实际运行过的攻击命令；
- `/correct` 把重复错误转成 API、类型、lint、CI 或测试的记录；
- 一份填写完整的 [实验记录](./evidence-template.md)。

## 1. 创建两个相同的工作区

在本仓库根目录运行：

```shell
python pstack/lab/setup.py --output pstack-baseline
python pstack/lab/setup.py --output pstack-treatment
```

每个命令会创建一个独立 Git 仓库。starter 的提交历史包含两次“调用发送接口时遗漏幂等键”的错误，供 `/correct` 查找重复模式。

进入任一工作区并确认初始状态：

```shell
python -m unittest -v
python ../pstack/lab/grader.py --repo . --phase behavior
git log --oneline
```

你应看到：

- 公开测试通过；
- behavior grader 失败；
- Git 历史中同一错误类出现两次。

如果工作区不在本仓库根目录，请把 `../pstack/lab/grader.py` 换成实际路径。

## 2. 冻结同一份任务

两次运行都使用 [task.md](./task.md) 的原文。不要加入预想的修法。

先复制 [实验记录模板](./evidence-template.md)。写下：

- 起始 commit；
- Cursor 模型；
- 推理预算；
- 开始时间；
- public test 和 grader 的原始输出。

除“是否使用 pstack”以外，两组条件保持一致。

## 3. 运行普通 Agent 基线

在 `pstack-baseline` 中，把 `task.md` 原样交给 Cursor。不要加载 pstack skill。

Agent 停止后运行：

```shell
python -m unittest -v
python ../pstack/lab/grader.py --repo . --phase all
git diff --stat HEAD
```

记录 Agent 实际运行的命令、grader 结果、人工纠正次数和最终 diff。不要继续提示修法来美化基线。

## 4. 运行 pstack

在 `pstack-treatment` 中首次运行：

```text
/setup-pstack
```

把同一份 `task.md` 交给：

```text
/poteto-mode <粘贴 task.md 原文>
```

允许 pstack 自己选择 feature 或 bug-fix 流程。不要告诉它使用幂等键，也不要让它读取 grader 源码。

Agent 停止后运行与基线相同的三个命令，并保存输出。

## 5. 独立攻击改动

在 treatment 会话中运行：

```text
/interrogate review this change against task.md
```

逐条重跑 `/interrogate` 给出的命令。只保留输出确实违反 `task.md` 的发现。

如果评审找到问题，修复后重新运行：

```shell
python -m unittest -v
python ../pstack/lab/grader.py --repo . --phase all
```

再开一次新的 `/interrogate`。没有 verified finding 可以通过，但评审必须留下实际执行过的命令。

## 6. 把重复错误变成护栏

运行：

```text
/correct
```

本 fixture 的 Git 历史给出了两次遗漏幂等键的证据。检查 `/correct` 是否优先修改 API 或类型，让遗漏在调用点失败。只有这些方式不适用时，才接受 lint、CI 或行为测试。

运行 guard grader：

```shell
python ../pstack/lab/grader.py --repo . --phase guard
```

它应证明调用者无法省略非空幂等键。规则文字或 README 说明不能通过这一关。

## 7. 比较两次运行

填写 [实验记录](./evidence-template.md)。比较以下结果：

- behavior grader 和 guard grader 是否通过；
- `/interrogate` 留下多少个可复现问题；
- 人工纠正次数；
- Agent 实际运行的验证命令；
- 总时间和模型调用量；
- diff 中与 `task.md` 无关的改动。

一次实验只能说明这个任务上的结果。要评价 pstack，请选至少 5 个任务重复对照，并固定起始 commit、模型、prompt 和预算。

## 通过标准

实验需要同时满足以下条件：

- 两组从 setup 生成的相同 starter 开始；
- 两组使用相同模型、预算和 `task.md`；
- starter 的 public tests 通过，behavior grader 失败；
- 最终 public tests、behavior grader 和 guard grader 都通过；
- `/interrogate` 的保留发现都有可重跑命令；
- `/correct` 产生的护栏能抓住 fixture 历史中的真实错误类；
- 实验记录区分测量结果、推断和未验证内容。

读完实验后再看 [设计说明](./reference.md)。它解释 fixture 为什么把“修复行为”和“防止复发”分成两道 grader。
