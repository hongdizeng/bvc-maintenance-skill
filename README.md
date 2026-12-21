# Better Vibe Coding

**让 AI 修改已有项目时，先看清会牵动哪里，再动手。**

项目状态：v0.1.0 预览版。为 Codex 和 DeepSeek Harness（DSH）设计。配置和行为可能继续调整，验证范围见下文。

## 它解决什么问题

AI 生成的项目常常“能跑，但不敢改”：一个函数同时负责校验、保存和提示，改一处就可能影响别处。Better Vibe Coding（简称 BVC）是一个轻量技能。它会在动手前找出当前操作经过的代码路径，把真正要保留的行为按一个个具体操作（下文称“局部”）记成几条简短约定；改完后再提示哪些边界可能被碰到。

它不替你重构整个项目，也不要求先补文档或通过检查才能提交。没有 `.bvc.json` 也可以直接开始，检查只提供线索，不阻塞编码。

## 安装

技能目录是 [.agents/skills/better-vibe-coding](.agents/skills/better-vibe-coding/)。运行时只需要 Python 3.9+ 标准库，不用安装 Python 包。

### DeepSeek Harness（DSH）

把技能目录复制到 `~/.dsh/skills/better-vibe-coding`，所有项目可用；也可以放到目标项目根目录的 `.dsh/skills/` 或 `.agents/skills/` 下。Windows 的用户目录是 `%USERPROFILE%\.dsh\skills\better-vibe-coding`。

在 DSH 的新对话里用 `/better-vibe-coding` 显式唤起。

### Codex

用 Codex 打开本仓库，或把技能目录复制到目标项目的 `.agents/skills/` 下。若 Codex 没有发现技能，重启 Codex。详见 [Codex 本地技能说明](https://developers.openai.com/codex/skills/)。

## 第一次使用

打开要维护的项目，在新对话中说明这次要保住的结果。例如：

> `$better-vibe-coding` 只接手添加名字。空格也能加人，帮我修好，名字里的空格要保留。记住这条路径，下次接着用。

在 DSH 里把开头的 `$better-vibe-coding` 换成 `/better-vibe-coding`。以后回来继续说“接着上次的工作继续”即可。

维护时，助手会先讲清当前操作经过哪里、哪些行为不能丢，再修改代码。改完只提示有实际后果的偏离。你也可以先只问“这个需求值得做吗”或“下一步该做什么”；只咨询时不写文件。

## 它会留下什么

技能在目标项目根目录使用两个文件：

- `.bvc.json`：项目目的、局部约定、用于复核的源码字面片段，以及可选的交接信息。是否提交到版本控制由项目决定。
- `.bvc-log.jsonl`：已有 `.bvc.json` 时，只在记录跳过、忽略、接受等决定时追加，包含时间和简短说明；尚无契约时，临时决定只留在对话中。本仓库默认在 `.gitignore` 中排除日志。

`.bvc.json` 和日志可能包含项目目的、约束或决定；公开项目前先检查是否有不宜公开的内容。技能脚本不联网，也不设置常驻服务、启动脚本或提交钩子。

## 常用说法

| 你可以说 | 会发生什么 |
| --- | --- |
| 轻量 / 标准 | 普通局部取前 3 条或 10 条约定；单独读取「项目目的」时两种模式都返回全文 |
| 继续 / 接受并同步 | 默认继续并保留分歧；只有明确接受，才把偏离写成新约定 |
| 忽略一次 / 这次跳过 | 只略过本次提示 / 跳过整次维护，仅留记录 |
| 关闭依赖提示 / 恢复依赖提示 | 在当前项目静音或恢复这一类提示；功能错误照常处理 |
| 关闭维护 / 重新启用 | 在当前项目停用或恢复维护；关闭后用技能名显式唤起，再说“重新启用” |

选项可以忽略，没有回复时不会卡住编码。完整规则和完全停用方法见[工作原理与详细行为](docs/how-it-works.md)。

## 验证与限制

- 2026-12-21 在 Windows 上用 Python 3.9.25、3.11.18、3.12.10、3.13.5 与 3.15.2 运行[自动测试](test_walkthrough.py)，10 组全部通过。
- 自动测试用预设编辑和选择重放流程，直接运行脚本与示例业务代码，不调用模型。它验证脚本行为，不代表模型级、宿主级或长期效果已经验证。
- [GitHub Actions 工作流](.github/workflows/tests.yml)的六个组合已在 2026-12-21 全部通过：Ubuntu（3.9 用 ubuntu-24.04，3.11 和 3.15 用 ubuntu-latest）与 Windows 的 Python 3.9、3.11、3.15。Codex 和 DSH 的宿主级效果尚未独立验证，其他代理宿主未测试。
- 脚本只检查字面片段，可能命中注释，也可能漏掉改名和行为变化；它不验证程序语义。更多证据和边界见[验证记录](docs/validation.md)。

## 名称与兼容

日常简称是 BVC。技能标识 `better-vibe-coding`、脚本名 `bvc.py` 和项目数据名 `.bvc.json`、`.bvc-log.jsonl` 保持不变。调整 GitHub 仓库名或地址不需要改它们；确需改技能名或数据名时，应同时提供兼容迁移。

## 反馈、贡献与维护

遇到使用问题或有改进建议，请在本仓库的 Issues 页反馈，并附上宿主（Codex 或 DSH）、Python 版本和最小复现。提交代码或文档前先看 [CONTRIBUTING.md](CONTRIBUTING.md)；安全问题不要公开，按 [SECURITY.md](SECURITY.md) 报告。

本项目由 [LICENSE](LICENSE) 中署名的作者维护，版本变化见 [CHANGELOG.md](CHANGELOG.md)。

## 许可证

本项目采用 [MIT 许可证](LICENSE)。
