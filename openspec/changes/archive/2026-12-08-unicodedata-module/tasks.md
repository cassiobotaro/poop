# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Unicodedata mirrors the unicodedata module`.

## 1. Unicodedata

- [x] 1.1 Add `poop/types/unicodedata_.py` (design 1 to 5) and the namespace in `poop/transformers/unicodedata_.py`, wired into `_registry.py`. Verify: every scenario of `specs/unicodedata-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Unicodedata` in `no_import`'s sentence and answer `import unicodedata` with its own sentence (design 6). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_unicodedata.py`, and update `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py`, `test_iterator_protocol.py` and `test_cloak.py`. Verify: they pass.
- [x] 1.4 Write ADR 122. Add the *Unicodedata* section to `README.md`, the `unicodedata` section, the `Unicodedata` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate unicodedata-module --strict`. Verify: exit 0.
