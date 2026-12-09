# Proposal

## Why

A program that hands work from one part to another outside a coroutine has no
queue that counts tasks done or refuses a put past a bound, and `import queue`
is refused (ADR 9). The project owner asked for the standard library modules
that fit POOP and were still left out, `queue` among them, under the rules set
for `Math` (ADR 94).

## What Changes

- **`Queue` is injected into every program**, beside the other injected
  classes, and has no instances. It holds `queue.__all__`.
- **The four queues answer Python's messages**, and hold POOP values untouched.
- **No message waits**, since POOP has no threads: an empty `get` raises
  `Queue.Empty` at once, a full `put` raises `Queue.Full`, and `join` with a
  task undone is a `RuntimeError`.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import queue` is told where queue is.** Every other import's sentence
  lists `Queue`.
- **New ADR 284.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `queue-type`: the injected `Queue` class and the queues it builds.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Queue`, and `import queue` names
  `Queue`.

## Impact

- Code: `poop/types/queue_.py`, `poop/transformers/queue_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_queue.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADR 284.

## Out of scope

- **Waiting.** Nothing in POOP could end a wait but the clock.
