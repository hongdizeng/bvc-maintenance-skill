# 参与贡献

欢迎报告问题、提出改进或修正文档。提交前请先说明要解决的具体使用问题，避免只为增加流程或功能而扩大范围。

## 报告问题和提交改动

- 报告问题时请说明使用的宿主（Codex 或 DSH）、Python 版本、发生问题的对话或步骤、预期与实际结果，最好附最小复现。先查看已有 issue，不要贴凭据、真实项目原文或完整对话。
- 提交改动时说明想保住什么行为、影响哪些调用或文件，以及实际做过的验证。较大的改动可先开 issue 对齐范围，再提交聚焦的 Pull Request。安全问题不要公开，按 [SECURITY.md](SECURITY.md) 报告。
- 参与讨论和评审时对事不对人，说明依据和不确定性，尊重不同的使用背景。维护者可能关闭暂不符合当前范围或无法复现的问题。

## 本地验证

运行技能脚本和 Python 测试需要 Python 3.9 或更高版本；运行 DSH 插件包测试需要 Node.js。在仓库根目录运行：

```powershell
python -X utf8 test_walkthrough.py
node --test test_dsh_bundle.mjs
```

Python 测试只依赖标准库，会在系统临时目录创建并清理示例项目。它直接运行脚本和业务代码，用预设编辑与选择重放交互，不调用模型。Node 测试使用内置测试运行器，验证 bundle manifest、Host 注册和随包技能读取。GitHub Actions 工作流配置在 Ubuntu 和 Windows 上运行 Python 3.9、3.11、3.15；Node 测试目前在本地运行。改动文档或技能说明时，请注明哪些结论已实际运行验证，哪些只是推断或未验证。

维护者在发布或外部同步前先读 [RELEASING.md](RELEASING.md)；可用 `python -X utf8 scripts/maintenance_check.py` 对照 `.bvc.json` 的维护记录与公开 GitHub/npm 状态。该辅助脚本只在仓库中，不随 npm 包发布，也不写回配置或保存凭据。

## 修改范围

- 技能行为以 `SKILL.md`、`references/core.md` 和 `scripts/bvc.py` 为准；用户项目里的业务代码不应为了接入技能而改变。
- 保持低打扰与可关闭：脚本故障、配置损坏或无 Python 时，应保留原文件并允许回到普通编码。
- 不提交凭据、真实用户的项目原文或其他敏感记录。`.bvc-log.jsonl` 默认只保留在本地。
- `better-vibe-coding`（简称 BVC）、`bvc.py`、`.bvc.json`、`.bvc-log.jsonl` 是现有安装和项目数据的入口。调整 GitHub 仓库名或地址不用改它们；若确需改技能标识或数据格式，请在变更中提供兼容迁移并更新测试。

提交前运行测试并让改动保持聚焦。在 Pull Request 中列出实际运行过的命令与结果，以及没有覆盖到的环境或宿主。
