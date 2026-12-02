# MOT badge records

Public, permanent records of every badge issued in [MOT](https://playmot.app), a game of focus and attention.

Every MOT badge is signed by MOT, and anyone can check that signature on the badge's own page. This repository adds two proofs that don't depend on trusting MOT's server:

1. **This repository's history.** Once a day's record is published here, it isn't changed or removed. The commit history shows when it first appeared.
2. **A Bitcoin timestamp.** Each day's record is timestamped with [OpenTimestamps](https://opentimestamps.org), which writes a fingerprint of it into the Bitcoin blockchain. That proves the record existed by that time and hasn't changed since.

## What's in a record

One set of files per UTC day on which MOT issued badges:

| File | What it is |
|---|---|
| `records/YYYY/YYYY-MM-DD.json` | The day's record: the Merkle root, how many badges, and each badge's payload hash in issue order |
| `records/YYYY/YYYY-MM-DD.root` | The Merkle root in hex followed by a newline: the exact file that is timestamped |
| `records/YYYY/YYYY-MM-DD.root.ots` | The OpenTimestamps proof for the `.root` file. It is "pending" for a few hours, then upgraded once Bitcoin confirms it |

Only one-way hashes are published: no player names, account ids or email addresses. A payload hash is the SHA-256 of a badge's signed contents, so it can only be matched to a badge by someone who already has that badge.

The Merkle tree:

- leaf = SHA-256(`0x00` || payload hash bytes)
- node = SHA-256(`0x01` || left || right)
- an odd node at the end of a level moves up unchanged

## Check a record

You need Python 3.

```bash
python scripts/verify.py records/2026/2026-12-03.json
```

This rebuilds the root from the payload hashes, compares it with the `.root` file, and checks that the `.ots` proof is for that `.root` file.

### Check that a badge is in a record

Open the badge's page on playmot.app and go to **Details**. Copy the payload hash (it starts with `sha256:`) and run:

```bash
python scripts/verify.py records/2026/2026-12-03.json --badge sha256:...
```

### Check the Bitcoin timestamp

Use either of these:

- Go to [opentimestamps.org](https://opentimestamps.org) and drop in both `YYYY-MM-DD.root` and `YYYY-MM-DD.root.ots`.
- Or use the OpenTimestamps client on the command line:

  ```bash
  pip install opentimestamps-client
  ots verify records/2026/2026-12-03.root.ots
  ```

  The command line client needs access to a Bitcoin node to finish the check (see its documentation).

A confirmed proof shows the Bitcoin block, and the record existed no later than that block's time.

## How it's updated

[`.github/workflows/sync.yml`](.github/workflows/sync.yml) runs every 6 hours. [`scripts/sync.py`](scripts/sync.py) copies new records from MOT's public API, checks each one before writing it, and commits the changes:

- it rebuilds each root from its payload hashes;
- it checks that the `.ots` proof is for the `.root` file;
- it refuses to overwrite a record or root file that is already here.

Only `.ots` files change after they're first published, when a pending proof is upgraded.

When MOT's servers are offline (between playtests, for example), the sync does nothing. GitHub pauses scheduled workflows after 60 days without activity, so after 45 quiet days the sync commits a small `.keepalive` file.

MOT shows the state of both proofs on each badge page, where you can also ask MOT to check them again.

---

MOT is run by Actualiser (Pty) Ltd, Stellenbosch, South Africa · [playmot.app](https://playmot.app) · [Privacy policy](https://playmot.app/#/privacy)
