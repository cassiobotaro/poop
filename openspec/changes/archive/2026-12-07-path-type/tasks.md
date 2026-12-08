# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. Mirrors

- [x] 1.1 Mirror the five `OSError` subclasses in `exceptions.py` and `mirrors.py`, and move the tests that used `PermissionError` as an unmirrored name to `ConnectionError`. Verify: `specs/exception-mirrors/spec.md`'s scenarios.

## 2. Path

- [x] 2.1 Add `poop/types/path_.py` and `poop/types/file.py` and the namespace in `poop/transformers/path_.py`, wired into `_registry.py`. Verify: every scenario of `specs/path-type/spec.md` holds when run with `uv run poop`.
- [x] 2.2 Name `Path` in `no_import`'s sentence, answer `import pathlib` with its own sentence, and point `no_open` to `Path("data.txt").open()`. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 2.3 Add `tests/test_types/test_path.py`, and update `test_no_import.py`, `test_namespace.py`, `test_iterator_protocol.py` and `test_no_python_wording.py` (samples in a temporary directory, the sweep run from it). Verify: they pass.
- [x] 2.4 Write ADR 111. Add the *Path* section to `README.md`, the `pathlib` section, the `Path` reference and the import, `open` and *What has no recipe* rows to `MIGRATION.md`, and `Path` to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 2.5 Run the gate.

## 3. Integration

- [x] 3.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 3.2 Run `openspec validate --all --strict`. Verify: exit 0.
