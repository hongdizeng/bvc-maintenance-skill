"""Read a local maintenance slice. Report evidence without gating a build."""
import argparse
import json
import os
import time
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd().resolve()
CONFIG = ROOT / ".bvc.json"
LOG = ROOT / ".bvc-log.jsonl"


NOTE_LIMIT = 160
QUALITIES = "特色"
LEGACY_QUALITIES = "产品特色"
FULL_TEXT_AREAS = {"项目目的", QUALITIES, LEGACY_QUALITIES}
MAINTENANCE = "维护记录"


def compact(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    return " ".join(value.split())


def short(value):
    return compact(value)[:NOTE_LIMIT]


def append_note(entry):
    line = (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8")
    with LOG.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            deadline = time.monotonic() + 10
            while True:
                stream.seek(0)
                try:
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.01)
            try:
                stream.seek(0, os.SEEK_END)
                stream.write(line)
                stream.flush()
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
            try:
                stream.seek(0, os.SEEK_END)
                stream.write(line)
                stream.flush()
            finally:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def clue(rule):
    kind = compact(rule["kind"])
    name = rule["file"]
    key, = rule.keys() & {"keep", "avoid"}
    needle = rule[key]
    if not isinstance(needle, str) or not needle.strip():
        raise ValueError
    label = f"{kind} · {compact(name)}"
    if Path(name).anchor:
        return f"{label} · 未查，需项目内相对路径"
    try:
        path = (ROOT / name).resolve(strict=True)
        if not path.is_relative_to(ROOT):
            return f"{label} · 未查，需项目内相对路径"
        if not path.is_file() or path.stat().st_size > 1_000_000:
            return f"{label} · 未查，限项目内 1 MB 以内的普通文件"
        source = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return f"{label} · 未查，文件不在原位置，请核对路径"
    except (OSError, UnicodeError, RuntimeError):
        return f"{label} · 未查，无法读取 UTF-8 源码"
    pos = source.find(needle)
    if key == "avoid" and pos >= 0:
        line = source.count("\n", 0, pos) + 1
        return f"{label}:{line} · 出现 {compact(needle)}，{compact(rule['why'])}"
    if key == "keep" and pos < 0:
        return f"{label} · 未找到 {compact(needle)}，{compact(rule['why'])}"


def newer_files(areas):
    """Hints for an interrupted task, never a claim about user intent."""
    since = CONFIG.stat().st_mtime_ns
    paths = set(ROOT.glob("*.md"))
    for area in areas.values():
        checks = area.get("checks") if isinstance(area, dict) else None
        if not isinstance(checks, list):
            continue
        for rule in checks[:6]:
            name = rule.get("file") if isinstance(rule, dict) else None
            if isinstance(name, str) and not Path(name).anchor:
                paths.add(ROOT / name)
    recent = []
    for path in paths:
        try:
            if path.resolve(strict=True).is_relative_to(ROOT) and path.is_file():
                modified = path.stat().st_mtime_ns
                if modified > since:
                    recent.append((modified, compact(str(path.relative_to(ROOT)))))
        except (OSError, RuntimeError, ValueError):
            continue
    return [name for _, name in sorted(recent, reverse=True)[:5]]


def maintenance_records(data):
    items = data.get("maintenance", [])
    if not isinstance(items, list):
        raise ValueError
    records = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError
        kind = compact(item.get("kind")).lower()
        if kind not in {"github", "npm"}:
            raise ValueError
        checked = item.get("checked")
        if not isinstance(checked, str):
            raise ValueError
        checked = checked.strip()
        if datetime.strptime(checked, "%Y-%m-%d").strftime("%Y-%m-%d") != checked:
            raise ValueError
        url = item.get("url")
        registry = item.get("registry")
        branch = item.get("branch")
        if url is not None:
            url = compact(url)
        if registry is not None:
            registry = compact(registry)
        if branch is not None:
            branch = compact(branch)
        records.append({
            "kind": kind,
            "name": compact(item.get("name")),
            "target": compact(item.get("target")),
            "status": compact(item.get("status")),
            "checked": checked,
            "url": url,
            "registry": registry,
            "branch": branch,
        })
    return records


def print_maintenance(records):
    if not records:
        print("尚未记录 GitHub 或 npm 维护位置。")
        return
    for record in records:
        location = record["target"]
        if record["registry"]:
            location += f" @ {record['registry']}"
        print(f"{record['kind']} · {record['name']} · {location} · 核对 {record['checked']}")
        if record["url"]:
            print(f"  {record['url']}")
        if record["branch"]:
            print(f"  分支 {record['branch']}")
        print(f"  {record['status']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("area", nargs="?")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--after", action="store_true")
    action.add_argument("--note")
    args = parser.parse_args()

    if args.after and not (args.area and args.area.strip()):
        parser.error("--after 需要局部名")

    if CONFIG.is_symlink():
        raise ValueError
    if not CONFIG.exists():
        print("尚无契约，可从当前操作开始。临时决定留在对话中。")
        return
    data = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    mode = data.get("mode", "light")
    if mode == "off":
        return
    limit = {"light": 3, "standard": 10}[mode]
    areas = data.get("areas", {})
    muted = data.get("muted", [])
    if not isinstance(areas, dict) or not isinstance(muted, list):
        raise ValueError
    muted = list(dict.fromkeys(compact(item) for item in muted))
    if args.note is not None:
        entry = {"time": datetime.now().astimezone().isoformat(timespec="seconds"),
                 "area": short(args.area if args.area and args.area.strip() else "本次"),
                 "decision": short(args.note)}
        if LOG.is_symlink() or (LOG.exists() and (not LOG.is_file() or LOG.stat().st_nlink != 1)):
            raise OSError
        append_note(entry)
        print("已记录")
        return

    if args.area == MAINTENANCE and ("maintenance" in data or MAINTENANCE not in areas):
        print_maintenance(maintenance_records(data))
        return

    if not args.after:
        print(mode, "· 已关闭类别", "、".join(muted) or "无")
    if not args.area:
        newer = newer_files(areas)
        if newer:
            print("以下文件比契约新，进度可能有变，请先核对：", "、".join(newer))
        handoff = data.get("handoff")
        if isinstance(handoff, str) and handoff.strip():
            print("未完工作（请核实现状）", handoff)
        records = data.get("maintenance")
        if isinstance(records, list) and records:
            print(f"维护记录 {len(records)} 处 · 用 bvc 维护记录 查看")
        print("可用局部", "、".join(map(compact, areas)) or "暂无")
        return
    if args.area == QUALITIES and QUALITIES not in areas and LEGACY_QUALITIES in areas:
        args.area = LEGACY_QUALITIES
    if args.area not in areas:
        if args.area == QUALITIES:
            print("尚未记录你认可的特色，不推测。")
            return
        print("没有该局部，按现有代码判断。")
        return
    area = areas[args.area]
    brief, checks = area.get("brief", []), area.get("checks", [])
    if not isinstance(brief, list) or not isinstance(checks, list):
        raise ValueError
    if not args.after:
        # Purpose and valued qualities are user-authored. Preserve full text in either mode.
        full_text = args.area in FULL_TEXT_AREAS
        visible = brief if full_text else brief[:limit]
        for fact in visible:
            if not isinstance(fact, str) or not fact.strip():
                raise ValueError
            print(fact if full_text else compact(fact))
        if len(brief) > len(visible):
            print("其余约定已折叠")
    enabled = [r for r in checks[:6] if compact(r["kind"]) not in muted]
    flagged = 0
    for rule in enabled:
        finding = clue(rule)
        if finding:
            flagged += 1
            print(finding)
    if len(checks) > 6:
        print("只查看前 6 条检查")
    if args.after:
        print(f'{compact(args.area)} · 源码片段 {len(enabled)} 条，需核对 {flagged} 条，'
              f'未启用或超限 {len(checks) - len(enabled)} 条。未验证实际操作。')


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, AttributeError, TypeError, RecursionError):
        print("配置、文件或记录不可用，改用对话和代码核对。")
