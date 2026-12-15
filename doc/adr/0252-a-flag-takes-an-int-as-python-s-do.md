# 252. A flag takes an int, as Python's do

Date: 2026-12-13

## Status

Accepted

Amends [110. Base64 is an injected class mirroring the base64 module](0110-base64-is-an-injected-class-mirroring-the-base64-module.md)

Amends [132. Html is an injected class mirroring the html module](0132-html-is-an-injected-class-mirroring-the-html-module.md)

Amends [133. Shlex is an injected class mirroring the shlex module](0133-shlex-is-an-injected-class-mirroring-the-shlex-module.md)

Amends [135. Pprint is an injected class mirroring the pprint module](0135-pprint-is-an-injected-class-mirroring-the-pprint-module.md)

Amends [149. Binascii is an injected class mirroring the binascii module](0149-binascii-is-an-injected-class-mirroring-the-binascii-module.md)

Amends [150. Mimetypes is an injected class mirroring the mimetypes module](0150-mimetypes-is-an-injected-class-mirroring-the-mimetypes-module.md)

Amends [186. Platform is an injected class mirroring the platform module](0186-platform-is-an-injected-class-mirroring-the-platform-module.md)

Amends [218. Tempfile.mkstemp answers a descriptor and a path](0218-tempfile-mkstemp-answers-a-descriptor-and-a-path.md)

## Context

About thirty mirrors refused an `int` where the module takes a flag: `Json.dumps([1], sort_keys=1)` answered `#dumps's sort_keys must be a bool, got an int`, and so did `Threading.Lock().acquire(1)`, `Subprocess.run(["ls"], shell=1)` and `Html.escape("<", quote=1)`. Python takes every one of them. A `bool` parameter of the standard library takes an `int`: Argument Clinic's `bool` converters accept one, and a function written in Python only asks whether its argument is true. Programs carried over from Python pass `1` and `0` for flags, and `Os`'s `follow_symlinks` already took them (ADR 248).

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A flag refused for being an `int` is a guard beyond that.

## Decision

A flag takes an `int` as well as a `bool`, an `IntEnum` member included, and reads it as Python does: zero is false and any other number true. One helper, `as_flag` in `poop/types/_unwrap.py`, answers the flag's truth or `None`, and each mirror's own helper refuses `None` in its own words, so the refusals keep their sentences.

Another kind is still refused: `Json.dumps([1], sort_keys="yes")` answers `#dumps's sort_keys must be a bool, got a str`. Some of Python's functions read any value as a truth value and some refuse what is not an `int`; refusing the rest keeps one rule for every mirror, and no Python program that passes an `int` or a `bool` is refused.

`Boolean`'s own `xor` and `eqv`, the Smalltalk messages, still take only a `Boolean` (ADR 47 keeps `Boolean` outside `Int`), and `Multiprocessing.Value`'s `lock` keeps ADR 251's rule.

## Consequences

`sort_keys=1`, `daemon=1`, `blocking=0`, `shell=1` and the other flags of the mirrors run as they do in Python. A test of a wrong flag now passes a `str`. A string where Python would read its truth, as `Html.escape("<", quote="yes")`, is still refused.
