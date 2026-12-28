"""Exercise the user-facing installer in a disposable folder."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
INSTALL = REPO / "install.py"
PYTHON = [sys.executable, "-I", "-B", "-X", "utf8"]


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() if p.is_file() else None
            for p in root.rglob("*")}


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()
        self.root = self.parent / "Thử cài đặt"
        self.root.mkdir()
        self.target = self.root / "skill-compass"
        (self.root / "keep.txt").write_bytes(b"unchanged")

    def call(self, *flags, rc=0, root=None):
        p = subprocess.run(
            [*PYTHON, INSTALL, "--root", root or self.root, *flags], cwd=self.parent,
            capture_output=True, text=True, encoding="utf-8", timeout=10,
        )
        self.assertEqual(p.returncode, rc, p.stdout + p.stderr)
        if rc:
            self.assertFalse(p.stdout)
            self.assertTrue(p.stderr)
        else:
            self.assertFalse(p.stderr)
            return p.stdout.strip()

    def test_install_check_repeat_and_undo(self):
        before = snapshot(self.root)
        self.assertEqual(self.call(), "would-install")
        self.call("--verify", rc=2)
        self.assertEqual(snapshot(self.root), before)
        self.assertEqual(self.call("--apply"), "installed")
        self.assertEqual(self.call("--verify"), "verified")
        installed = snapshot(self.root)
        self.assertEqual((self.target / "LICENSE").read_bytes(), (REPO / "LICENSE").read_bytes())
        script = self.target / "scripts/compass.py"
        result = subprocess.run(
            [*PYTHON, script, "Kiểm tra dữ liệu", "--root", self.root], cwd=self.parent,
            capture_output=True, check=True, timeout=10,
        )
        self.assertEqual(json.loads(result.stdout)["status"], "missing")
        self.assertEqual(self.call("--apply"), "unchanged")
        self.assertEqual(self.call("--remove"), "would-remove")
        self.assertEqual(snapshot(self.root), installed)
        self.assertEqual(self.call("--remove", "--apply"), "removed")
        self.assertEqual(snapshot(self.root), before)
        self.assertEqual(self.call("--remove", "--apply"), "absent")

    def require_preserved(self):
        before = snapshot(self.root)
        for flags in (("--verify",), ("--apply",), ("--remove", "--apply")):
            self.call(*flags, rc=2)
            self.assertEqual(snapshot(self.root), before)

    def test_edited_copy_protected(self):
        self.call("--apply")
        (self.target / "SKILL.md").write_bytes(b"user edits")
        self.require_preserved()

    def test_unexpected_files_and_folders_protected(self):
        self.call("--apply")
        extra = self.target / "scripts/.notes"
        extra.write_bytes(b"local changes")
        self.require_preserved()
        extra.unlink()
        (self.target / "empty").mkdir()
        self.require_preserved()

    def test_partial_install_and_name_collision(self):
        self.target.mkdir()
        self.require_preserved()
        self.target.rmdir()
        self.target.write_bytes(b"keep")
        self.require_preserved()

    def test_unsafe_roots_or_options(self):
        self.call("--apply", root=self.parent / "missing", rc=2)
        self.call("--apply", root=self.root / ".." / self.root.name, rc=2)
        self.call("--apply", root=self.root / "keep.txt", rc=2)
        self.call("--verify", "--apply", rc=2)
        self.call("--a", rc=2)
        self.assertFalse(self.target.exists())

    def test_hardlinked_file_not_removed(self):
        self.call("--apply")
        os.link(self.target / "SKILL.md", self.parent / "hold")
        self.require_preserved()

    @unittest.skipUnless(os.name == "posix", "POSIX symlink fixture")
    def test_root_link_and_target_link(self):
        link = self.parent / "alias"
        link.symlink_to(self.root, target_is_directory=True)
        self.call("--apply", root=link, rc=2)
        self.assertFalse(self.target.exists())
        outside = self.parent / "elsewhere"
        outside.mkdir()
        self.target.symlink_to(outside, target_is_directory=True)
        self.call("--apply", rc=2)
        self.call("--remove", "--apply", rc=2)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
