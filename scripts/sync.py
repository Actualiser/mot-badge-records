"""Copy MOT's daily badge records into this repository (run by .github/workflows/sync.yml).

For every day MOT has a record for, it writes:

    records/YYYY/YYYY-MM-DD.json      the record: root, leaf count, payload hashes
    records/YYYY/YYYY-MM-DD.root      the root in hex and a newline (what is timestamped)
    records/YYYY/YYYY-MM-DD.root.ots  the OpenTimestamps proof for the .root file

Before writing, it checks that the root rebuilds from the payload hashes and that the
.ots proof is for the .root file. A record or root that is already here is never
overwritten: if MOT ever served a different one, the run fails loudly instead. Only the
.ots file may change (a pending proof is upgraded once Bitcoin confirms it).

Standard library only. MOT_API defaults to https://api.playmot.app.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from merkle import merkle_root, ots_file_digest  # noqa: E402

API = os.environ.get("MOT_API", "https://api.playmot.app").rstrip("/")
REPO = Path(__file__).resolve().parents[1]
UA = {"User-Agent": "mot-badge-records sync"}


def get(path: str) -> bytes:
    req = urllib.request.Request(API + path, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return bytes(r.read())


def write_once(path: Path, data: bytes) -> bool:
    """Write a file that must never change; True if it was new."""
    if path.exists():
        if path.read_bytes() != data:
            raise SystemExit(f"::error::{path.relative_to(REPO)} differs from what MOT serves now")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def sync_day(rec: dict) -> list[str]:
    day = rec["batch_date"]
    base = REPO / "records" / day[:4] / day
    record = get(f"/api/v1/badges/anchors/{day}/record.json")
    data = json.loads(record)
    root = data["merkle_root"]
    if merkle_root(data["payload_hashes"]) != root or data["leaf_count"] != len(
        data["payload_hashes"]
    ):
        raise SystemExit(f"::error::{day}: the root doesn't rebuild from its payload hashes")
    root_file = get(f"/api/v1/badges/anchors/{day}/root")
    if root_file != f"{root}\n".encode():
        raise SystemExit(f"::error::{day}: the root file doesn't match the record")

    done = []
    if write_once(base.with_suffix(".json"), record):
        done.append(f"{day}.json")
    if write_once(base.with_suffix(".root"), root_file):
        done.append(f"{day}.root")
    if rec["opentimestamps"]["proof_url"]:
        ots = get(f"/api/v1/badges/anchors/{day}/ots")
        if ots_file_digest(ots) != hashlib.sha256(root_file).digest():
            raise SystemExit(f"::error::{day}: the .ots proof isn't for this root file")
        ots_path = base.with_suffix(".root.ots")
        if not ots_path.exists() or ots_path.read_bytes() != ots:
            ots_path.write_bytes(ots)
            done.append(f"{day}.root.ots")
    return done


def main() -> int:
    since = date(2026, 1, 1)
    changed: list[str] = []
    while True:
        try:
            page = json.loads(get(f"/api/v1/badges/anchors?since={since}&limit=400"))
        except (urllib.error.URLError, TimeoutError) as e:
            # MOT may be offline between playtests: nothing to do, not an error.
            print(f"::notice::MOT API not reachable ({e}); nothing synced.")
            return 0
        for rec in page:
            changed += sync_day(rec)
        if len(page) < 400:
            break
        since = date.fromisoformat(page[-1]["batch_date"]) + timedelta(days=1)
    print("\n".join(changed) if changed else "Already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
