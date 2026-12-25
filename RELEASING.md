# 发布与外部维护

面向 BVC 维护者。开始前先读记录，结束后只把实际核对过的结果写回记录；不要把命令历史或密钥写进项目。

## 维护位置与情况

维护位置记录在项目根 `.bvc.json` 的顶层 `maintenance` 列表。它和局部约定分开：局部约定约束代码行为，维护记录说明这个项目对外同步到哪些 GitHub 仓库或 npm 包，以及最近一次核对时各自处于什么状态。`bvc` 不带参数时只提示记录数量和查看入口，全文不会混进普通局部。

```json
{
  "maintenance": [
    {
      "kind": "github",
      "name": "源码仓库",
      "target": "owner/repo",
      "url": "https://github.com/owner/repo",
      "branch": "main",
      "status": "main 与 v1.0.0 同在 abc1234；Actions success。",
      "checked": "2026-12-31"
    },
    {
      "kind": "npm",
      "name": "npm 包",
      "target": "package-name",
      "registry": "https://registry.npmjs.org/",
      "url": "https://www.npmjs.com/package/package-name",
      "status": "latest 1.0.0；gitHead abc1234。",
      "checked": "2026-12-31"
    }
  ]
}
```

- `kind` 只取 `github` 或 `npm`；`name` 是维护者给这处位置起的短名，`target` 是 GitHub 的 `owner/repo` 或 npm 包名。
- `status` 记需要留意的当前情况，例如发布版本、分支/标签和提交、npm 的 `gitHead`、待审核 PR 或失败状态。`checked` 是最后核对日期，格式 `YYYY-MM-DD`；不是发布日期。
- `url`、`branch`、`registry` 可选。`branch` 只对 GitHub 记录生效，默认取仓库的默认分支。fork 和上游索引如果参与维护，也各自记一条，别把「PR 已合并」写成 fork 默认分支已同步。
- 读取：在项目根运行 `python -I -X utf8 "<技能目录>/scripts/bvc.py" 维护记录`。没有记录时只提示尚未记录，不代替你推断仓库或包名。旧项目若已有同名普通局部且未设顶层 `maintenance`，该命令仍读取旧局部；启用顶层记录后，「维护记录」保留给维护入口。
- 核对公开状态：在 BVC 仓库根运行 `python -X utf8 scripts/maintenance_check.py`。它只读取 `.bvc.json` 并查询公开 GitHub/npm 数据，不改文件；需要更高 GitHub API 限额时可用环境变量 `GITHUB_TOKEN` 或 `GH_TOKEN`，不要把 token 写进参数、文档或仓库。输出与 `status` 不一致时，先核实变化，再由维护者或助手同步 `status` 和 `checked`。
- 只在维护者明确给出或认可后新增位置；代码里的 remote、`package.json` 的 `repository` 或模型猜测都只是候选。一次失败的外部操作也不能写成成功。

## 本仓库当前记录

0.2.0 发布前核对的历史基线（2026-12-24）

| 位置 | 标识 | 状态 |
| --- | --- | --- |
| GitHub 源码仓库 | `hongdizeng/bvc-maintenance-skill` | 已发布基线 `0.1.0`：`main` 与 `v0.1.0` 同在 `0eaabf9`，Actions 成功，`dsh-plugin` topic 已设置 |
| npm | `bvc-maintenance-skill` | `latest=0.1.0`，`gitHead=0eaabf9`，tarball 可从公开 registry 重装 |

BVC 已通过 [PR #25909](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin/pull/25909) 收录到 [DSH 社区目录](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin/blob/main/data/plugins/hongdizeng__bvc-maintenance-skill.yml)。日常发版无需保留个人 Fork。仅在条目信息变动时核对上游并按需提交修改。

最新状态以 `.bvc.json` 和 `bvc 维护记录` 读回的记录为准；每次同步后更新记录和核对日期。

## 发布流程

1. 确认版本号与变更记录：更新 `package.json` 的版本和 `CHANGELOG.md`，让功能、测试和说明一起进入候选提交。已发布的版本不能覆盖，修订必须用新版本号。
2. 在仓库根运行自动测试：`python -X utf8 test_walkthrough.py`、`node --test test_dsh_bundle.mjs`，并运行 `bvc 插件自维护 --after` 与 `npm pack --dry-run --json` 核对检查与打包内容。提交后工作树应干净。
3. 发布前先运行 `scripts/maintenance_check.py`，对照 `bvc 维护记录` 确认源码仓库和 npm 包的状态，别在过期认知上直接改远程。
4. 为待发布提交打 annotated tag `vX.Y.Z`。推送 `main` 和该标签后，确认远程 `refs/heads/main` 与 `refs/tags/vX.Y.Z^{}` 指向同一个提交。已存在标签若必须移动，先确认上游没有保护规则或他人提交并记下原标签对象 `<旧对象>`，再用 `git push --force-with-lease=refs/tags/vX.Y.Z:<旧对象> origin refs/tags/vX.Y.Z`；不要用普通推送或无条件强推覆盖别人的工作。
5. 发布 npm。优先配置 npm Trusted Publishing，由受信任的 GitHub Actions 工作流用 OIDC 发布；该关联当前尚未配置。手动发布时才使用临时 npm 凭据，先确认账号的 2FA 策略，不把 token 写进 `.npmrc` 或仓库；发布后读回 registry 的 `latest`、`gitHead` 和 tarball，并在临时目录从公开 registry 安装重验。
6. 确认 GitHub Actions 的对应运行已成功；市场索引只在条目信息变化时更新。市场 PR 是否合并、是否待审核或检查失败，都要按实际状态记录。
7. 把本轮实际完成的版本、提交、标签、npm 状态、待办或风险写入受影响记录的 `status`，并把 `checked` 更新为核对当天。再运行 `bvc 维护记录` 和 `scripts/maintenance_check.py` 读回；没有实际验证的远端变化保持原记录并注明未核。

## 凭据和环境

- 仓库、`.bvc.json`、`RELEASING.md` 和日志都不保存 token、验证码或私钥。GitHub 的持久化优先用 SSH key、Credential Manager 或 `gh auth login`；临时 fine-grained/classic token 只用于一次授权，用完立即在 GitHub 页面删除并确认列表为空。
- 不把本机代理端口写死在凭据或仓库中，它可能随系统代理切换而变化。命令失败时先区分认证、代理和远端状态，别靠重复创建 token 试错。
- 临时凭据文件、备份和脚本用完清理；恢复剪贴板。最终交付不打印任何密钥。

## 回滚与边界

npm 同一版本不可重发；发布有误时弃用问题版本并发布新的修复版本，必要时同步 GitHub 标签与变更记录。GitHub 标签移动属于改写发布引用，只在确认无人依赖旧引用后做并留下实际结果。维护记录不是自动发布授权，也不保证网络、认证或外部服务成功。
