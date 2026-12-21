"""Exercise the same CLI delivered to downstream repositories."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

import workflow as w


class AuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        w.apply_changes(w.plan(self.root, "init")[1])
        base = self.root / ".agents/skills/dev-audit"
        self.script = base / "scripts/audit.py"
        self.header = (base / "references/decision-log-template.tsv").read_text(encoding="utf-8").strip()
        self.log = self.root / ".agents/audit/cart.tsv"

    def command(self, *args, code=0):
        process = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", self.script, *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(process.returncode, code, process.stderr)
        return process.stdout

    def append(self, decision="决定", code=0):
        return self.command("append", "cart", "--phase", "test", "--decision", decision,
                            "--reason", "two\nlines\there", "--evidence", "cart.py:5",
                            "--result", "OK", code=code)

    def test_append_is_persistent_and_check_is_read_only(self):
        self.command("init", "cart")
        self.append()
        first = self.log.read_bytes()
        self.command("init", "cart")
        self.assertEqual(self.log.read_bytes(), first)
        self.append("第二次选择")
        before = self.log.read_bytes()
        self.command("validate", "cart")
        summary = self.command("summary", "cart")
        self.assertIn("2 records", summary)
        self.assertIn("第二次选择", summary)
        self.assertEqual(before, self.log.read_bytes())
        lines = before.decode().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0], self.header)
        self.assertEqual(lines[1].split("\t")[1:], ["cart", "test", "决定", "two lines here",
                                                "cart.py:5", "OK"])
        self.assertEqual(w.plan(self.root, "check")[1], [])

    def test_malformed_log_cannot_be_appended(self):
        self.append()
        original = self.log.read_bytes()
        for invalid in (b"bad header\n", original.rstrip(), original.replace(b"\tcart\t", b"\tother\t"),
                        original + b"partial\trow\n", original.replace(b"\tOK\n", b"\t=1\n")):
            self.log.write_bytes(invalid)
            self.command("validate", "cart", code=2)
            self.append(code=2)
            self.assertEqual(self.log.read_bytes(), invalid)

    def test_formula_fields_are_escaped(self):
        for prefix in ("=", "+", "-", "@"):
            self.append("  " + prefix + "1")
            value = self.log.read_text(encoding="utf-8").splitlines()[-1].split("\t")[3]
            self.assertEqual(value, "'" + prefix + "1")
        self.command("validate", "cart")

    def test_invalid_task_and_missing_log_create_nothing(self):
        for task in ("../x", "cart/path", "NUL", "con", "a\\b"):
            self.command("init", task, code=2)
        self.command("summary", "cart", code=2)
        self.append(" \n", code=2)
        self.assertFalse(self.log.parent.exists())

    def test_refuse_linked_log_directory(self):
        outside = self.root / "other"
        outside.mkdir()
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(outside), str(self.log.parent))
        else:
            self.log.parent.symlink_to(outside, target_is_directory=True)
        self.append(code=2)
        self.assertEqual(list(outside.iterdir()), [])
