"""MOT's daily badge Merkle tree (the same rules as the MOT server and badge pages).

- leaf = SHA-256(0x00 || payload hash bytes)   (payload hashes look like "sha256:<hex>")
- node = SHA-256(0x01 || left || right)
- an odd node at the end of a level moves up unchanged
"""

from __future__ import annotations

import hashlib


def leaf_hash(payload_hash: str) -> bytes:
    return hashlib.sha256(b"\x00" + bytes.fromhex(payload_hash.split(":", 1)[-1])).digest()


def node(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + left + right).digest()


def merkle_root(payload_hashes: list[str]) -> str:
    level = [leaf_hash(h) for h in payload_hashes]
    if not level:
        return hashlib.sha256(b"").hexdigest()
    while len(level) > 1:
        nxt = [node(level[i], level[i + 1]) for i in range(0, len(level) - 1, 2)]
        if len(level) % 2:
            nxt.append(level[-1])
        level = nxt
    return level[0].hex()


# OpenTimestamps file header: magic, version 1, SHA-256 op, then the 32-byte file digest.
OTS_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"


def ots_file_digest(ots: bytes) -> bytes:
    """The SHA-256 digest an .ots proof timestamps (raises if it isn't a SHA-256 proof)."""
    if not ots.startswith(OTS_MAGIC) or ots[len(OTS_MAGIC)] != 1:
        raise ValueError("not an OpenTimestamps v1 proof")
    i = len(OTS_MAGIC) + 1
    if ots[i] != 0x08:
        raise ValueError("not a SHA-256 proof")
    return ots[i + 1 : i + 33]
