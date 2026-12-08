# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Http.server serves requests through a program's handler class`.

## 1. Http.server

- [x] 1.1 Add `poop/types/http_server.py` (design 1) and `server` to `Http`. Verify: every scenario of `specs/http-server-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Add `tests/test_types/test_http_server.py`, and update `test_no_python_wording.py` and `test_python_attributes.py`. Verify: they pass.
- [x] 1.3 Write ADR 200. Add *Serving requests* to `README.md`, the `http.server` section and reference to `MIGRATION.md`, and the server to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.4 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate http-server --strict`. Verify: exit 0.
