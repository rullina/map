#!/usr/bin/env python3
"""Validate a citywide source attribution CSV without fetching or printing its values."""

import csv
from datetime import date, datetime, timezone
from ipaddress import IPv6Address
import re
import sys
from unicodedata import category
from urllib.parse import urlsplit

HEADER = ["source_id", "provider", "terms_url", "checked_on", "credit"]
SOURCE_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}")
ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
HOST_LABEL = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")
IPV6_AUTHORITY = re.compile(r"\[[0-9a-fA-F:.]+\](?::[0-9]+)?")


def valid_host(url):
    host = url.hostname
    if not host:
        return False
    if url.netloc.startswith("["):
        if not IPV6_AUTHORITY.fullmatch(url.netloc):
            return False
        IPv6Address(host)
        return True
    name = host.encode("idna").decode("ascii").removesuffix(".")
    return len(name) <= 253 and all(HOST_LABEL.fullmatch(label) for label in name.split("."))


def has_control(value):
    return any(category(char) == "Cc" for char in value)


def valid_terms_url(value):
    if "\\" in value or any(char.isspace() for char in value) or has_control(value):
        return False
    try:
        url = urlsplit(value)
        port = url.port
        return bool(
            url.scheme == "https"
            and not url.netloc.endswith(":")
            and url.username is None
            and url.password is None
            and (port is None or port > 0)
            and valid_host(url)
        )
    except ValueError:
        return False


def validate(rows, today):
    if next(rows, None) != HEADER:
        print("Строка 1: неверный заголовок CSV.", file=sys.stderr)
        return False
    seen = set()
    valid = True
    count = 0
    for row in rows:
        count += 1
        errors = []
        if len(row) != len(HEADER):
            errors.append("ожидалось 5 полей")
        else:
            source_id, provider, terms, checked_on, credit = row
            if not SOURCE_ID.fullmatch(source_id):
                errors.append("неверный source_id")
            elif source_id.lower() in seen:
                errors.append("повторяющийся source_id")
            else:
                seen.add(source_id.lower())
            for label, value in (("provider", provider), ("credit", credit)):
                if not value.strip() or has_control(value):
                    errors.append(f"{label}: требуется непустая строка без управляющих символов")
            if not valid_terms_url(terms):
                errors.append("terms_url: проверьте HTTPS, имя хоста и порт; данные для входа недопустимы")
            try:
                if not ISO_DATE.fullmatch(checked_on) or date.fromisoformat(checked_on) > today:
                    raise ValueError
            except ValueError:
                errors.append("checked_on: нужна существующая дата ГГГГ-ММ-ДД, не в будущем")
        if errors:
            valid = False
            print(f"Строка {rows.line_num}: {'; '.join(errors)}.", file=sys.stderr)
    if not count:
        print("CSV не содержит ни одного источника.", file=sys.stderr)
        return False
    return valid


def main():
    usage = "Запуск: python3 tools/check_source_attribution.py SOURCES.csv"
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(usage)
        return 0
    if len(sys.argv) != 2:
        print(usage, file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8-sig", newline="") as source:
            valid = validate(csv.reader(source, strict=True), datetime.now(timezone.utc).date())
    except (OSError, UnicodeError, csv.Error, ValueError):
        print("Не удалось прочитать корректный CSV в UTF-8.", file=sys.stderr)
        return 2
    if valid:
        print("Заполненность атрибуции проверена; условия источников не проверялись.")
        return 0
    return 1


if __name__ == "__main__":
    # Keep Russian diagnostics readable even when a redirected stream defaults
    # to a legacy encoding that cannot represent them.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
