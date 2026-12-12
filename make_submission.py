"""Build the CPE 3108 submission zip.

Usage (from anywhere):

    python make_submission.py --group 07 --names Santos Reyes Cruz

creates Group07-Santos-Reyes-Cruz.zip next to this script, containing exactly:

    Project Documentation/
    link.txt
    Source Code/

Caches, virtual environments, editor/OS junk and git-ignored files are left out.
Warnings (not errors) are printed if Project Documentation/ has no document yet or
link.txt still holds the placeholder. Standard library only.
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

DOCS_DIR = "Project Documentation"
LINK_FILE = "link.txt"
SOURCE_DIR = "Source Code"
TOP_LEVEL_ITEMS = (DOCS_DIR, LINK_FILE, SOURCE_DIR)

# Directory names never copied into the zip (at any depth).
EXCLUDED_DIRS = {
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox",
    ".git", ".claude", ".idea", ".vscode", "node_modules",
    ".venv", "venv", "env", ".env",
}
# File name patterns never copied into the zip.
EXCLUDED_FILES = (
    "*.pyc", "*.pyo", ".DS_Store", "Thumbs.db", "desktop.ini",
    "*.zip", "*~", "*.swp", ".gitkeep", ".gitignore",
)

_NAME_OK = re.compile(r"^[A-Za-z][A-Za-z.'-]*$")


def zip_name(group, names):
    """Return e.g. "Group07-Santos-Reyes-Cruz.zip". Raises ValueError on bad input."""
    group_text = str(group).strip()
    if not group_text.isdigit():
        raise ValueError(f'Group "{group}" must be a number, e.g. 07.')
    if not names:
        raise ValueError("Give at least one family name.")
    cleaned = []
    for name in names:
        name = name.strip().replace(" ", "")  # "Dela Cruz" -> "DelaCruz"
        if not _NAME_OK.match(name):
            raise ValueError(f'Family name "{name}" may contain only letters, ".", "\'" or "-".')
        cleaned.append(name)
    return f"Group{group_text.zfill(2)}-{'-'.join(cleaned)}.zip"


def is_excluded(relative_path):
    """True if a path (relative to the repo root) must be left out of the zip."""
    parts = Path(relative_path).parts
    if any(part in EXCLUDED_DIRS for part in parts[:-1]):
        return True
    name = parts[-1]
    if name in EXCLUDED_DIRS:
        return True
    return any(fnmatch.fnmatch(name, pattern) for pattern in EXCLUDED_FILES)


def _git_ignored(root, relative_paths):
    """The subset of paths git would ignore; empty if git isn't available."""
    if not relative_paths:
        return set()
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "check-ignore", "--stdin", "-z"],
            input="\0".join(relative_paths).encode(),
            capture_output=True, check=False,
        )
    except OSError:
        return set()
    if completed.returncode not in (0, 1):  # 128 = not a git repo, etc.
        return set()
    return {path for path in completed.stdout.decode().split("\0") if path}


def collect_files(root=ROOT):
    """List (relative POSIX path) of every file to zip, plus each top-level folder.

    Folders end with "/". Raises FileNotFoundError if Source Code/ or link.txt is missing.
    """
    root = Path(root)
    for required in (SOURCE_DIR, LINK_FILE):
        if not (root / required).exists():
            raise FileNotFoundError(f"{required} not found in {root}")

    files = []
    for item in (DOCS_DIR, SOURCE_DIR):
        base = root / item
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            current = Path(dirpath)
            # Prune excluded folders and virtual environments (they contain pyvenv.cfg).
            dirnames[:] = sorted(
                d for d in dirnames
                if d not in EXCLUDED_DIRS and not (current / d / "pyvenv.cfg").exists()
            )
            for filename in sorted(filenames):
                relative = (current / filename).relative_to(root).as_posix()
                if not is_excluded(relative):
                    files.append(relative)
    files.append(LINK_FILE)

    ignored = _git_ignored(root, files)
    files = [path for path in files if path not in ignored]
    return [f"{DOCS_DIR}/", f"{SOURCE_DIR}/"] + sorted(files)


def check_warnings(root=ROOT):
    """Warnings about parts of the submission that still look unfinished."""
    root = Path(root)
    warnings = []
    docs = root / DOCS_DIR
    real_docs = [
        p for p in docs.rglob("*")
        if p.is_file() and not is_excluded(p.relative_to(root).as_posix())
    ] if docs.is_dir() else []
    if not real_docs:
        warnings.append(f"{DOCS_DIR}/ has no document yet (add the filled-in template).")
    link_text = (root / LINK_FILE).read_text(encoding="utf-8", errors="replace")
    if not re.search(r"https?://\S+", link_text):
        warnings.append(f"{LINK_FILE} has no video link yet (still the placeholder?).")
    return warnings


def build(group, names, root=ROOT, output_dir=None):
    """Write the zip and return (zip_path, entries, warnings)."""
    root = Path(root)
    output_dir = Path(output_dir) if output_dir else root
    zip_path = output_dir / zip_name(group, names)
    entries = collect_files(root)
    warnings = check_warnings(root)

    tmp_path = zip_path.with_name(zip_path.name + ".part")
    with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for entry in entries:
            if entry.endswith("/"):
                folder = zipfile.ZipInfo(entry)
                # drwxr-xr-x plus the MS-DOS directory flag, so unzip tools can open it.
                folder.external_attr = (0o40755 << 16) | 0x10
                archive.writestr(folder, "")
            else:
                archive.write(root / entry, entry)
    os.replace(tmp_path, zip_path)
    return zip_path, entries, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the CPE 3108 submission zip.")
    parser.add_argument("--group", required=True, help="group number, e.g. 07")
    parser.add_argument("--names", required=True, nargs="+", metavar="FAMILY_NAME",
                        help="family names of the members, in order")
    parser.add_argument("--output-dir", default=None,
                        help="where to write the zip (default: next to this script)")
    args = parser.parse_args(argv)

    try:
        zip_path, entries, warnings = build(args.group, args.names, output_dir=args.output_dir)
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    files = [e for e in entries if not e.endswith("/")]
    print(f"Created {zip_path}")
    print(f"{len(files)} files, {zip_path.stat().st_size / 1024:.1f} KiB")
    for item in TOP_LEVEL_ITEMS:
        if item == LINK_FILE:
            print(f"  {LINK_FILE}")
            continue
        inside = [e for e in files if e.startswith(item + "/")]
        print(f"  {item}/  ({len(inside)} files)")
        for entry in inside:
            print(f"      {entry[len(item) + 1:]}")
    for warning in warnings:
        print(f"WARNING: {warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
