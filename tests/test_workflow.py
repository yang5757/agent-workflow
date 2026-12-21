import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import build
import workflow as w


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.root = self.folder / "示例 project"
        self.root.mkdir()
        self.entry = self.root / w.ENTRY
        self.skill = self.root / ".agents/skills/dev-mode/SKILL.md"
        self.lock = self.root / w.LOCK

    def call(self, action, *flags):
        with contextlib.redirect_stdout(io.StringIO()):
            return w.main([action, str(self.root), *flags])

    def test_preview_and_check_without_install_do_not_write(self):
        self.assertEqual(self.call("init", "--dry-run"), 0)
        with self.assertRaises(ValueError):
            self.call("check")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_idempotent_and_line_endings(self):
        self.call("init")
        self.assertEqual({p.parent.name for p in self.root.glob(".agents/skills/*/SKILL.md")},
                         {p.parent.name for p in w.BASE.glob("skills/*/SKILL.md")})
        self.skill.write_bytes(self.skill.read_bytes().replace(b"\n", b"\r\n"))
        with patch.object(w, "replace_file", side_effect=AssertionError):
            for action in ("init", "check", "update"):
                self.assertEqual(self.call(action), 0)

    def test_upgrade_preserves_custom_content(self):
        before = b"\xef\xbb\xbf# TEAM\r\nrule\r\n"
        after = b"## custom\r\n"
        self.entry.write_bytes(before)
        self.call("init")
        self.entry.write_bytes(self.entry.read_bytes() + after)
        for p in (".agents/workflow.yaml", ".agents/memory/lessons.md", ".agents/tasks/active.md",
                  ".agents/skills/local/SKILL.md"):
            path = self.root / p
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"owned by project")
        original = snapshot(self.root)
        resources = w.resources()
        resources["VERSION"] = b"2.0.0"
        resources["entry.md"] += b"\nnew entry\n"
        resources["skills/dev-mode/SKILL.md"] += b"\nnew skill\n"
        with patch.object(w, "resources", return_value=resources):
            self.assertEqual(self.call("check"), 1)
            self.call("update", "--dry-run")
            self.assertEqual(snapshot(self.root), original)
            self.call("update")
            self.assertEqual(self.call("check"), 0)
        for rel, data in original.items():
            if data == b"owned by project":
                self.assertEqual((self.root / rel).read_bytes(), data)
        entry = self.entry.read_bytes()
        self.assertTrue(entry.startswith(before) and entry.endswith(after))
        self.assertEqual(entry.count(w.START), 1)
        self.assertIn(b"new entry\r\n", entry)
        self.assertIn(b"new skill", self.skill.read_bytes())
        with self.assertRaises(ValueError):
            self.call("update")

    def test_preexisting_skill_conflicts_before_install(self):
        self.skill.parent.mkdir(parents=True)
        self.skill.write_bytes(b"existing")
        before = snapshot(self.root)
        with self.assertRaises(ValueError):
            self.call("init")
        self.assertEqual(snapshot(self.root), before)

    def test_flat_skill_collision(self):
        path = self.root / ".agents/skills/dev-mode.md"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"existing flat skill")
        with self.assertRaisesRegex(ValueError, "dev-mode.md"):
            self.call("init")
        self.assertFalse(self.entry.exists())

    def test_untouched_code_and_no_git_dependency(self):
        app = self.root / "main.py"
        app.write_bytes(b"print('hello')")
        self.call("init")
        self.assertEqual(app.read_bytes(), b"print('hello')")
        self.assertEqual({p.name for p in self.root.iterdir()}, {"main.py", "AGENTS.md", ".agents"})

    def test_local_changes_block_entire_update(self):
        self.call("init")
        self.skill.write_bytes(b"forked")
        (self.root / ".agents/tasks/active.md").unlink()
        before = snapshot(self.root)
        with self.assertRaisesRegex(ValueError, "dev-mode"):
            self.call("update")
        self.assertEqual(before, snapshot(self.root))

    def test_malformed_or_custom_managed_region(self):
        self.call("init")
        data = self.entry.read_bytes()
        for broken in (data + w.END, data.replace(w.END, b""), data.replace(w.START, w.START + b"x")):
            self.entry.write_bytes(broken)
            with self.assertRaises(ValueError):
                self.call("update")
            self.assertEqual(self.entry.read_bytes(), broken)

    def test_restore_missing_files(self):
        self.call("init")
        before = snapshot(self.root)
        self.skill.unlink()
        (self.root / ".agents/memory/project.md").unlink()
        self.assertEqual(self.call("check"), 1)
        self.call("update")
        self.assertEqual(snapshot(self.root), before)

    def test_no_implicit_delete_from_old_manifest(self):
        self.call("init")
        data = json.loads(self.lock.read_bytes())
        old = ".agents/skills/dev-old/SKILL.md"
        path = self.root / old
        path.parent.mkdir()
        path.write_bytes(b"legacy")
        data["files"][old] = w.digest(b"legacy")
        self.lock.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            self.call("update")
        self.assertEqual(path.read_bytes(), b"legacy")

    def test_invalid_lock_path(self):
        self.call("init")
        data = json.loads(self.lock.read_bytes())
        data["files"][".agents/skills/dev-a/../../../etc"] = "0" * 64
        self.lock.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            self.call("update")

    def test_linked_directory_refused(self):
        other = self.folder / "other"
        other.mkdir()
        link = self.root / ".agents"
        if os.name == "nt":
            # Creating a directory junction requires no developer-mode symlink privilege.
            import _winapi
            _winapi.CreateJunction(str(other), str(link))
        else:
            link.symlink_to(other, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.call("init")
        self.assertEqual(list(other.iterdir()), [])
        self.assertFalse(self.entry.exists())

    def test_failed_write_rolls_back(self):
        self.entry.write_bytes(b"local entry")
        def write(path, old, new):
            if path == self.skill:
                raise OSError("simulated failure")
            return original(path, old, new)
        original = w.replace_file
        before = snapshot(self.root)
        with patch.object(w, "replace_file", side_effect=write):
            with self.assertRaises(OSError):
                self.call("init")
        self.assertEqual(before, snapshot(self.root))

    def test_broken_reference_detected(self):
        resources = w.resources()
        resources.pop("skills/poteto-mode/playbooks/feature.md")
        with patch.object(w, "resources", return_value=resources):
            with self.assertRaisesRegex(ValueError, "feature.md"):
                self.call("init")
        self.assertEqual(snapshot(self.root), {})

    def test_portable_installer_and_default_directory(self):
        archive = self.folder / "installer.pyz"
        build.build(archive)
        for action in ["init", "check", "update"]:
            run = subprocess.run([sys.executable, "-I", archive, action],
                                 cwd=self.root, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(self.call("check"), 0)
        relocated = self.folder / "copy"
        self.root.rename(relocated)
        self.assertEqual(w.plan(relocated, "check")[1], [])


if __name__ == "__main__":
    unittest.main()
