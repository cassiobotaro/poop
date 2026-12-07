# Tasks

Group 1 is one commit, `fix(types): a block answers block as its class name`.

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. The name

- [ ] 1.1 Change `name="function"` to `name="block"` on `Block` and `_MethodBlock` in `poop/types/block.py`. Verify: `uv run pytest --no-cov` fails only on the tests that assert `function`.
- [ ] 1.2 Update those tests, and add one per scenario of `specs/method-blocks/spec.md` and the two block scenarios of `specs/does-not-understand/spec.md`. Verify: they pass.
- [ ] 1.3 Write ADR 92, amending ADR 14, and add the *Amends* line under ADR 92's status. Verify: `git status --short doc/adr` shows one added file.
- [ ] 1.4 Update `MIGRATION.md` where it names a block's class. Verify: `git grep -n "function" MIGRATION.md` names no block's class.
- [ ] 1.5 Run the gate and commit group 1.

## 2. Integration

- [ ] 2.1 Run `openspec validate block-answers-block --strict`. Verify: exit 0.
