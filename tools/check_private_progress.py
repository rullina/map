#!/usr/bin/env python3
"""Check staged paths without reading or printing backup contents or names."""

import re
import subprocess
import sys

DATED_BACKUP = re.compile(
    rb"tavda-progress-[0-9]{4}-[0-9]{2}-[0-9]{2}(?: \([0-9]+\))?\.json"
)


def is_backup(path):
    # Git emits root-relative byte paths unless explicitly run in relative mode.
    parent, _, name = path.rpartition(b"/")
    if DATED_BACKUP.fullmatch(name):
        return True
    return not parent and name.startswith(
        (b"progress-", b"tavda-progress-")
    ) and name.endswith(b".json")


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("From a working copy, run python3 tools/check_private_progress.py")
        print("Checks staged paths without modifying anything.")
        print("0 — no matches, 1 — backup found, 2 — check failed.")
        return 0
    if sys.argv[1:]:
        print("Unknown arguments. Use --help.", file=sys.stderr)
        return 2
    try:
        result = subprocess.run(
            [
                "git", "diff", "--cached", "--name-only", "-z",
                "--no-relative", "--no-renames", "--diff-filter=ACMRT", "--",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        print("Cannot check staged paths.", file=sys.stderr)
        return 2
    if any(is_backup(path) for path in result.stdout.split(b"\0")):
        print(
            "A local backup is staged. "
            "Unstage it before committing.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
