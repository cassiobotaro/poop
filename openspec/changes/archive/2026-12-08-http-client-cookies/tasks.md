# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Http holds http.client and http.cookies`.

## 1. Http, Http.client, Http.cookies

- [x] 1.1 Add `poop/types/http_errors.py` and map `http.client.HTTPException` to its mirror in `urllib_request._mirrored` (design 1 and 2).
- [x] 1.2 Add `poop/types/http_client.py`, `poop/types/http_cookies.py` and `Http` in `poop/types/http_.py`; inject `Http` and update the `no_import` sentences. Verify: every scenario of `specs/http-package-type/spec.md` holds when run with `uv run poop` against a local server.
- [x] 1.3 Add `tests/test_types/test_http_client.py` and `tests/test_types/test_http_cookies.py`, and update `test_no_python_wording.py`, `test_python_attributes.py`, `test_namespace.py` and `test_no_import.py`. Verify: they pass.
- [x] 1.4 Write ADR 173. Add the `Http` section to `README.md`, the `http.client` and `http.cookies` section and reference to `MIGRATION.md`, and `Http` to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate http-client-cookies --strict`. Verify: exit 0.
