# Design

The decision, its alternatives and its consequences are ADR 182
(`doc/adr/0182-argparse-is-an-injected-class-mirroring-the-argparse-module.md`).
This file keeps what is specific to the change.

## 1. The program's arguments

`main` takes a trailing `args` list and `ignore_unknown_options`, so an option
`poop` does not know lands in it, and `--` ends `poop`'s own. With `-c`, the
word typer read as the file is the first argument. `_program_argv` sets
`sys.argv` to `[name, *args]` for the run and puts the process's back, where
`name` is the file, `-c` or `-`. `argparse` reads both: the arguments and the
`prog` it names in the usage.

## 2. Wrappers

A POOP `ArgumentParser`, group, `Action` and `SubParsersAction` hold the native
object. `add_argument`'s keywords go through one table: `type` becomes a
native function that sends the block the `Str` and answers `to_python` of the
result, named after the class (`int`) or `block` for `argparse`'s `invalid int
value`; `action` is a name or the native class behind
`Argparse.BooleanOptionalAction`; the rest cross with `to_python`.

## 3. Namespace

`Namespace` holds a native `argparse.Namespace`; `__getattr__` and
`__setattr__` read and write its values through the bridge, so a value is a
POOP value however `argparse` stored it.

## 4. Exceptions and the exit

`ArgumentError` and `ArgumentTypeError` are mirrors built under `Exception`'s,
registered in `NATIVE_TO_POOP`. A native `ArgumentError` is re-raised as the
mirror with its whole sentence. `SystemExit` from `argparse` is left alone:
the executor reports `Exception`s only, so it ends the run and the CLI exits
with its status.
