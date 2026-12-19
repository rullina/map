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
        print("Из рабочей копии: python3 tools/check_private_progress.py")
        print("Проверяет подготовленные к коммиту пути; ничего не меняет.")
        print("0 — совпадений нет, 1 — найдена резервная копия, 2 — ошибка проверки.")
        return 0
    if sys.argv[1:]:
        print("Неизвестные аргументы. Используйте --help.", file=sys.stderr)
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
        print("Не удалось проверить подготовленные к коммиту пути.", file=sys.stderr)
        return 2
    if any(is_backup(path) for path in result.stdout.split(b"\0")):
        print(
            "В коммит подготовлена локальная резервная копия. "
            "Уберите её из индекса перед коммитом.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
