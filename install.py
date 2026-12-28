"""Preview, install, verify or remove one copy of Skill Compass."""
import argparse
import os
from pathlib import Path
import stat


NAME = "skill-compass"
REPO = Path(__file__).absolute().parent
SOURCE = REPO / "skills" / NAME
SOURCES = {
    "SKILL.md": SOURCE / "SKILL.md",
    "scripts/compass.py": SOURCE / "scripts/compass.py",
    "LICENSE": REPO / "LICENSE",
}


class Conflict(Exception):
    pass


def entry(path):
    if ".." in path.parts or (os.name == "nt" and path.anchor.startswith("\\")):
        raise Conflict("Choose a plain local path without parent traversal.")
    full = path.absolute()
    for part in (*reversed(full.parents), full):
        try:
            meta = part.lstat()
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(meta.st_mode) or getattr(meta, "st_file_attributes", 0) & 0x400:
            raise Conflict("Links and reparse points are unsupported.")
        if part != full and not stat.S_ISDIR(meta.st_mode):
            raise Conflict("Expected a directory.")
    return meta


def directory(path):
    meta = entry(path)
    if not meta or not stat.S_ISDIR(meta.st_mode):
        raise Conflict("Use an existing skills directory. Check for a name collision.")


def content(path):
    meta = entry(path)
    if (not meta or not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1
            or meta.st_size > 256 * 1024):
        raise Conflict("Expected a small regular file with one link.")
    return path.read_bytes()


def verify(target, payload):
    for folder, names in ((target, {"SKILL.md", "scripts", "LICENSE"}),
                          (target / "scripts", {"compass.py"})):
        directory(folder)
        for item in folder.iterdir():
            if item.name not in names:
                raise Conflict("Unexpected content. Preserve local changes.")
    for name, data in payload.items():
        if content(target / name) != data:
            raise Conflict("Different contents. Preserve the installed copy.")


def manage(args):
    if args.verify and (args.apply or args.remove):
        raise Conflict("Run --verify by itself with --root.")
    directory(args.root)
    target = args.root.absolute() / NAME
    if target == SOURCE:
        raise Conflict("Choose a root outside the source skill.")
    payload = {name: content(path) for name, path in SOURCES.items()}
    if entry(target) is not None:
        verify(target, payload)
        if args.verify:
            return "verified"
        if not args.remove:
            return "unchanged"
        if not args.apply:
            return "would-remove"
        # Only these exact files may be removed. Never traverse or remove the root.
        for name, data in payload.items():
            path = target / name
            if content(path) != data:
                raise Conflict("Contents changed during removal.")
            path.unlink()
        (target / "scripts").rmdir()
        target.rmdir()
        return "removed"

    if args.verify:
        raise Conflict("No installed copy.")
    if args.remove:
        return "absent"
    if not args.apply:
        return "would-install"

    target.mkdir()
    (target / "scripts").mkdir()
    # Write the discovery file last, so incomplete copies stay undiscoverable.
    for name in ("LICENSE", "scripts/compass.py", "SKILL.md"):
        with (target / name).open("xb") as handle:
            handle.write(payload[name])
    verify(target, payload)
    return "installed"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", required=True, type=Path, help="Existing trusted local skills folder")
    parser.add_argument("--verify", action="store_true", help="Compare the installed files to this checkout")
    parser.add_argument("--remove", action="store_true", help="Remove only an exact match")
    parser.add_argument("--apply", action="store_true", help="Allow the requested writes")
    try:
        print(manage(parser.parse_args()))
    except Conflict as exc:
        parser.exit(2, f"{exc}\n")
    except OSError:
        parser.exit(2, "File operation failed. Inspect the selected folder before retrying.\n")


if __name__ == "__main__":
    main()
