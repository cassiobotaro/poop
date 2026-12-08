# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Ipaddress mirrors the ipaddress module`.

## 1. Ipaddress

- [x] 1.1 Add `poop/types/ipaddress_.py` (design 1, 2 and 3) and the namespace in `poop/transformers/ipaddress_.py`, wired into `_registry.py`; let `int` convert an address. Verify: every scenario of `specs/ipaddress-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Ipaddress` in `no_import`'s sentence and answer `import ipaddress` with its own sentence (design 4). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_ipaddress.py`, and update `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py` and `test_iterator_protocol.py`. Verify: they pass.
- [x] 1.4 Write ADR 261. Add the *Ipaddress* section to `README.md`, the `ipaddress` section, the `Ipaddress` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
