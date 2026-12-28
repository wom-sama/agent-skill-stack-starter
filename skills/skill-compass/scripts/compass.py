"""Offer an offline recommendation. The caller decides what to trust and run."""
import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata


@dataclass(frozen=True)
class Route:
    name: str
    evidence: str
    phrases: tuple[str, ...]


ROUTES = {
    "query": Route("query-plan", "Compare query plans and result rows on the same data.", (
        "slow sql query", "slow query", "query plan", "truy vấn sqlite chạy chậm",
        "truy vấn chậm", "tối ưu truy vấn", "kế hoạch truy vấn")),
    "data": Route("data-check", "Try a valid row, a bad row and a boundary value.", (
        "validate a csv", "validate csv", "check data quality", "kiểm tra dữ liệu",
        "kiểm tra csv", "chất lượng dữ liệu")),
    "diagram": Route("diagram-draft", "Render the diagram and check one path against the source.", (
        "draw a diagram", "make a diagram", "sequence diagram", "flowchart",
        "vẽ sơ đồ", "sơ đồ tuần tự")),
    "accessibility": Route("accessibility-check", "Complete the task by keyboard and inspect focus order.", (
        "screen reader", "keyboard navigation", "tab order", "thứ tự tab",
        "trình đọc màn hình", "điều hướng bàn phím")),
    "motion": Route("motion-review", "Play across the cut with audio at normal speed. Report timecodes.", (
        "video transition", "check the cut", "audio sync", "điểm nối video",
        "lệch tiếng", "chuyển cảnh video")),
    "document": Route("document-layout", "Reopen the exported document and inspect page breaks.", (
        "pdf layout", "page breaks", "document layout", "bố cục pdf",
        "ngắt trang", "bố cục tài liệu")),
    "contract": Route("api-contract", "Check a successful request and an invalid request against the contract.", (
        "api contract", "request schema", "hợp đồng api", "đặc tả api")),
}
RISK = (
    "production", "deploy", "delete", "billing", "payment", "authentication",
    "password", "token", "credential", "permission", "secret", "migration",
    "triển khai", "xóa", "thanh toán", "phân quyền", "mật khẩu", "xác thực",
)
NEGATIVE = (
    "không dùng", "không cần", "không được", "không muốn", "tránh", "do not",
    "don't", "without", "skip", "avoid", "never", "no need",
)
DIRECT = (
    "fix a typo", "fix the typo", "correct a typo", "sửa lỗi chính tả", "sửa chính tả",
    "sửa typo", "sửa lỗi chính tả trong tiêu đề", "fix a typo in the heading",
    "fix a typo in the title", "sửa chính tả trong tiêu đề",
)
RESERVED = {"con", "prn", "aux", "nul"} | {
    f"{s}{i}" for s in ("com", "lpt") for i in range(10)
}


def words(text):
    value = unicodedata.normalize("NFD", text.casefold()).replace("đ", "d")
    folded = "".join(c for c in value if not unicodedata.combining(c))
    return " " + " ".join(re.findall(r"[a-z0-9]+", folded)) + " "


def has(text, phrases):
    return any(words(phrase) in text for phrase in phrases)


def inspect_path(path):
    """Reject links, Windows reparse points and ambiguous paths before a probe."""
    if ".." in path.parts or (os.name == "nt" and path.anchor.startswith("\\")):
        raise ValueError
    full = path.absolute()
    for part in (*reversed(full.parents), full):
        try:
            entry = part.lstat()
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(entry.st_mode) or getattr(entry, "st_file_attributes", 0) & 0x400:
            raise ValueError
        if part != full and not stat.S_ISDIR(entry.st_mode):
            raise ValueError
    return entry


def parse_bindings(items):
    bindings = {}
    for item in items:
        role, _, name = item.partition("=")
        if (role not in ROUTES or role in bindings or name in RESERVED
                or len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)):
            raise ValueError
        bindings[role] = name
    return bindings


def recommend(task, root, bindings):
    if not task.strip() or len(task) > 4096:
        raise ValueError
    if root is not None:
        info = inspect_path(root)
        if not info or not stat.S_ISDIR(info.st_mode):
            raise ValueError

    plain = unicodedata.normalize("NFC", task).casefold()
    text = words(plain)
    # Accent folding would conflate the Vietnamese imperative "đừng" and "dùng".
    if re.search(r"\bđừng\b", plain) or has(text, NEGATIVE):
        return {"status": "clarify", "reason": "negative wording"}
    if has(text, RISK):
        return {"status": "clarify", "reason": "review scope and side effects"}

    roles = [key for key, rule in ROUTES.items() if has(text, rule.phrases)]
    if len(roles) > 1 or (roles and has(text, DIRECT)):
        return {"status": "clarify", "roles": roles, "reason": "mixed intent"}
    if not roles:
        if plain.strip().rstrip(".!?") in DIRECT:
            return {"status": "direct", "evidence": "Inspect the diff and check the affected behavior."}
        return {"status": "clarify", "reason": "no specific match"}

    role = roles[0]
    rule = ROUTES[role]
    name = bindings.get(role, rule.name)
    result = {"role": role, "lookup": name, "evidence": rule.evidence}
    if root is None:
        return dict(result, status="unverified")
    marker = inspect_path(root / name / "SKILL.md")
    if marker is None:
        return dict(result, status="missing")
    if not stat.S_ISREG(marker.st_mode) or marker.st_nlink != 1:
        raise ValueError
    return dict(result, status="candidate", candidate=name)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. Use --help.\n")


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("task", nargs="?", help="English or Vietnamese task. Use - for stdin.")
    parser.add_argument("--list", action="store_true", help="Show the example roles.")
    parser.add_argument("--root", type=Path, help="Existing trusted local skills directory")
    parser.add_argument("--bind", action="append", default=[], metavar="ROLE=NAME",
                        help="Look for your local folder instead of the example name")
    args = parser.parse_args()
    try:
        if args.list:
            if args.task is not None or args.bind or args.root is not None:
                raise ValueError
            result = {key: asdict(rule) for key, rule in ROUTES.items()}
        else:
            task = sys.stdin.read(4097) if args.task == "-" else args.task or ""
            result = recommend(task, args.root, parse_bindings(args.bind))
        print(json.dumps(result, ensure_ascii=True))
    except (ValueError, OSError):
        parser.exit(2, "Check the task, bindings and local directory. Use --help.\n")


if __name__ == "__main__":
    main()
