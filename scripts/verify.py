"""Check a MOT daily badge record (and, optionally, that a badge is in it).

    python scripts/verify.py records/2026/2026-12-03.json
    python scripts/verify.py records/2026/2026-12-03.json --badge sha256:<payload hash>

It rebuilds the Merkle root from the record's payload hashes, compares it with the record
and the .root file, and checks that the .ots proof (if present) is for that .root file.
The Bitcoin timestamp itself is checked with OpenTimestamps (see README.md).
A badge's payload hash is on its MOT badge page (Details).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from merkle import merkle_root, ots_file_digest  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("record", type=Path)
    ap.add_argument("--badge", help="a badge's payload hash (sha256:...)")
    a = ap.parse_args()

    data = json.loads(a.record.read_text())
    root = data["merkle_root"]
    ok = True

    def check(label: str, good: bool) -> None:
        nonlocal ok
        ok = ok and good
        print(f"{'OK  ' if good else 'FAIL'} {label}")

    check(f"root rebuilds from {len(data['payload_hashes'])} payload hashes",
          merkle_root(data["payload_hashes"]) == root)
    root_path = a.record.with_suffix(".root")
    if root_path.exists():
        check(f"{root_path.name} holds the same root", root_path.read_bytes() == f"{root}\n".encode())
    ots_path = a.record.with_suffix(".root.ots")
    if ots_path.exists() and root_path.exists():
        check(f"{ots_path.name} is a proof for {root_path.name}",
              ots_file_digest(ots_path.read_bytes()) == hashlib.sha256(root_path.read_bytes()).digest())
    if a.badge:
        check(f"badge {a.badge[:20]}... is in this record", a.badge in data["payload_hashes"])
    print("\nAll checks passed." if ok else "\nSome checks failed.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
