# 151. Shlex is an injected class mirroring the shlex module

Date: 2026-12-08

## Status

Accepted

Amended by [335. A flag takes an int, as Python's do](0335-a-flag-takes-an-int-as-python-s-do.md)

## Context

ADRs 94 to 112 made a set of Python's modules injected mirrors; every other module is its own decision. A POOP program that reads a command typed by its user, a line of a configuration file with quoted values or the arguments of a script it prints for a shell has only `str.split`, which breaks `'my file.txt'` in two. `import shlex` is refused (ADR 9).

The project owner asked for `shlex` under the rules set for `Math` and amended by ADR 115: the module is a class, what is an attribute in Python is an attribute in POOP, and a message lives on a POOP type only when Python has a method of that type behind it. Python's `str` has no `split` that reads quotes and no `quote`, so the functions stay on the module.

`shlex.__all__` holds three functions, `split(s, comments=False, posix=True)`, `quote(s)` and `join(split_command)`, and the class `shlex`, a lexer a program reads one token at a time from a text or a stream, configured through a dozen attributes (`wordchars`, `whitespace`, `commenters`, `whitespace_split`, `punctuation_chars`) and able to follow `source` directives that open files. None of the module runs a command.

## Decision

`Shlex` is injected into every program beside the other mirrored names. It has no instances.

- `split`, `quote` and `join` are messages of the class, with `shlex`'s parameters: `Shlex.split("cp 'my file' dest")`, `Shlex.quote("it's")`, `Shlex.join(["rm", "my dir"])`. `split` answers a `list` of `str`s, `quote` and `join` a `str`.
- `join` takes any collection of `str`s, as Python's takes any iterable.
- `comments` and `posix` are `bool`s. CPython reads any value as a truth value; POOP has no truthiness.
- The `shlex` class is left out. `split` is that lexer run to the end with the settings a command line needs; a lexer read token by token, reconfigured through its attributes and able to open the files its `source` directive names, is a decision of its own, and POOP has no stream for it to read.

A wrong kind is refused in POOP's words (ADR 38): `#split expects a str, got a NoneType`, `#split's comments must be a bool, got an int`, `#join's split_command must hold strs, got an int`. CPython's sentence for a non-`str` in `join` comes from the regular expression `quote` runs and names neither. A text `split` cannot read keeps `shlex`'s sentence, `ValueError: No closing quotation` or `No escaped character`, which names the fault in the text and no construct POOP forbids. `Shlex.split(None)`, which CPython refuses as a `ValueError` because `None` once meant reading standard input, is a wrong kind in POOP, a `TypeError`.

## Consequences

- `import shlex` is answered with `import is forbidden — shlex is already in scope as Shlex, as in Shlex.split("cp 'my file' dest")`. The general sentence lists `Shlex` among the injected names.
- A program's own class named `Shlex` is refused as a shadow of an injected name.
- A function a later Python adds to `shlex.__all__` fails `tests/test_types/test_shlex.py` until POOP answers it.
- A Python program that drives `shlex.shlex` token by token has no POOP form; one that only splits rewrites to `Shlex.split`.
