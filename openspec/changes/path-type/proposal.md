# Proposal

## Why

A POOP program has no way to read or write a file. Its only channels are
`"prompt".input()` and `obj.print()`; `open` is refused by `no_open`, and
`import pathlib` by `no_import` (ADR 9). `MIGRATION.md` lists `open(...)`,
`pathlib` and `io` under *What has no recipe*, and ADR 100 left `json.load`
and `json.dump` out for the same reason.

The project owner chose to give POOP file I/O through `pathlib`'s `Path`, the
whole of it, not only the pure path manipulation. That reverses a standing
non-goal, so the change also decides how far a program may reach on disk.

## What Changes

- **`Path` is injected into every program**, beside the other injected
  names. It is the class of concrete paths, as `pathlib.Path` is:
  `Path("data") / "in.txt"`, `Path.cwd()`, `Path.home()`.
- **A path answers every public method of Python's `Path`** under its name
  and parameters: the pure ones (`joinpath`, `with_name`, `with_suffix`,
  `with_stem`, `relative_to`, `is_relative_to`, `full_match`, `match`,
  `as_posix`, `as_uri`, `is_absolute`) and the ones that reach the disk
  (`exists`, `is_file`, `is_dir`, `stat`, `read_text`, `write_text`,
  `read_bytes`, `write_bytes`, `open`, `iterdir`, `glob`, `rglob`, `walk`,
  `mkdir`, `touch`, `unlink`, `rmdir`, `rename`, `replace`, `copy`, `move`,
  `resolve`, `absolute`, `samefile`, …).
- **Python's properties are messages** (ADR 39): `p.name()`, `p.suffix()`,
  `p.stem()`, `p.parent()`, `p.parents()`, `p.parts()`, `p.anchor()`,
  `p.suffixes()`.
- **`p.open(...)` answers a file object**, a new wrapper type entered with
  `With` and answering `read`, `readline`, `readlines`, `write`,
  `writelines`, `seek`, `tell`, `flush`, `close` and iteration (`do:`).
  The builtin `open` stays refused; `no_open` points to `Path(p).open()`.
- **Disk access is confined to the directory the program starts in.** Every
  method that reaches the disk resolves its path (and a second path, for
  `rename`, `replace`, `copy`, `move`, `hardlink_to`, `samefile`) and answers
  `PermissionError` when it falls outside that root: an absolute path
  elsewhere, `..`, or a symlink that leads out. Pure methods are never
  refused, so `Path.home()` answers a path; reading under it is refused.
- **The `OSError` subtree a file operation raises is mirrored**:
  `FileNotFoundError`, `FileExistsError`, `PermissionError`,
  `IsADirectoryError`, `NotADirectoryError`, plus `pathlib`'s
  `UnsupportedOperation` as `Path.UnsupportedOperation`. ADR 79 kept `OSError`
  only as `TimeoutError`'s parent; this extends it.
- **`PurePath`, `PurePosixPath` and `PureWindowsPath` are attributes of
  `Path`**, for code that manipulates paths of another system.
- **`import pathlib`** is refused with `import is forbidden — pathlib is
  already in scope as Path, as in Path("data.txt")`.
- **`Json.dump` and `Json.load`** are not added here; with a file object they
  become possible and are left for a follow-up.

## Capabilities

### New Capabilities

- `path-type`: `Path`, its class-side names, the file object and the
  confinement root.

### Modified Capabilities

- `no-import-validator`: the `pathlib` sentence.
- `exception-mirrors`: the five `OSError` subclasses.

## Impact

- Supersedes the "no file I/O" stance in `AGENTS.md` and `MIGRATION.md` with
  a new ADR (number taken when the change lands; 98 to 104 are in flight).
- Shared files touched by concurrent module threads: `_registry.py`,
  `exceptions.py`, `no_import.py`, `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `tests/test_namespace.py`.
