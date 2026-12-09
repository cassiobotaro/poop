# Design

The decision, its alternatives and its consequences are ADR 280
(`doc/adr/0280-cmd-builds-a-line-oriented-shell-from-a-program-s-class.md`).
This file keeps what is specific to the change.

## 1. `Cmd` is built like `Socketserver`

`poop/types/cmd_.py` holds a `@final` class `CmdModule(Object, name="Cmd")`
with `__slots__ = ()`, a `__new__` that refuses, and `Cmd` as a class
attribute. `poop/transformers/cmd_.py` holds `NAMESPACE = {"Cmd": CmdModule}`,
added to `_BINDING_SOURCES`.

## 2. A native twin runs the loop

`Cmd.Cmd.__init__` builds a `_NativeCmd`, a subclass of `cmd.Cmd` that holds
the program's instance. Its settings are properties that read the program's
instance; `__getattr__` answers a `do_*`, `help_*` or `complete_*` name the
program's class defines, wrapped to take native arguments and answer a native
value, with the docstring the program wrote; `get_names` lists the program's
class. Each hook is sent to the program's instance when its class overrides
it, and is Python's otherwise. The mirror's own hooks call `cmd.Cmd`'s method
on the native twin, so `super()` reaches Python's.

## 3. State Python writes

`lastcmd` and `intro`, which Python's loop sets on `self`, are held in the
mirror's slots and read through properties, since a POOP instance carries no
`__dict__` of its own. `cmdqueue` is a POOP `list` the native twin pops from.

## 4. Holding the class to the module

The test asserts `Cmd`'s messages are `cmd.__all__`, and drives shells from
`Io.StringIO` with `use_rawinput` false.
