# Proposal

## Why

Six ADRs left names out because a POOP program held no file descriptor. ADR 245
found that reason untrue and left the names as gaps, and ADR 286 makes any
place where a mirror refuses what Python's module takes a bug. The project
owner asked for the known gaps to be filled, starting with a file's `fileno`.

## What Changes

- **A `File` and a `Urllib.request` response answer `fileno`.**
- **`Mmap.mmap` takes a descriptor**, and still takes a `File`.
- **`Signal.set_wakeup_fd` and `Signal.pidfd_send_signal`.**
- **`Multiprocessing`**: a connection's `fileno` and `recv_bytes_into`, and a
  process's `sentinel`.
- **`dir_fd`** on `Glob`, `Shutil` and `Os`'s first functions, and a
  descriptor where `Os.listdir` and `Os.path` take one. `Os.path.sameopenfile`
  and `samestat`.
- **`Select` and `Subprocess`** take any POOP object that answers `fileno`.
- **A failed call names the descriptor it was sent**, where it raised a
  `TypeError` of the interpreter's own.
- **ADR 355**, `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities
- `file-descriptors`: what answers a descriptor and what takes one.

### Modified Capabilities
- `mmap-type`: what a map is built from.
- `glob-type`: `dir_fd`.
- `os-type`: the names of `Os.path`.

## Impact

- Code: `file.py`, `io_.py`, `mmap_.py`, `select_.py`, `subprocess_.py`,
  `urllib_request.py`, `signal_.py`, `multiprocessing_.py`, `glob_.py`,
  `shutil_.py`, `os_.py`, `path_.py` and `_argument.py` in `poop/types/`.
- Tests: those modules' files, and five programs run in both languages in
  `tests/test_python_parity.py`.
- `Mmap.mmap(5, 4)` with no such descriptor raises an `OSError`, no longer a
  `TypeError`.

## Out of scope

- **A file's `buffer`, `raw`, `detach`, `peek`, `read1`, `reconfigure`,
  `errors` and `newlines`**: gaps of a `File`, and not about descriptors.
- **`mmap`'s `flags`, `prot`, `trackfd` and constants** (ADR 204), and
  **`rmtree`'s `onerror` and `onexc`** (ADR 154): left out for other reasons.
