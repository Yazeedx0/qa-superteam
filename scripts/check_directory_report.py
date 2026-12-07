#!/usr/bin/env python3
"""Fail on every warning in a `claude plugin validate --profile directory --strict --json` report but the allowed ones.

    claude plugin validate plugins/qa-superteam --profile directory --strict --json > report.json || true
    python3 scripts/check_directory_report.py report.json

`--strict` alone fails the directory edition on ICON_MISSING. The edition ships no icon on purpose: the
directory refused the bundled PNG as an image the plugin does not need, and it takes the listing icon
only once, at the first submission, which already happened.
"""

from __future__ import annotations

import json
import sys

ALLOWED_FINDINGS = {"ICON_MISSING"}


def problems(report: dict) -> list[str]:
    found: list[str] = []

    def walk(node: object, path: str) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ("errors", "warnings") and isinstance(value, list):
                    found.extend(f"{path}.{key}: {item}" for item in value)
                else:
                    walk(value, f"{path}.{key}")
        elif isinstance(node, list):
            for i, item in enumerate(node):
                walk(item, f"{path}[{i}]")

    walk(report, "report")
    directory = report.get("directory")
    if not isinstance(directory, dict):
        return [*found, "report has no directory section (was --profile directory passed?)"]
    for f in directory.get("findings", []):
        if f.get("code") not in ALLOWED_FINDINGS:
            found.append(f"{f.get('severity')} {f.get('code')} in {f.get('file')}: {f.get('message')}")
    found.extend(f"undecided: {u}" for u in directory.get("undecided", []))
    if directory.get("incomplete"):
        found.append("directory checks incomplete")
    return found


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[0])
        return 2
    with open(sys.argv[1], encoding="utf-8") as fh:
        report = json.load(fh)
    found = problems(report)
    for p in found:
        print(f"ERROR: {p}")
    print(f"check_directory_report: {len(found)} problem(s); allowed: {', '.join(sorted(ALLOWED_FINDINGS))}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
