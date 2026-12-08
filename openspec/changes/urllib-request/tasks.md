# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Urllib.request reaches the network as Python does`.

## 1. Urllib.request, Urllib.error, Urllib.robotparser

- [ ] 1.1 Let `module_mirror` take a namespace and `Error` forward its names (design 2).
- [ ] 1.2 Add `poop/types/http_message.py` and `poop/types/urllib_request.py` (design 1 to 3), and the three attributes of `Urllib`. Verify: every scenario of `specs/urllib-request-type/spec.md` holds when run with `uv run poop` against a local server.
- [ ] 1.3 Add `tests/test_types/test_urllib_request.py` and `native_http_response`, and update `test_no_python_wording.py`, `test_python_attributes.py` and `test_iterator_protocol.py`. Verify: they pass.
- [ ] 1.4 Write ADR 172. Add the *Over the network* section to `README.md`, the `urllib.request` section and reference to `MIGRATION.md`, and the network to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [ ] 1.5 Run the gate and commit group 1.

## 2. Integration

- [ ] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [ ] 2.2 Run `openspec validate urllib-request --strict`. Verify: exit 0.
