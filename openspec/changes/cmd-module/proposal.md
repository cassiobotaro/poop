# Proposal

## Why

A POOP program cannot build a line-oriented shell, a prompt that reads one
command per line: `import cmd` is refused (ADR 9). The project owner chose to
mirror `cmd`, with commands as `do_*` methods, as in Python.

## What Changes

- **`Cmd` is injected into every program**, beside the other injected
  classes, and has no instances. It holds `Cmd.Cmd`, `cmd.__all__`.
- **A program subclasses `Cmd.Cmd`** and answers `do_*`, `help_*` and
  `complete_*` methods; `cmdloop` runs Python's own loop over them.
- **The hooks** (`onecmd`, `emptyline`, `default`, `precmd`, `postcmd`,
  `preloop`, `postloop`, `completedefault`, `do_help`) are sent to the
  program's instance when its class overrides them.
- **`import cmd` is told where cmd is**. Every other import's sentence lists
  `Cmd`.
- **New ADR 280**.
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `cmd-type`: the injected `Cmd` class and the shell a program builds from it.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Cmd`, and `import cmd` names
  `Cmd`.

## Impact

- Code: `poop/types/cmd_.py`, `poop/transformers/cmd_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_cmd.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0280-cmd-builds-a-line-oriented-shell-from-a-program-s-class.md`.

## Out of scope

- **`cmd.PROMPT` and `cmd.IDENTCHARS`**, outside `cmd.__all__`.
- **`complete`, `completenames` and `get_names`**, which readline calls and a
  program does not.
