# 282. Pickletools is an injected class mirroring the pickletools module

Date: 2026-12-09

## Status

Accepted

## Context

`Pickle` (ADR 239) writes and reads pickles, and a program that is handed one has no way to see what it holds without loading it, which runs whatever the pickle names. Python's `pickletools` reads a pickle opcode by opcode without loading it. `import pickletools` is refused (ADR 9).

The project owner asked for the standard library modules that fit POOP and were still left out, `pickletools` among them, under the rules set for `Math` (ADR 94). `pickletools.__all__` holds three names:

- `dis(pickle, out=None, memo=None, indentlevel=4, annotate=0)` prints one line per opcode, to `out` or the standard output. `memo` is a `dict` that carries the memo of one pickle into the next call.
- `genops(pickle)` is a generator of `(opcode, arg, pos)` triples, where `opcode` is an `OpcodeInfo`, an object that describes the opcode: its name, its code, the protocol that brought it.
- `optimize(p)` answers the pickle with its unused `PUT` opcodes taken out.

`pickle` is a `bytes` or a binary file. POOP has no `yield` (ADR 9), and no `OpcodeInfo` a program could read.

## Decision

`Pickletools` is injected into every program beside the other injected classes. It has no instances. It is built as `Keyword` is (ADR 270): the module's functions are messages of the class.

- `dis(pickle, out=None, indentlevel=4, annotate=0)` prints what Python prints. `out` is a file opened as text, such as `Io.StringIO`, or none.
- `genops(pickle)` answers a `list` of `(name, arg, pos)` tuples. `name` is the opcode's name, a `str`, which is what a program reads from an `OpcodeInfo`; `arg` is the opcode's argument as a POOP value; `pos` an `int`.
- `optimize(p)` answers a `bytes`.

`pickle` is a `bytes`, as `Pickle.dumps` answers, and never a file: a program that has a pickle on disk reads it with `Path.read_bytes`. `dis` has no `memo`: what it holds is Python's objects, and a program has nothing to do with it but hand it to the next call.

A pickle that `pickletools` cannot read is refused as a `ValueError` with `pickletools`' sentence, which names the pickle and never a call: `Pickletools.dis(b"")` answers `pickle exhausted before seeing STOP`. A value of the wrong kind is refused in POOP's words, naming the message (ADR 38).

## Consequences

- `import pickletools` is answered with `import is forbidden — pickletools is already in scope as Pickletools, as in Pickletools.dis(Pickle.dumps(xs))`. The general sentence lists `Pickletools`.
- A program's own class named `Pickletools` is refused as a shadow of an injected name.
- Reading a pickle with `Pickletools` never loads it: no class the pickle names is looked up or built.
- `tests/test_types/test_pickletools.py` holds `Pickletools` to `pickletools.__all__`.
