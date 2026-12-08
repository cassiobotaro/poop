# Proposal

## Why

ADR 221 mirrored `contextlib`'s managers and left `AsyncExitStack` for a later
change. A POOP program that holds several asynchronous resources, such as an
`Async.Lock()` and an `Async.timeout(delay)`, has no way to release them
together.

## What Changes

- **`Contextlib.AsyncExitStack`** is built by calling it and entered with
  `AsyncWith`. It answers `ExitStack`'s messages, and `enter_async_context`,
  `push_async_exit`, `push_async_callback` and `aclose`, which answer
  coroutines.
- **A pushed block that answers no coroutine is refused in POOP's words**,
  naming the message.
- **New ADR 250**, amending ADR 221.
- **Docs**: `README.md` (the *Contextlib* section), `MIGRATION.md` (the
  `contextlib` section and the `Contextlib` reference).

## Capabilities

### Modified Capabilities
- `contextlib-type`: `AsyncExitStack` joins the managers.

## Impact

- Code: `poop/types/contextlib_.py`.
- Tests: `tests/test_types/test_contextlib.py`, `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `doc/adr/0250-contextlib-async-exit-stack-is-entered-with-asyncwith.md`.

## Out of scope

- **`aclosing`.** POOP has no async generator for it to close.
