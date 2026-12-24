# 变更记录

## [Unreleased]

### 新增

- “特色”成为与“项目目的”并列的项目级保留区，存于 `areas.特色.brief`：只记录用户明确认可、换实现也不想失去的做法或体验，不从代码、测试或旧模型判断反推，不转成源码片段检查。
- `bvc 特色` 在轻量与标准模式下都返回完整原文，`--after` 不回显；没有该区时只提示尚未记录你认可的条目，不提示按现有代码推断。
- `.bvc.json` 新增可选顶层 `maintenance` 列表，记录 GitHub/npm 维护位置的类型、标识、最近核实状态与核对日期；`bvc 维护记录` 完整读取，默认 `bvc` 只提示记录数量。旧 `.bvc.json` 无需迁移，已有同名「维护记录」普通局部且未设顶层记录时仍读该局部；损坏记录沿用降级。
- 新增维护者辅助脚本 `scripts/maintenance_check.py`：只读 `.bvc.json`，联网核对记录的 GitHub 分支/提交/标签/Actions 与 npm 最新版/`gitHead`/tarball，不写回配置、不保存凭据。
- 新增发布与外部维护手册 `RELEASING.md`，并在技能入口、本项目 `.bvc.json` 与说明文档中记录 BVC 的 GitHub 源码仓库、npm 包和社区市场 fork 的实际状态。
- 新增“特色”与维护记录自动用例，Python 自动测试从 10 组增至 12 组；Node 测试保持 4 组。

## [0.1.0] - 2026-12-21

首个公开预览版。

### 包含

- Codex 与 DSH 共用的 Better Vibe Coding 技能入口、通用维护约定和 Python 标准库脚本 `bvc.py`。
- 局部约定、片段线索、`--after` 改后复核、`--note` 决定记录、轻量/标准/关闭模式与 `.bvc.json` 交接信息。
- 10 组自动测试，覆盖隔离项目走查、全文展示、日志截断、路径规范化、目录链接入口、模式切换、降级行为和并发决定记录。
- 修复通过目录链接进入项目时路径检查被误判、并发 `--note` 丢失或损坏记录、`muted` 类别含首尾空白仍生效，以及省略局部名的 `--note`、`--after` 参数处理问题。
- 明确尚无契约时决定只留在对话中；区分历史“添加名字”本地走查与当前“保存笔记”自动测试。
- CI 的 Python 3.9 任务使用 `ubuntu-24.04`，因为 `actions/python-versions` 尚无 Ubuntu 26.04 的 3.9 构建。
- README 按首次使用者的阅读顺序重写；工作原理与详细行为、验证记录与已知边界分别放在 `docs/how-it-works.md` 和 `docs/validation.md`。
- README 补充反馈渠道和维护者信息，CONTRIBUTING 补充问题报告与改动说明，SECURITY 增加受支持版本表。
- README 恢复项目目的全文，并补充“项目目的由你定义”及保留用户在意的工作方式。
- 仓库根目录新增 DSH 插件包：`package.json` 声明 `dsh.bundle.patch`，`cordis.patch.yml` 挂载 `lib/index.js`，通过 `ctx.skills.registerProvider` 注册随包的 `better-vibe-coding` 技能；补充中英文展示元数据、SVG 图标和 4 组 Node 单元测试。
- 停用说明区分手动技能副本与已安装的 DSH 插件包：前者移出发现目录，后者在插件页禁用或移除。

在 1.0 之前，技能说明、配置字段和输出可能随真实使用调整。
