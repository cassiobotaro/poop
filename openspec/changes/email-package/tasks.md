# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Email mirrors the email package`.

## 1. Email

- [ ] 1.1 Add `poop/types/email_.py` (design 1 to 5) and the namespace in `poop/transformers/email_.py`, wired into `_registry.py`. Verify: every scenario of `specs/email-type/spec.md` holds when run with `uv run poop`.
- [ ] 1.2 Name `Email` in `no_import`'s sentence and answer an import from `email` with its own sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [ ] 1.3 Add `tests/test_types/test_email.py`, and update the sweeps. Verify: they pass.
- [ ] 1.4 Write ADR 191 and the docs. Verify: every snippet added prints what the doc shows.
- [ ] 1.5 Run the gate and commit group 1.

## 2. Integration

- [ ] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [ ] 2.2 Run `openspec validate email-package --strict`. Verify: exit 0.
