# Design

## 1. The injected name is the wrapper class

As `Decimal` (ADR 97): `NAMESPACE = {"Path": Path}`, where `Path` wraps a
native `pathlib.Path`. `PurePath`, `PurePosixPath`, `PureWindowsPath` and
`UnsupportedOperation` are class attributes. Python's properties are
read-only `@property` attributes, under the owner's rule that a data attribute
in Python is an attribute in POOP; real methods stay messages.

## 2. No confinement

The owner chose unrestricted access, as in Python: no root, no guard, and no
CLI flag. A method that reaches the disk calls the native one directly. A
confinement to the current directory, a CLI flag, and both together were
weighed and declined; the ADR names them.

## 3. The file object

`p.open()` answers `File`, wrapping the native `io` object. Text reads answer
`Str`, binary reads `Bytes`; iteration answers lines. It is a context manager
for `With`, as `Decimal.localcontext` is.

## 4. Errors

The five `OSError` subclasses are mirrored under `OSError`'s mirror, as ADR
34/35 mirror the builtins, and their sentences name the path in POOP's
wording.
