# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Ssl mirrors the verifying part of ssl`.

## 1. Ssl

- [x] 1.1 Add `poop/types/ssl_.py` (design 1 to 3) and the namespace in `poop/transformers/ssl_.py`, wired into `_registry.py`. Verify: every scenario of `specs/ssl-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Take a context in every TLS client, and add `HTTPSServer` and `ThreadingHTTPSServer`. Verify: `specs/http-package-type` and `specs/http-server-type` scenarios.
- [x] 1.3 Name `Ssl` in `no_import`'s sentence and answer `import ssl` with its own sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.4 Add `tests/test_types/test_ssl.py` and the test certificates, and update the client tests, `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.5 Write ADR 276. Add the *Ssl* section to `README.md` and fix the sentences that said the clients take no context; add the `ssl` section, the `Ssl` reference and the import row to `MIGRATION.md`, and update its client rows; add the name and the network sentence to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.6 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate ssl-module --strict`. Verify: exit 0.
