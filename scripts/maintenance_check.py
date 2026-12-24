"""Report live public state for GitHub and npm records in .bvc.json. Read-only."""
import argparse
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


TIMEOUT = 20
USER_AGENT = "bvc-maintenance-check/0.1"


def get_json(url, token=None):
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if "api.github.com" in url:
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
        if token:
            headers["Authorization"] = "Bearer " + token
    with urlopen(Request(url, headers=headers), timeout=TIMEOUT) as response:
        return json.load(response)


def read_records(root):
    config = root / ".bvc.json"
    data = json.loads(config.read_text(encoding="utf-8-sig"))
    records = data.get("maintenance", [])
    if not isinstance(records, list):
        raise ValueError("maintenance 必须是列表")
    if any(not isinstance(record, dict) for record in records):
        raise ValueError("maintenance 的每一项都必须是对象")
    return records


def check_github(record, token=None):
    target = record["target"]
    base = f"https://api.github.com/repos/{target}"
    repo = get_json(base, token)
    branch = record.get("branch") or repo["default_branch"]
    head = get_json(f"{base}/commits/{quote(branch, safe='')}", token)
    commit = head["commit"]
    message = commit["message"].splitlines()[0]
    tags = get_json(f"{base}/tags?per_page=5", token)
    tag_text = "、".join(f"{tag['name']}@{tag['commit']['sha'][:12]}" for tag in tags) or "无"
    lines = [
        f"默认分支 {repo['default_branch']}；跟踪分支 {branch}",
        f"最新提交 {head['sha'][:12]} · {commit['author']['date']} · {message}",
        f"标签 {tag_text}；归档 {repo['archived']}；开放 issue {repo['open_issues_count']}",
    ]
    runs = get_json(f"{base}/actions/runs?branch={quote(branch, safe='')}&per_page=1", token)
    workflow_runs = runs.get("workflow_runs") or []
    if workflow_runs:
        run = workflow_runs[0]
        lines.append(
            f"最近 Actions 运行 {run['id']} · {run['name']} · "
            f"{run['status']}/{run.get('conclusion') or '未结束'} · {run['head_sha'][:12]}")
    else:
        lines.append("最近 Actions 运行 未列出")
    return lines


def check_npm(record):
    target = record["target"]
    registry = (record.get("registry") or "https://registry.npmjs.org/").rstrip("/")
    latest = get_json(f"{registry}/{quote(target, safe='@')}/latest")
    dist = latest.get("dist") or {}
    return [
        f"latest {latest.get('version', '未提供')}；gitHead {latest.get('gitHead', '未提供')}",
        f"tarball {dist.get('tarball', '未提供')}",
        f"shasum {dist.get('shasum', '未提供')}；integrity {dist.get('integrity', '未提供')}",
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="包含 .bvc.json 的项目根目录")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    try:
        records = read_records(root)
    except (OSError, ValueError) as error:
        print(f"无法读取维护记录：{error}")
        return 1
    if not records:
        print("尚未记录 GitHub 或 npm 维护位置。")
        return 0

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    failed = False
    for index, record in enumerate(records):
        if index:
            print()
        name = str(record.get("name", "")).strip()
        kind = str(record.get("kind", "")).strip().lower()
        target = str(record.get("target", "")).strip()
        print(f"{kind or '未知类型'} · {name or '未命名'} · {target or '未记录目标'}")
        print(f"  维护记录：{record.get('status', '未记录')}（核对 {record.get('checked', '未记录')}）")
        try:
            if kind == "github":
                lines = check_github(record, token)
            elif kind == "npm":
                lines = check_npm(record)
            else:
                raise ValueError(f"不支持的 kind：{kind or '空'}")
        except (HTTPError, URLError, OSError, TimeoutError, ValueError, KeyError, TypeError) as error:
            status = getattr(error, "code", None)
            print(f"  当前状态：未查到（{type(error).__name__}" + (f" {status}" if status else "") + "）")
            failed = True
            continue
        for line_number, line in enumerate(lines):
            prefix = "  当前状态：" if line_number == 0 else "            "
            print(prefix + line)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
