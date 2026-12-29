"""Installed layout, compatibility and cross-platform packaging checks."""
from pathlib import Path
import json
import posixpath
import re
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import build
import workflow as w


BASE = ".agents/skills/poteto-mode/"
PLAYS = {
    "investigation", "bug-fix", "feature", "refactoring", "perf-issue",
    "runtime-forensics", "trace-forensics", "prototype", "visual-parity",
    "authoring-a-skill", "eval", "autonomous-run", "session-pickup",
    "pause-safely", "multi-phase-plan", "opening-a-pr",
}


class ControllerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_all_managed_resources_reachable_from_entry(self):
        _, managed, _ = w.payload()

        def reachable(start):
            queue = [start]
            seen = set()
            while queue:
                path = queue.pop()
                if path in seen or path not in managed:
                    continue
                seen.add(path)
                if path.endswith(".md"):
                    for link in re.findall(r"\]\(([^)]+)\)", w.strip_fences(managed[path].decode())):
                        if "://" not in link and not link.startswith("#"):
                            queue.append(posixpath.normpath(
                                posixpath.join(posixpath.dirname(path), link.split("#")[0])))
            return seen

        seen = reachable(w.ENTRY)
        compatibility = ".agents/skills/dev-mode/"
        standalone = ".agents/skills/teach/"
        self.assertEqual(
            set(managed) - seen,
            {p for p in managed if p.startswith((compatibility, standalone))},
        )
        self.assertIn((BASE + "SKILL.md").encode(), managed[w.ENTRY])
        self.assertIn(b"../poteto-mode/SKILL.md", managed[compatibility + "SKILL.md"])
        # teach is an independent explicit skill: not routed by entry or poteto-mode,
        # while all of its own docs/scripts/assets remain reachable from its SKILL.md.
        self.assertNotIn(b"teach", managed[w.ENTRY])
        self.assertNotIn(b"teach", managed[BASE + "SKILL.md"])
        self.assertNotIn(b"teach", managed[BASE + "references/task-routing.md"])
        teach_files = {p for p in managed if p.startswith(standalone)}
        teach_seen = reachable(standalone + "SKILL.md")
        self.assertEqual(teach_files - teach_seen, {standalone + "agents/openai.yaml"})

    def test_routes_and_principles_have_no_orphans(self):
        _, managed, _ = w.payload()
        routes = managed[BASE + "references/task-routing.md"].decode()
        self.assertEqual(set(re.findall(r"\(\.\./playbooks/([a-z-]+)\.md\)", routes)), PLAYS)
        index = managed[BASE + "principles/index.md"].decode()
        leaves = re.findall(r"\]\(([a-z-]+)\.md\)", index)
        self.assertEqual(len(set(leaves)), 20)
        for leaf in leaves:
            self.assertIn(BASE + f"principles/{leaf}.md", managed)

    def test_realistic_v1_update_preserves_owned_files(self):
        # A v1 manifest only knew dev-* paths. Its entry may have user text on both sides.
        entry = w.START + b"\nold instructions\n" + w.END
        old = {w.ENTRY: entry, ".agents/skills/dev-mode/SKILL.md": b"old controller\n"}
        for name in ("feature", "investigation", "phases", "performance", "bug-fix", "refactoring"):
            old[f".agents/skills/dev-mode/playbooks/{name}.md"] = b"old playbook\n"
        old[".agents/skills/dev-mode/principles.md"] = b"old principles\n"
        owned = {
            ".agents/workflow.yaml": b"schema: 1\nworkflow:\n  delegation: off\n  review: thorough\n",
            ".agents/memory/project.md": b"original project knowledge",
            ".agents/checkpoints/current.md": b"pending",
            ".agents/audit/task.tsv": b"private data",
            ".agents/skills/custom/SKILL.md": b"custom",
        }
        for name, data in {**old, **owned}.items():
            path = self.root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        (self.root / w.ENTRY).write_bytes(b"local\n" + entry + b"\ntail\n")
        (self.root / w.LOCK).write_text(json.dumps({
            "schema": 1, "version": "1.0.0", "files": {p: w.digest(raw) for p, raw in old.items()},
        }))
        _, changes = w.plan(self.root, "update")
        w.apply_changes(changes)
        self.assertEqual(w.plan(self.root, "check")[1], [])
        for name, data in owned.items():
            self.assertEqual((self.root / name).read_bytes(), data)
        current = (self.root / w.ENTRY).read_bytes()
        self.assertTrue(current.startswith(b"local\n") and current.endswith(b"\ntail\n"))
        self.assertIn(b"poteto-mode", current)
        for name in old.keys() - {w.ENTRY}:
            self.assertIn(b"poteto-mode", (self.root / name).read_bytes())

    def test_controller_conflict_writes_nothing(self):
        entry = self.root / BASE / "SKILL.md"
        entry.parent.mkdir(parents=True)
        entry.write_bytes(b"custom controller")
        with self.assertRaisesRegex(ValueError, "poteto-mode"):
            w.plan(self.root, "init")
        self.assertEqual(entry.read_bytes(), b"custom controller")
        self.assertFalse((self.root / w.ENTRY).exists())

    def test_new_controller_changes_protected_after_install(self):
        w.apply_changes(w.plan(self.root, "init")[1])
        script = self.root / ".agents/skills/dev-audit/scripts/audit.py"
        script.write_bytes(b"local changes")
        with self.assertRaisesRegex(ValueError, "audit.py"):
            w.plan(self.root, "update")

    def test_broken_script_link_stops_packaging(self):
        for missing in (
            "skills/dev-audit/scripts/audit.py",
            "skills/teach/scripts/assessments.mjs",
            "skills/teach/assets/quiz.js",
            "skills/teach/assets/quiz.css",
        ):
            data = w.resources()
            data.pop(missing)
            with patch.object(w, "resources", return_value=data):
                with self.assertRaisesRegex(ValueError, Path(missing).name):
                    build.build(self.root / "package.pyz")

    def test_teach_skill_installed_and_protected(self):
        w.apply_changes(w.plan(self.root, "init")[1])
        self.assertEqual(w.plan(self.root, "check")[1], [])
        for rel in (
            ".agents/skills/teach/SKILL.md",
            ".agents/skills/teach/agents/openai.yaml",
            ".agents/skills/teach/assets/quiz.js",
            ".agents/skills/teach/assets/quiz.css",
            ".agents/skills/teach/scripts/assessments.mjs",
        ):
            self.assertTrue((self.root / rel).is_file(), rel)
        quiz = self.root / ".agents/skills/teach/assets/quiz.js"
        quiz.write_bytes(b"// local edit\n")
        with self.assertRaisesRegex(ValueError, "quiz.js"):
            w.plan(self.root, "update")

    def test_archive_has_same_payload_as_checkout(self):
        archive = self.root / "package.pyz"
        build.build(archive)
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            self.assertIn("skills/dev-audit/scripts/audit.py", z.namelist())
            self.assertIn("skills/dev-audit/references/decision-log-template.tsv", z.namelist())
            self.assertIn("skills/teach/SKILL.md", z.namelist())
            self.assertIn("skills/teach/agents/openai.yaml", z.namelist())
            self.assertIn("skills/teach/assets/quiz.js", z.namelist())
            self.assertIn("skills/teach/assets/quiz.css", z.namelist())
            self.assertIn("skills/teach/scripts/assessments.mjs", z.namelist())
            self.assertFalse(any(".dev/" in item or "__pycache__/" in item for item in z.namelist()))
        source = w.payload()
        with patch.object(w, "BASE", archive):
            self.assertEqual(w.payload(), source)
