# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): ElementTree mirrors xml.etree.ElementTree`.

## 1. ElementTree

- [x] 1.1 Add `poop/types/elementtree_.py` (design 1 to 5) and the namespace in `poop/transformers/elementtree_.py`, wired into `_registry.py`. Verify: every scenario of `specs/elementtree-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `ElementTree` in `no_import`'s sentence and answer an import from `xml` with its own sentence (design 6). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_elementtree.py`, and update `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py`, `test_iterator_protocol.py` and `test_python_attributes.py`. Verify: they pass.
- [x] 1.4 Write ADR 190. Add the *ElementTree* section to `README.md`, the module section, the reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate xml-elementtree --strict`. Verify: exit 0.
