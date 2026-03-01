#!/usr/bin/env python3
"""
file_mover.py — CLI tool for file operations (move, copy, sync, delete).

Scheduling is left to the user (cron, Task Scheduler, systemd, etc.).

Usage:
    # One-shot move
    python file_mover.py move /src/dir /dst/dir

    # One-shot copy, delete source after
    python file_mover.py copy /src/dir /dst/dir --delete-source

    # Sync (mirror src → dst, optionally delete src)
    python file_mover.py sync /src/dir /dst/dir --pattern "*.log" --delete-source

    # Delete files matching pattern
    python file_mover.py delete /src/dir --pattern "*.tmp"
"""

import argparse
import shutil
from datetime import datetime
from pathlib import Path

LOG_PATH = Path.home() / ".file_mover.log"


def log(msg: str):
    ts = datetime.now().isoformat(timespec="seconds")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_PATH, "a") as f:
        f.write(line + "\n")


def resolve_files(source: str, pattern: str | None) -> list[Path]:
    src = Path(source)
    if src.is_file():
        return [src]
    if not src.is_dir():
        log(f"ERROR: {source} does not exist")
        return []
    if pattern:
        return sorted(src.glob(pattern))
    return sorted(p for p in src.iterdir() if p.is_file())


def op_move(source: str, destination: str, pattern: str | None, **_):
    dst = Path(destination)
    dst.mkdir(parents=True, exist_ok=True)
    for f in resolve_files(source, pattern):
        target = dst / f.name
        shutil.move(str(f), str(target))
        log(f"MOVED {f} -> {target}")


def op_copy(source: str, destination: str, pattern: str | None, delete_source: bool = False, **_):
    dst = Path(destination)
    dst.mkdir(parents=True, exist_ok=True)
    for f in resolve_files(source, pattern):
        target = dst / f.name
        shutil.copy2(str(f), str(target))
        log(f"COPIED {f} -> {target}")
        if delete_source:
            f.unlink()
            log(f"DELETED source {f}")


def op_sync(source: str, destination: str, pattern: str | None, delete_source: bool = False, **_):
    """Copy only newer or missing files from source to destination."""
    dst = Path(destination)
    dst.mkdir(parents=True, exist_ok=True)
    for f in resolve_files(source, pattern):
        target = dst / f.name
        if not target.exists() or f.stat().st_mtime > target.stat().st_mtime:
            shutil.copy2(str(f), str(target))
            log(f"SYNCED {f} -> {target}")
            if delete_source:
                f.unlink()
                log(f"DELETED source {f}")
        else:
            log(f"SKIP (up to date) {f.name}")


def op_delete(source: str, pattern: str | None, **_):
    for f in resolve_files(source, pattern):
        f.unlink()
        log(f"DELETED {f}")


OPERATIONS = {
    "move": op_move,
    "copy": op_copy,
    "sync": op_sync,
    "delete": op_delete,
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="File mover/copier/syncer/deleter.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = p.add_subparsers(dest="operation", required=True)

    for name in ("move", "copy", "sync"):
        sp = sub.add_parser(name)
        sp.add_argument("source", help="Source file or directory")
        sp.add_argument("destination", help="Destination directory")
        sp.add_argument("--pattern", "-p", help="Glob pattern to filter files (e.g. '*.log')")
        sp.add_argument("--delete-source", "-d", action="store_true", help="Delete source files after operation")

    sp_del = sub.add_parser("delete")
    sp_del.add_argument("source", help="Source file or directory")
    sp_del.add_argument("--pattern", "-p", help="Glob pattern to filter files")
    sp_del.add_argument("--delete-source", action="store_true", help=argparse.SUPPRESS)

    return p


def main():
    parser = build_parser()
    args = parser.parse_args()

    op_fn = OPERATIONS[args.operation]
    kwargs = vars(args)
    kwargs.pop("operation")
    op_fn(**kwargs)


if __name__ == "__main__":
    main()
