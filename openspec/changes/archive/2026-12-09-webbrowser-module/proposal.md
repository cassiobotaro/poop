# Proposal

## Why

A program that served a page or wrote one has no way to show it in the user's
browser, and `import webbrowser` is refused (ADR 9). The project owner asked
for the standard library modules that fit POOP and were still left out,
`webbrowser` among them, under the rules set for `Math` (ADR 94).

## What Changes

- **`Webbrowser` is injected into every program**, beside the other injected
  classes, and has no instances.
- **`open`, `open_new`, `open_new_tab`, `get` and `register` are messages of
  `Webbrowser`**, and `Error` an attribute. `get` answers a `BaseBrowser`.
- **`register` takes a browser `get` answered**, never a class.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import webbrowser` is told where webbrowser is.** Every other import's
  sentence lists `Webbrowser`.
- **New ADR 286.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `webbrowser-type`: the injected `Webbrowser` class and the browsers it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Webbrowser`, and `import
  webbrowser` names `Webbrowser`.

## Impact

- Code: `poop/types/webbrowser_.py`, `poop/transformers/webbrowser_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_webbrowser.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADR 286.

## Out of scope

- **A browser class of the program's own**, which `register` would build.
