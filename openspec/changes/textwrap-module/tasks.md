# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Textwrap mirrors the textwrap module`.

## 1. Textwrap

- [x] 1.1 Add `poop/types/textwrap_.py` and `poop/types/text_wrapper.py` (design 1 to 4) and the namespace in `poop/transformers/textwrap_.py`, wired into `_registry.py`. Verify: every scenario of `specs/textwrap-type/spec.md` and `specs/text-wrapper-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Textwrap` in `no_import`'s sentence and answer `import textwrap` with its own sentence (design 5). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_textwrap.py`, and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.4 Write ADR 104. Add the *Textwrap* section to `README.md`, the `textwrap` section, the `Textwrap` reference and the import row to `MIGRATION.md`, and the eighth name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate textwrap-module --strict`. Verify: exit 0.
