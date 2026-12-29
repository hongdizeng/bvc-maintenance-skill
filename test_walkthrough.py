"""Run with python -X utf8 test_walkthrough.py. Each project is disposable."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HELPER = Path(__file__).resolve().parent / ".agents/skills/better-vibe-coding/scripts/bvc.py"
FORM = """import notes

def click(text):
    print("save clicked")
    if not text.strip():
        return "内容为空"
    key = notes.save(text)
    return f"已保存 #{key}"
"""
NOTES = """_rows = {8: "老笔记"}

def save(text):
    key = max(_rows, default=0) + 1
    _rows[key] = text
    return key
"""


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="bvc-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.form = self.root / "form.py"
        self.store = self.root / "notes.py"
        self.config = self.root / ".bvc.json"
        self.log = self.root / ".bvc-log.jsonl"
        self.form.write_text(FORM, encoding="utf-8")
        self.store.write_text(NOTES, encoding="utf-8")
        self.area = {
            "brief": ["现状 · form.click 校验、记日志和展示 → notes.save 写入",
                      "边界 · 表单只调用公开接口，不读笔记库内部数据",
                      "输入输出 · 非空文本 → 编号，空白不写入"],
            "checks": [
                {"kind": "依赖", "file": "form.py", "avoid": "notes._rows",
                 "why": "表单直接读笔记库内部数据，换存储时也要改界面"},
                {"kind": "接口", "file": "notes.py", "keep": "def save(text)",
                 "why": "旧调用方仍依赖单参数保存"}]}
        self.data = {"areas": {"保存": self.area, "导出": {"brief": ["导出隐私内容"]}}}

    def write(self, **changes):
        self.data.update(changes)
        self.config.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")

    def python(self, *args):
        return subprocess.run([sys.executable, "-B", "-X", "utf8", *args],
                              cwd=self.root, stdout=subprocess.PIPE, encoding="utf-8",
                              check=True).stdout

    def bvc(self, *args):
        return self.python("-I", str(HELPER), *args)

    def bvc_from(self, cwd, *args):
        return subprocess.run([sys.executable, "-B", "-X", "utf8", "-I", str(HELPER), *args],
                              cwd=cwd, stdout=subprocess.PIPE, encoding="utf-8",
                              check=True).stdout

    def test_walkthrough(self):
        # 现有表单混合日志、校验和展示。先运行，再只记录保存路径。
        self.python("-c", "import form; assert form.click('书') == '已保存 #9'")
        self.assertFalse(self.config.exists())
        self.write()
        before = self.bvc("保存")
        print("\n改前\n" + before, end="")
        self.assertNotIn("导出隐私内容", before)
        self.assertNotIn("form.py:", before)

        # 需求“保存成功顺便显示当前总数”。编号有空洞，不能拿它当总数。
        edit = FORM.replace('#{key}', '#{key}，共 {len(notes._rows)} 条')
        self.form.write_text(edit, encoding="utf-8")
        run = ("import form; assert form.click(' ') == '内容为空'; "
               "assert form.click('书') == '已保存 #9，共 2 条'")
        self.python("-c", run)
        warning = self.bvc("保存", "--after")
        print("功能验证通过，改后检查\n" + warning, end="")
        self.assertIn("form.py:8", warning)
        self.assertIn("需核对 1 条", warning)
        self.assertNotIn("输入输出", warning)

        # 模拟一次用户选择。下次检查仍能看见分歧。
        original = self.config.read_bytes()
        self.bvc("保存", "--note", "忽略一次 依赖 form.py")
        event = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertEqual(event["area"], "保存")
        self.assertEqual(event["decision"], "忽略一次 依赖 form.py")
        self.assertEqual(self.config.read_bytes(), original)
        self.assertEqual(self.bvc("保存", "--after"), warning)
        print("模拟选择", event["decision"], "→ 已留痕，原契约不变")

        # 后续明确要求改走公开接口。保留原校验、日志和其他局部。
        self.store.write_text(NOTES + "\ndef count():\n    return len(_rows)\n", encoding="utf-8")
        self.form.write_text(edit.replace("len(notes._rows)", "notes.count()"), encoding="utf-8")
        self.area["brief"][2] = "输入输出 · 保存后用 notes.count() 显示总数，空白不写入"
        self.write()
        self.python("-c", run)
        self.assertNotIn("notes._rows", self.bvc("保存", "--after"))
        self.assertIn("notes.count()", self.bvc("保存"))
        self.assertIn("导出隐私内容", self.bvc("导出"))
        print("后续改用 notes.count()，功能验证通过，依赖提示消失")

    def test_project_purpose_preserves_all_user_text(self):
        facts = ["跨会话保留  原始依据。\n" + "长段落" * 60 + "不得遗失的条件"]
        facts += [f"条件 {i}" for i in range(12)]
        self.data["areas"]["项目目的"] = {"brief": facts}
        for mode in ("light", "standard"):
            self.write(mode=mode)
            result = self.bvc("项目目的")
            self.assertEqual(result.split("\n", 1)[1], "\n".join(facts) + "\n")
            self.assertNotIn(facts[0], self.bvc("保存"))
            self.assertNotIn(facts[0], self.bvc("项目目的", "--after"))
        self.write(mode="off")
        self.assertEqual("", self.bvc("项目目的"))

    def test_qualities_preserve_full_user_text(self):
        qualities = [
            "即使有自动保存，也要让我能手动选择保存位置。",
            "原文保留  这一条\n  " + "限定条件" * 30 + "不得遗失",
        ] + [f"特色条目 {i}" for i in range(12)]
        self.data["areas"]["特色"] = {"brief": qualities}
        for mode in ("light", "standard"):
            self.write(mode=mode)
            result = self.bvc("特色")
            self.assertEqual(result.split("\n", 1)[1], "\n".join(qualities) + "\n")
            self.assertIn("特色", self.bvc())
            self.assertNotIn(qualities[0], self.bvc("保存"))
            self.assertNotIn(qualities[0], self.bvc("特色", "--after"))
        self.write(mode="off")
        self.assertEqual("", self.bvc("特色"))

        self.data["areas"]["产品特色"] = self.data["areas"].pop("特色")
        for mode in ("light", "standard"):
            self.write(mode=mode)
            self.assertEqual(self.bvc("特色").split("\n", 1)[1], "\n".join(qualities) + "\n")
            self.assertNotIn(qualities[0], self.bvc("特色", "--after"))
        self.data["areas"]["特色"] = {"brief": ["新版约定"]}
        self.write(mode="light")
        self.assertIn("新版约定", self.bvc("特色"))
        self.assertNotIn(qualities[0], self.bvc("特色"))
        self.assertIn(qualities[-1], self.bvc("产品特色"))
        del self.data["areas"]["产品特色"], self.data["areas"]["特色"]
        self.write(mode="light")
        missing = self.bvc("特色")
        self.assertIn("尚未记录你认可的特色，不推测。", missing)
        self.assertNotIn("按现有代码判断", missing)

    def test_maintenance_records_show_repos_and_state(self):
        github_status = "main 与 v1.0.0 同在 abc1234；Actions success。"
        npm_status = "latest 1.0.0；gitHead abc1234。"
        self.data["maintenance"] = [
            {"kind": "GitHub", "name": "源码仓库", "target": "owner/repo",
             "url": "https://github.com/owner/repo", "branch": "main",
             "status": github_status, "checked": "2026-12-24"},
            {"kind": "npm", "name": "npm 包", "target": "@scope/demo",
             "registry": "https://registry.npmjs.org/", "status": npm_status,
             "checked": "2026-12-24"},
        ]
        outputs = {}
        for mode in ("light", "standard"):
            self.write(mode=mode)
            self.assertIn("维护记录 2 处 · 用 bvc 维护记录 查看", self.bvc())
            report = self.bvc("维护记录")
            outputs[mode] = report
            self.assertIn("github · 源码仓库 · owner/repo · 核对 2026-12-24", report)
            self.assertIn("分支 main", report)
            self.assertIn(github_status, report)
            self.assertIn("npm · npm 包 · @scope/demo @ https://registry.npmjs.org/ · 核对 2026-12-24", report)
            self.assertIn(npm_status, report)
            self.assertNotIn(github_status, self.bvc("保存"))
        self.assertEqual(outputs["light"], outputs["standard"])

        self.write(mode="off")
        self.assertEqual("", self.bvc("维护记录"))
        del self.data["maintenance"]
        self.write(mode="light")
        missing = self.bvc("维护记录")
        self.assertIn("尚未记录 GitHub 或 npm 维护位置。", missing)
        self.assertNotIn("维护记录", self.bvc())

        self.data["areas"]["维护记录"] = {"brief": ["旧契约同名的普通局部"]}
        self.write(mode="light")
        legacy = self.bvc("维护记录")
        self.assertIn("旧契约同名的普通局部", legacy)
        self.assertNotIn("尚未记录 GitHub", legacy)
        del self.data["areas"]["维护记录"]

        valid = {"kind": "github", "name": "源码仓库", "target": "owner/repo",
                 "status": "main @ abc1234", "checked": "2026-12-24"}
        self.data["handoff"] = "继续检查保存"
        for change in ({"kind": "gitlab"}, {"checked": "2026-13-40"}, {"target": ""}):
            broken = dict(valid, **change)
            self.data["maintenance"] = [broken]
            self.write(mode="light")
            self.assertIn("配置、文件或记录不可用", self.bvc("维护记录"))
            overview = self.bvc()
            self.assertIn("继续检查保存", overview)
            self.assertIn("可用局部 保存", overview)
            self.assertNotIn("不可用", overview)

    def test_long_brief_and_reason_are_not_truncated(self):
        long_line = "边界 · " + "前置说明" * 40 + "关键验收条件：失败时保留原文件"
        self.area["brief"] = [long_line, "第二条", "第三条", "第四条"]
        self.write(mode="light")
        found = self.bvc("保存")
        lines = found.splitlines()
        self.assertEqual(lines[1], " ".join(long_line.split()))
        self.assertIn("关键验收条件：失败时保留原文件", found)
        self.assertNotIn("已截断", found)
        self.assertIn("其余约定已折叠", found)

        long_reason = "原因 · " + "调用方仍按公开接口使用" * 20 + "尾部依据不能丢"
        self.area["checks"][0]["avoid"] = "notes.save"
        self.area["checks"][0]["why"] = long_reason
        self.write()
        warning = self.bvc("保存", "--after")
        self.assertIn(" ".join(long_reason.split()), warning)
        self.assertIn("尾部依据不能丢", warning)
        self.assertNotIn("已截断", warning)

        self.bvc("保存", "--note", "决定" * 100)
        entry = json.loads(self.log.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(len(entry["decision"]), 160)

    def test_internal_dotdot_path_is_checked(self):
        (self.root / "sub").mkdir()
        self.area["checks"][0]["file"] = "sub/../form.py"
        self.area["checks"][0]["avoid"] = "notes.save"
        self.write()
        warning = self.bvc("保存", "--after")
        self.assertIn("sub/../form.py:", warning)
        self.assertIn("出现 notes.save", warning)
        self.assertIn("需核对 1 条", warning)

    def test_cwd_via_directory_link(self):
        self.write()
        link = self.root.with_name(self.root.name + "-link")
        if os.name == "nt":
            created = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(self.root)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if created:
                self.addCleanup(lambda: os.rmdir(link) if link.exists() else None)
        else:
            try:
                link.symlink_to(self.root, target_is_directory=True)
                created = True
            except OSError:
                created = False
            if created:
                self.addCleanup(lambda: link.unlink(missing_ok=True))
        if not created:
            self.skipTest("当前环境不能创建目录链接")

        found = self.bvc_from(link, "保存")
        self.assertNotIn("未查", found)
        self.assertIn("输入输出", found)

        changed = self.config.stat().st_mtime + 10
        newer = self.root / "NEWER.md"
        newer.write_text("新的内容", encoding="utf-8")
        os.utime(newer, (changed, changed))
        self.assertIn("NEWER.md", self.bvc_from(link))

    def test_modes_and_reversible_mute(self):
        self.area["brief"].append("第四条证据")
        self.store.write_text(NOTES.replace("save(text)", "save(a, b)"), encoding="utf-8")
        self.write()
        self.assertNotIn("第四条证据", self.bvc("保存"))
        self.assertIn("def save(text)", self.bvc("保存", "--after"))
        self.write(mode="standard", muted=["  接口  ", "接口"])
        self.assertIn("已关闭类别 接口\n", self.bvc("保存"))
        self.assertIn("第四条证据", self.bvc("保存"))
        self.assertNotIn("def save(text)", self.bvc("保存", "--after"))
        self.write(muted=[])
        self.assertIn("def save(text)", self.bvc("保存", "--after"))
        self.bvc("--note", "跳过本次")
        entry = json.loads(self.log.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(entry["area"], "本次")
        self.assertEqual(entry["decision"], "跳过本次")
        failed = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-I", str(HELPER), "--after"],
            cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("--after 需要局部名", failed.stderr)
        for area in ("", "   "):
            failed = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", "-I", str(HELPER), "--after", area],
                cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("--after 需要局部名", failed.stderr)

    def test_concurrent_notes(self):
        self.write()
        count = 60
        processes = [
            subprocess.Popen(
                [sys.executable, "-B", "-X", "utf8", "-I", str(HELPER), "保存",
                 "--note", f"并发决定 {index} " + "x" * (index * 3)],
                cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            for index in range(count)
        ]
        outputs = []
        try:
            for process in processes:
                outputs.append(process.communicate(timeout=90))
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.communicate()
        for process, (out, err) in zip(processes, outputs):
            self.assertEqual(process.returncode, 0, err.decode("utf-8", "replace"))
            self.assertEqual(out.decode("utf-8").strip(), "已记录")
        lines = self.log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), count)
        decisions = [json.loads(line)["decision"] for line in lines]
        self.assertEqual(len(set(decisions)), count)

    def test_folded_context(self):
        facts = ["用户要求", "当前边界", "操作路径"] + [f"旧样例 {i}" for i in range(120)]
        facts.append("保存原件  UI\n独立副本")
        self.area["brief"] = facts
        self.data["areas"]["产品特色"] = {"brief": facts[:4]}
        self.data["areas"]["项目目的"] = {"brief": ["用户要求不能被拆开"]}
        self.data["areas"]["导出"] = {"brief": ["独立副本要能打开"]}
        self.write(mode="light", handoff="待确认采用。旧版见项目记录。", extra={"保留": 1})
        original = self.config.read_bytes()
        summary = self.bvc("保存")
        self.assertIn("当前边界", summary)
        self.assertNotIn("旧样例", summary)
        self.assertIn("--find", summary)
        found = self.bvc("保存", "--find", "ui 独立")
        self.assertIn("第 124 条 " + facts[-1], found)
        self.assertNotIn("待确认", found)
        across = self.bvc("--find", "独立副本")
        self.assertIn("「保存」brief 第 124 条 " + facts[-1], across)
        self.assertIn("「导出」brief 第 1 条 独立副本要能打开", across)
        self.assertNotIn("待确认", across)
        self.assertNotIn("导出", self.bvc("保存", "--find", "独立副本"))
        self.assertEqual(1, self.bvc("--find", "用户要求").count("用户要求"))
        self.assertIn("共 120 条匹配，已显示前 3 条", self.bvc("--find", "旧样例"))
        self.assertIn("无字面匹配", self.bvc("保存", "--find", "导出隐私"))
        self.assertIn("共 120 条匹配，已显示前 3 条", self.bvc("保存", "--find", "旧样例"))
        self.assertIn("\n".join(facts), self.bvc("保存", "--full"))
        self.assertIn("旧样例 0", self.bvc("特色", "--find", "用户"))
        self.assertEqual(original, self.config.read_bytes())
        self.write(mode="standard")
        self.assertIn("已显示前 10 条", self.bvc("保存", "--find", "旧样例"))
        self.write(mode="off")
        self.assertEqual("", self.bvc("--find", "旧样例"))
        self.assertEqual("", self.bvc("保存", "--find", "旧样例"))
        self.assertEqual("", self.bvc("保存", "--full"))

    def test_find_across_areas(self):
        self.area["brief"] = ["原稿"] * 4
        self.data["areas"].update({
            "预览": {"brief": ["原稿仅供参考"]},
            "原稿版本": {"brief": ["原稿已采用", "原稿后续有修改"]},
            "旧档案": {"brief": ["无需自动展开"]},
            "项目目的": {"brief": ["确认后的原文"]},
        })
        self.write(mode="light")
        result = self.bvc("--find", "原稿")
        self.assertIn("「保存」4 条", result)
        self.assertIn("「预览」1 条", result)
        self.assertIn("「原稿版本」2 条", result)
        self.assertEqual(result.count("brief 第"), 3)
        self.assertLess(result.index("原稿已采用"), result.index("「保存」brief"))
        self.assertIn("原稿仅供参考", result)
        self.assertNotIn("原稿后续有修改", result)
        title = self.bvc("--find", "旧档案")
        self.assertIn("旧档案", title)
        self.assertNotIn("无字面匹配", title)
        self.assertNotIn("无需自动展开", title)
        self.assertIn("无字面匹配", self.bvc("旧档案", "--find", "旧档案"))
        self.assertIn("无字面匹配", self.bvc("--find", "项目目的"))
        self.write(mode="standard")
        self.assertEqual(self.bvc("--find", "原稿").count("brief 第"), 7)

    def test_find_skips_damaged_records(self):
        self.data["areas"] = {
            "旧稿": None,
            "旧说明": {"brief": "格式异常"},
            "评审": {"brief": ["草稿待核", None, " ", "草稿已采用"]},
            "当前工程": {"brief": ["保留草稿中的动作"]},
        }
        self.write()
        original = self.config.read_bytes()
        result = self.bvc("--find", "草稿")
        self.assertIn("「评审」brief 第 4 条 草稿已采用", result)
        self.assertIn("「当前工程」brief 第 1 条 保留草稿中的动作", result)
        self.assertIn("已跳过 4 处", result)
        self.assertIn("结果可能不全", self.bvc("--find", "查无此词"))
        self.assertIn("草稿已采用", self.bvc("评审", "--find", "草稿"))
        self.assertIn("已跳过 1 处", self.bvc("旧稿", "--find", "草稿"))
        self.assertEqual(original, self.config.read_bytes())
        self.assertFalse(self.log.exists())

    def test_resume(self):
        # Each call starts a fresh interpreter without any conversation history.
        work = "已验证保存，仍需核对断线重试。"
        self.write(handoff=work)
        original = self.config.read_bytes()
        self.assertIn(work, self.bvc())
        changed = self.config.stat().st_mtime + 10
        decision = self.root / "DECISIONS-PRESENT.md"
        decision.write_text("新的工作方向", encoding="utf-8")
        for file in (decision, self.form):
            os.utime(file, (changed, changed))
        resume = self.bvc()
        self.assertIn(decision.name, resume)
        self.assertIn(self.form.name, resume)
        self.assertIn(work, resume)
        self.assertNotIn(decision.name, self.bvc("保存"))
        self.assertNotIn(work, self.bvc("导出"))
        self.assertEqual(original, self.config.read_bytes())
        self.write(mode="off")
        self.assertEqual("", self.bvc())
        del self.data["handoff"]
        self.write(mode="standard")
        self.assertNotIn(work, self.bvc())
        self.assertIn("保存", self.bvc())

    def test_off(self):
        self.write(mode="off", areas=None)
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        for args in [(), ("保存",), ("保存", "--after"), ("保存", "--note", "跳过")]:
            self.assertEqual("", self.bvc(*args))
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})

    def test_degrade(self):
        self.assertIn("尚无契约", self.bvc())
        self.assertIn("尚无契约", self.bvc("--note", "跳过本次"))
        self.assertFalse(self.config.exists())
        self.assertFalse(self.log.exists())
        self.config.write_text("{", encoding="utf-8")
        self.assertIn("不可用", self.bvc("保存"))
        self.assertEqual("{", self.config.read_text(encoding="utf-8"))
        self.config.write_text('{"mode":"light","areas":"broken"}', encoding="utf-8")
        self.assertIn("不可用", self.bvc("保存", "--note", "跳过本次"))
        self.assertFalse(self.log.exists())
        self.area["checks"][0]["file"] = "../outside.py"
        self.write()
        self.store.unlink()
        out = self.bvc("保存", "--after")
        self.assertIn("未查", out)
        self.assertIn("文件不在原位置", out)
        self.assertIn("需核对 2 条", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
