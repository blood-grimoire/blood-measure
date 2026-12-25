#!/usr/bin/env python3
"""Blood Measure — independent Python cross-check.

A second, separate implementation of the Measure protocol, written from the
same written spec (see SPELL.md): byte count, line count, and the FNV-1a 64
digest must agree exactly, on text and on binary payloads alike.

Usage:
    python3 measure.py check   # run the corpus through both, compare
    python3 measure.py judge   # Python implementation alone (stdin)
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BINARY = HERE / "blood_measure"
U64_MAX = 18446744073709551615


def fnv1a64(data: bytes) -> int:
    h = 14695981039346656037
    for b in data:
        h = ((h ^ b) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def count_lines(data: bytes) -> int:
    if len(data) == 0:
        return 0
    n = data.count(b"\n")
    if data[-1] != 0x0A:
        n += 1
    return n


def parse_limit(s: bytes):
    if len(s) == 0:
        return None
    v = 0
    for b in s:
        if b < 48 or b > 57:
            return None
        d = b - 48
        if v > (U64_MAX - d) // 10:
            return None
        v = v * 10 + d
    return v


def run(data: bytes) -> tuple[bytes, int]:
    nl = data.find(b"\n")
    found = nl >= 0
    if not found:
        nl = len(data)
    line_end = nl - 1 if nl > 0 and data[nl - 1] == 0x0D else nl
    line = data[:line_end]
    if not line.startswith(b"LIMIT "):
        return b"MEASURE_ERROR\n", 2
    limit = parse_limit(line[6:])
    if limit is None:
        return b"MEASURE_ERROR\n", 2
    payload = data[nl + 1:] if found else b""
    b = len(payload)
    lines = count_lines(payload)
    digest = fnv1a64(payload)
    if b <= limit:
        return b"MEASURED bytes=%d lines=%d fnv1a64=%d\n" % (b, lines, digest), 0
    return (
        b"EXCEEDED limit=%d at_byte=%d bytes=%d lines=%d fnv1a64=%d\n"
        % (limit, limit + 1, b, lines, digest),
        1,
    )


CORPUS = [
    b"LIMIT 100\nhello\n",
    b"LIMIT 5\nhello\n",
    b"LIMIT 6\nhello\n",
    b"LIMIT 0\n",
    b"LIMIT 0\nx",
    b"LIMIT 1000\n" + bytes(range(256)) * 4,
    b"LIMIT 100\n" + bytes(range(256)) * 4,
    b"LIMIT\nabc",
    b"LIMIT abc\nxyz",
    b"",
    b"LIMIT 10\r\nabc\n",
    b"LIMIT 10\nabc",
    b"LIMIT 18446744073709551615\nx",
    b"LIMIT 18446744073709551616\nx",
    b"LIMIT 3\na\nb\nc",
    b"LIMIT 500\n" + b"x" * 499 + b"\n",
    b"LIMIT 500\n" + b"x" * 500 + b"\n",
    b"LIMIT 7",
    b"LIMIT 7\n",
    b"LIMIT 00042\n" + b"y" * 42,
]


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "judge":
        out, code = run(sys.stdin.buffer.read())
        sys.stdout.buffer.write(out)
        return code
    if len(sys.argv) >= 2 and sys.argv[1] == "check":
        all_ok = True
        for i, data in enumerate(CORPUS):
            proc = subprocess.run([str(BINARY)], input=data, capture_output=True)
            mine, my_code = run(data)
            if proc.stdout == mine and proc.returncode == my_code:
                print(f"AGREE case={i} out={mine.decode().strip()}")
            else:
                all_ok = False
                print(f"DISAGREE case={i}")
                print(f"  blood:  exit={proc.returncode} out={proc.stdout!r}")
                print(f"  python: exit={my_code} out={mine!r}")
        return 0 if all_ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
