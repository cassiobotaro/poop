# Tasks

## 1. `docs: the README names the standard library, doc/stdlib.md shows it`

- [x] 1.1 Move every section from *Math* through *Mmap*, and *Async methods* past its first example, into `doc/stdlib.md`, rewriting relative links for `doc/`. Verify: every relative link in `doc/stdlib.md` resolves.
- [x] 1.2 Write the README's *Batteries included* section and table, running its `Math` program and `import math` refusal. Verify: the output shown is the output printed.
- [x] 1.3 Add the table-versus-sections test to `tests/test_doc_counts.py`. Verify: `uv run pytest tests/test_doc_counts.py --no-cov` passes.
- [x] 1.4 Write ADR 292 and point `AGENTS.md`, `CONTRIBUTING.md` and `openspec/config.yaml` at `doc/stdlib.md`.
- [x] 1.5 Run the gate: `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest`.
