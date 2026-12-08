# Proposal

## Why

A POOP program that reports what it runs on, the system, the machine or the
Python version, has no way to ask, and `import platform` is refused (ADR 9).
The project owner asked for `platform` under the rules set for `Math`
(ADR 94).

## What Changes

- **`Platform` is injected into every program**, beside the other injected
  classes, and has no instances: `Platform()` answers `Platform has no
  instances — send its functions to the class, as in Platform.system()`.
- **The queries every system answers are reached through `Platform`**, under
  `platform`'s names and with its parameters, as ADR 269 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import platform` is told where platform is**: `import is forbidden —
  platform is already in scope as Platform, as in Platform.system()`. Every
  other import's sentence lists `Platform`.
- **New ADR 269.**
- **Docs**: `README.md` (a *Platform* section), `MIGRATION.md` (the import row,
  a `platform` section and a `Platform` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `platform-type`: the injected `Platform` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Platform`, and `import platform`
  names `Platform`.

## Impact

- Code: `poop/types/platform_.py`, `poop/transformers/platform_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_platform.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0269-platform-is-an-injected-class-mirroring-the-platform-module.md`.

## Out of scope

- **`architecture` and `libc_ver`**, which read a binary or run a program on it.
- **The queries of one other system**: `win32_ver`, `win32_edition`,
  `win32_is_iot`, `mac_ver`, `ios_ver`, `android_ver`.
- **`system_alias`**, `platform`'s own helper, and the answer classes
  `uname_result`, `AndroidVer` and `IOSVersionInfo`.
