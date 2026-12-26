# 197. Cmd builds a line-oriented shell from a program's class

Date: 2026-12-09

## Status

Accepted

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

A Python program that reads commands from a prompt, one per line, subclasses `cmd.Cmd`: each command is a method named `do_` and the command's word, its help is the method's docstring or a `help_` method, and `cmdloop` reads, dispatches and repeats until a command answers a true value. `import cmd` is refused (ADR 9). The project owner asked for `cmd` to be mirrored.

ADRs 146 and 175 let a program subclass a handler that a server builds. A `Cmd` is different: the program builds its own instance and sends it `cmdloop`. Python's loop finds a command by `getattr(self, "do_" + word)`, lists them by `dir(self.__class__)` and calls the hooks (`default`, `emptyline`, `precmd`, `postcmd`, `preloop`, `postloop`, ...) on `self`. A POOP method is a `message` descriptor that wraps its answer in a block, and POOP's values are its own wrappers, so Python's loop cannot be handed a POOP object as its `self`.

## Decision

`Cmd` is injected into every program beside the other injected classes. It has no instances, and holds `cmd.__all__`, which is `Cmd` alone: a program writes `class Shell(Cmd.Cmd)`.

- `Cmd.Cmd(completekey="tab", stdin=None, stdout=None)` builds a shell. `stdin` and `stdout` are files opened as text, such as `Io.StringIO`, and read back as the same objects; none is the terminal.
- Each `Cmd` holds a native subclass of `cmd.Cmd`, and the loop is Python's own. That native object reads `prompt`, `identchars`, `ruler`, `intro`, `doc_leader`, `doc_header`, `misc_header`, `undoc_header`, `nohelp` and `use_rawinput` off the program's instance, so a class attribute and an instance's own attribute are both seen, as in Python.
- A line's command is looked up on the program's class: its `do_*`, `help_*` and `complete_*` methods are what Python finds, with the docstring the program wrote, and the rest of the line reaches the method as a `str`. A command that answers a true value ends the loop.
- `onecmd`, `emptyline`, `default`, `precmd`, `postcmd`, `preloop`, `postloop`, `completedefault` and `do_help` are sent to the program's instance when its class overrides them; `super()` reaches Python's.
- A `Cmd` also answers `cmdloop(intro=None)`, `parseline` and `columnize`, and reads `lastcmd`, `intro`, `cmdqueue`, `completekey`, `stdin` and `stdout` as attributes. `cmdqueue` is a `list` the program appends lines to.

Left out: `PROMPT` and `IDENTCHARS`, which are not in `cmd.__all__` and are `Cmd.Cmd`'s `prompt` and `identchars`; `complete`, `completenames` and `get_names`, which readline calls and a program does not.

## Consequences

- `import cmd` is answered with `import is forbidden — cmd is already in scope as Cmd, as in class Shell(Cmd.Cmd)`. The general sentence lists `Cmd`.
- A POOP program reads lines from the terminal through `cmdloop`, with readline's editing and completion when `use_rawinput` is true, as in Python.
- An error raised in a command ends the loop and reaches the program, as in Python.
- `tests/test_types/test_cmd.py` holds `Cmd` to `cmd.__all__` and drives shells from `Io.StringIO`.
