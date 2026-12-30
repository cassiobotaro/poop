# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Each group is one commit, with its tests and its docs.

## 1. Files

- [x] 1.1 Name the descriptor in a failed call's sentence. Verify: `Os.stat(99999)` raises `OSError` reading `Bad file descriptor: 99999`.
- [x] 1.2 Add `fileno` to `File` and to a response, take a descriptor in `Mmap.mmap`, take what answers `fileno` in `Select` and `Subprocess`, and write ADR 355. Verify: `specs/mmap-type/spec.md`'s scenarios, and the first of `specs/file-descriptors/spec.md`.

## 2. Signal

- [x] 2.1 Add `set_wakeup_fd` and `pidfd_send_signal`. Verify: their scenario in `specs/file-descriptors/spec.md`.

## 3. Multiprocessing

- [x] 3.1 Add `fileno`, `recv_bytes_into` and `sentinel`. Verify: their scenarios in `specs/file-descriptors/spec.md`.

## 4. Directories and paths

- [x] 4.1 Take `dir_fd` in `Glob`, `Shutil` and `Os`, and a descriptor in `Os.listdir` and `Os.path`, with `sameopenfile` and `samestat`. Verify: `specs/glob-type/spec.md`'s and `specs/os-type/spec.md`'s scenarios.

## 5. Integration

- [x] 5.1 Run every snippet changed in the docs, the gate, and `openspec validate take-file-descriptors --strict`. Verify: all exit 0.
