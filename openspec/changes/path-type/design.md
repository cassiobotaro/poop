# Design

## 1. The injected name is the wrapper class

As `Decimal` (ADR 97): `NAMESPACE = {"Path": Path}`, where `Path` wraps a
native `pathlib.Path`. `PurePath`, `PurePosixPath`, `PureWindowsPath` and
`UnsupportedOperation` are class attributes. Python's properties become
messages under ADR 39; the owner's rule that constants are attributes does not
apply, since `pathlib` has no constants.

## 2. The confinement root

The root is `Path.cwd()` resolved when the program (or the REPL) starts; POOP
has no `chdir`, so it never moves. A guard runs before every native call that
touches the disk: `target.resolve(strict=False).is_relative_to(root)`, else
`PermissionError("… is outside the directory the program runs in")`. Paths a
directory listing answers (`iterdir`, `glob`, `walk`) are inside the root by
construction, but a symlink among them is checked again when used.

The guard is a fence against mistakes, not a security boundary: a symlink
swapped between the check and the call (TOCTOU) can escape it. The ADR says so.

Open question for the owner: confine to the current directory (recommended),
require a CLI flag, both, or no restriction.

## 3. The file object

`p.open()` answers `File`, wrapping the native `io` object. Text reads answer
`Str`, binary reads `Bytes`; iteration answers lines. It is a context manager
for `With`, as `Decimal.localcontext` is.

## 4. Errors

The five `OSError` subclasses are mirrored under `OSError`'s mirror, as ADR
34/35 mirror the builtins, and their sentences name the path in POOP's
wording.
