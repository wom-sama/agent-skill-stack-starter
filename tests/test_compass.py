"""Black-box checks for the recommendation contract. No model required."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata
import unittest


TOOL = Path(__file__).resolve().parents[1] / "skills/skill-compass/scripts/compass.py"


def invoke(*args, stdin=None):
    return subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", TOOL, *args],
        input=stdin, capture_output=True, text=True, encoding="utf-8", timeout=10,
    )


class CompassTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Kỹ năng của tôi"
        self.root.mkdir()

    def ask(self, task, *args, stdin=None):
        result = invoke(task, *args, stdin=stdin)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_list_and_abstain_on_unclear_edits(self):
        result = invoke("--list")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["query"]["name"], "query-plan")
        for text in ("Fix a typo in payments", "Fix a typo, reset all accounts",
                     "Sửa chính tả rồi gửi đi", "Tránh vẽ sơ đồ", "Never draw a diagram"):
            with self.subTest(text=text):
                self.assertEqual(self.ask(text)["status"], "clarify")

    def test_direct_for_typo(self):
        self.assertEqual(self.ask("Sửa lỗi chính tả trong tiêu đề")["status"], "direct")
        self.assertEqual(self.ask("Fix a typo in the heading")["status"], "direct")

    def test_trivial_words_cannot_hide_risk(self):
        for task in ("Đổi tên cột trong production", "Rename the authentication token",
                     "Fix a typo and deploy", "Sửa lỗi chính tả và xóa dữ liệu"):
            with self.subTest(task=task):
                self.assertEqual(self.ask(task)["status"], "clarify")

    def test_unverified_requires_evidence(self):
        task = "Tại sao truy vấn SQLite chạy chậm?"
        for text in (task, unicodedata.normalize("NFD", task), "Toi uu truy van cham",
                     "Explain this slow SQL query"):
            with self.subTest(text=text):
                rec = self.ask(text)
                self.assertEqual((rec["status"], rec["role"]), ("unverified", "query"))
                self.assertIn("plan", rec["evidence"].lower())
                self.assertNotIn("candidate", rec)

    def test_product_name_alone_and_unknown_tasks(self):
        for text in ("Android SQLite", "video", "relabel metadata", "hello"):
            self.assertEqual(self.ask(text)["status"], "clarify")

    def test_two_distinct_deliverables(self):
        rec = self.ask("Vẽ sơ đồ rồi kiểm tra điểm nối video")
        self.assertEqual(rec["status"], "clarify")
        self.assertEqual(set(rec["roles"]), {"diagram", "motion"})

    def test_negation_is_not_an_instruction_to_use_a_tool(self):
        for text in ("Đừng dùng skill để vẽ sơ đồ", "Không cần vẽ sơ đồ", "Don't draw a diagram",
                     "Do not make a diagram", "khong dung kiem tra du lieu"):
            self.assertEqual(self.ask(text)["status"], "clarify")
        self.assertEqual(self.ask("Dùng cách nào để vẽ sơ đồ?")["role"], "diagram")

    def test_other_roles(self):
        cases = {
            "Check the reading order of a screen reader": "accessibility",
            "Rà lại thứ tự tab": "accessibility",
            "Validate a CSV export": "data",
            "Kiểm tra dữ liệu đầu vào": "data",
            "Tìm lỗi lệch tiếng": "motion",
            "Draw a sequence diagram": "diagram",
            "Review the API contract": "contract",
            "Rà soát hợp đồng API": "contract",
            "Kiểm tra bố cục PDF": "document",
            "Check the PDF layout": "document",
        }
        for task, role in cases.items():
            with self.subTest(task=task):
                self.assertEqual(self.ask(task)["role"], role)

    def test_missing_then_candidate_without_reading_or_running_skill(self):
        cmd = ("Draw a diagram", "--root", self.root, "--bind", "diagram=chart-kit")
        self.assertEqual(self.ask(*cmd)["status"], "missing")
        bundle = self.root / "chart-kit"
        bundle.mkdir()
        self.assertEqual(self.ask(*cmd)["status"], "missing")
        marker = bundle / "SKILL.md"
        marker.write_bytes(b"\xff\x00")  # A filename alone cannot prove a valid skill.
        rec = self.ask(*cmd)
        self.assertEqual((rec["status"], rec["candidate"]), ("candidate", "chart-kit"))
        self.assertEqual(marker.read_bytes(), b"\xff\x00")
        self.assertEqual(list(bundle.iterdir()), [marker])

    def test_lookup_probes_only_the_declared_name(self):
        bundle = self.root / "query-plan"
        bundle.mkdir()
        (bundle / "SKILL.md").write_text("demo", encoding="utf-8")
        cmd = ("Inspect the query plan", "--root", self.root)
        self.assertEqual(self.ask(*cmd)["candidate"], "query-plan")
        self.assertEqual(self.ask(*cmd, "--bind", "query=other-kit")["status"], "missing")

    def test_stdin_is_not_echoed(self):
        result = invoke("-", stdin="Draw a diagram of PRIVATE_SAMPLE_7\n")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["role"], "diagram")
        self.assertNotIn("PRIVATE_SAMPLE_7", result.stdout + result.stderr)

    def test_reject_bad_arguments_without_echo(self):
        for cmd in ((" ",), ("-",), ("x" * 4097,), ("diagram", "--bind", "typo=foo"),
                    ("diagram", "--bind", "query=../outside"), ("diagram", "--bind", "query=con"),
                    ("diagram", "--bind", "query=foo", "--bind", "query=bar"),
                    ("diagram", "--root", self.root / "missing"), ("--PRIVATE_SAMPLE_7",)):
            with self.subTest(cmd=str(cmd)[:30]):
                res = invoke(*cmd, stdin="")
                self.assertEqual(res.returncode, 2)
                self.assertNotIn("PRIVATE_SAMPLE_7", res.stdout + res.stderr)
                self.assertEqual(res.stdout, "")

    @unittest.skipUnless(os.name == "posix", "POSIX symlink fixture")
    def test_directory_link_refused(self):
        (self.root / "query-plan").symlink_to(self.root.parent, target_is_directory=True)
        self.assertEqual(invoke("slow SQL query", "--root", self.root).returncode, 2)


if __name__ == "__main__":
    unittest.main()
