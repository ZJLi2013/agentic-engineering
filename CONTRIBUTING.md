# Contributing

[English](CONTRIBUTING.en.md)

**欢迎推荐值得收录的内容、指出译文或要点的错误。所有改动经 PR 合入 `main`，不直接推 `main`。** 人和 agent 都一样。

## 推荐一条收录

开 Issue 贴链接即可；想自己整理就直接开 PR。一条收录是一个主题目录，里面一个 `README.md`，范例见 [pstack/README.md](pstack/README.md)：

- 标题写这条内容的核心结论，不写原标题。
- 元信息：原链接、作者与来源、发布日期、收录日期、标签。视频的关键时间点单列，原链接去掉 `t=`。
- 精炼要点：用自己的话写，每条一个判断；演讲者自述的数据标明是自述。
- 边界：哪些结论没有独立核实。
- 在根 [README](README.md) 的「主题」下加一行。

## 不收

- 第三方全文、整篇译稿与转写。只收要点、短引用与原链接。`cs146s/` 里已有的译稿按 README 的「侵删」处理。
- `.env`、API key、本地缓存和生成的音频（`.gitignore` 已覆盖）。

## 流程

1. 从最新的 `main` 开分支：`git switch main && git pull --ff-only && git switch -c <type>/<slug>`。
2. 提交只含这次改动的文件。
3. 改了 `tools/`、`llmprovider/`：提交前跑 `python -m pytest tests -q`，退出 0。
4. `git push -u origin <branch>`，`gh pr create`。PR 正文写：改了什么、为什么、证据（命令与结果）、AI 参与（工具、参与程度、你是否审过）。
5. 维护者合并；合并后本地与远端分支都删掉。

## 写法

- commit subject 陈述改完之后为真的状态，用英文，跟 `git log` 已有的写法。
- 文档先写结论，再写依据；不复述原文。

## 许可

提交即同意：代码以 [MIT](LICENSE)、原创文字以 [CC BY 4.0](LICENSE-CONTENT) 发布。
