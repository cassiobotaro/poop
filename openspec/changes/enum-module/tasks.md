# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `fix(types): PoopMeta writes back only the entries it wraps`. Group 2 is one commit, `feat(types): Enum, IntEnum, StrEnum, Flag, IntFlag and auto mirror enum`.

## 1. PoopMeta

- [ ] 1.1 Write back a class-body entry only when `_answering_a_coroutine` replaced it (design 1). Verify: the gate.

## 2. Enum

- [ ] 2.1 Add `poop/types/enum_.py` (design 1 to 3) and the namespace in `poop/transformers/enum_.py`, wired into `_registry.py`. Verify: every scenario of `specs/enum-type/spec.md` holds when run with `uv run poop`.
- [ ] 2.2 Name the enum names in `no_import`'s sentence and answer `import enum` with its own sentence (design 4). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [ ] 2.3 Add `tests/test_types/test_enum.py`, and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [ ] 2.4 Write ADR 105. Add the *Enum* section to `README.md`, an `enum` section and the import row to `MIGRATION.md`, and the names to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [ ] 2.5 Run the gate and commit group 2.

## 3. Integration

- [ ] 3.1 Run every program in `examples/`. Verify: each exits as before.
- [ ] 3.2 Run `openspec validate enum-module --strict`. Verify: exit 0.
