# Proposal

## Why

A POOP program that wants a record writes its `__init__`, `__repr__` and
comparisons by hand, and `import dataclasses` is refused (ADR 9). The project
owner asked for Python's `dataclasses` module, under the rule that POOP spells
what Python spells, and chose `@dataclass` as Python writes it, bare or called.

## What Changes

- **`@dataclass` is the one decorator a class takes**, bare or called with
  `dataclasses`' options. Any other decorator on a class is refused with
  `decorator @x is forbidden on a class — only @dataclass and @dataclass(...)
  are allowed`.
- **`dataclass`, `field`, `KW_ONLY` and `InitVar` are injected**, as `enum`'s
  names are, since a class body uses them.
- **`Dataclasses` is injected**, a class with no instances whose messages are
  the module's functions (`fields`, `asdict`, `astuple`, `replace`,
  `is_dataclass`, `make_dataclass`) and whose attributes are the rest of
  `dataclasses.__all__`.
- **Generated methods answer in POOP**: comparisons answer a POOP `bool`, the
  `repr` is also the `str`, a frozen instance raises
  `Dataclasses.FrozenInstanceError`, and an instance answers
  `replace(**changes)`.
- **`import dataclasses` is told where dataclasses is.** Every other import's
  sentence lists the five names.
- **New ADR 130.**
- **Docs**: `README.md` (a *Dataclasses* section), `MIGRATION.md` (the import
  row, the decorator row, a `dataclasses` section and a reference),
  `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `dataclasses-type`: the injected names, the decorator's effect and
  `Dataclasses`' functions.
- `no-decorator-validator`: which decorators a method and a class take.

### Modified Capabilities
- `no-import-validator`: the injected names in the sentence, and the
  `dataclasses` sentence.
