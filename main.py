#!/usr/bin/env python3
"""A single honest restart notice, delivered as one line of text.

The update fixes a typo. Your forty unsaved tabs get tucked into a
bookmark folder named Later, which — let's be honest — nobody ever
opens again. This script just carries that line safely into entry.txt.
"""

from __future__ import annotations

import os
import sys
import tempfile

POPUP_LINE = "Restart required to install updates. Don't worry — your 40 unsaved tabs are saved as bookmarks in a folder called Later, which you will never open. The update fixes a typo. [Restart] [This is fine]"

MAX_CHARS = 199


def find_faults(line: str) -> list[str]:
    """Collect every way `line` breaks the one-line contest rules."""
    faults: list[str] = []
    if not line:
        faults.append("the line is empty")
    if len(line) > MAX_CHARS:
        faults.append(f"the line is {len(line)} characters, over the {MAX_CHARS} limit")
    if "\n" in line or "\r" in line:
        faults.append("the line must stay on one line")
    for ch in line:
        if ord(ch) < 0x20 or ord(ch) == 0x7F:
            faults.append(f"control character U+{ord(ch):04X} is not allowed")
            break
    return faults


def fail(message: str, code: int) -> int:
    print(f"error: {message}", file=sys.stderr)
    return code


def lay_down(line: str, folder: str) -> tuple[str, int]:
    """Write `line` to entry.txt inside `folder`, atomically."""
    os.makedirs(folder, exist_ok=True)
    payload = line.encode("utf-8")
    target = os.path.join(folder, "entry.txt")
    handle, scratch = tempfile.mkstemp(dir=folder, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(payload)
        os.chmod(scratch, 0o644)
        os.replace(scratch, target)
    except BaseException:
        try:
            os.unlink(scratch)
        except OSError:
            pass
        raise
    os.chmod(target, 0o644)
    with open(target, "rb") as stream:
        if stream.read() != payload:
            raise IOError("entry.txt does not match the line after writing")
    return target, len(payload)


def main(argv: list[str]) -> int:
    faults = find_faults(POPUP_LINE)
    if faults:
        return fail("; ".join(faults), 1)
    if len(argv) == 2 and argv[1] == "--check":
        print(POPUP_LINE)
        print(f"characters: {len(POPUP_LINE)}")
        return 0
    if len(argv) != 1:
        return fail("usage: main.py [--check]", 2)
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        target, byte_count = lay_down(POPUP_LINE, folder)
    except OSError as exc:
        return fail(f"could not write entry.txt: {exc}", 1)
    print(f"wrote {byte_count} bytes ({len(POPUP_LINE)} characters) to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
