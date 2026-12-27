# 155. Zipfile is an injected class mirroring the zipfile module

Date: 2026-12-08

## Status

Accepted

Amended by [156. Tarfile is an injected class mirroring the tarfile module](0156-tarfile-is-an-injected-class-mirroring-the-tarfile-module.md)

Amended by [346. Zipfile holds Path](0346-zipfile-holds-path.md)

## Context

ADR 111 let a POOP program reach the disk through `Path`, and ADRs 121, 151 and 152 mirrored the compressors of one stream. A program that packs files into a `.zip`, reads one it downloaded or lists what an archive holds has no spelling for it, and `import zipfile` is refused (ADR 9). `Shutil.make_archive` and `unpack_archive` (ADR 154) pack and unpack a whole tree, and no more.

The project owner asked for `zipfile` under the rules set for `Math` (ADR 94). `zipfile.__all__` holds five compression constants, the exceptions `BadZipFile` (also spelt `BadZipfile` and `error`) and `LargeZipFile`, `is_zipfile`, the classes `ZipFile` and `ZipInfo`, `PyZipFile`, which compiles Python modules into an archive, and `Path`, a pathlib-like view of an archive's members.

## Decision

`Zipfile` is injected into every program beside the other injected classes. It has no instances. It is built as `Sqlite3` is (ADR 136): the module's classes are POOP types reached as attributes of the class, built by calling them, and answering Python's methods.

- `ZipFile` takes an archive as a `str`, a `Path` or a `File` already open, with `zipfile`'s parameters. It answers `namelist`, `infolist`, `getinfo`, `read`, `open`, `write`, `writestr`, `mkdir`, `extract`, `extractall`, `testzip`, `printdir`, `setpassword` and `close`, and `comment` and `filename` are read-only attributes (ADR 114). A member opened is a binary `File`, as `Path.open` answers one. `With` closes the archive.
- `ZipInfo` is built by calling it or by `ZipInfo.from_file`. Its fields are read-only attributes and `is_dir` is a message. `CRC` is `None` on a `ZipInfo` no archive has written, where Python's read fails.
- A member is named by a `str` or a `ZipInfo`, and a password is a `bytes`.
- `is_zipfile` is a message of the class; the constants are `int` attributes; `BadZipFile` and `LargeZipFile` are mirrored under `Exception`, and `BadZipfile` and `error` are `BadZipFile`, as in Python.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111). `extractall` writes where the archive's names say, within the path given, as Python's does.

Left out:

- `PyZipFile`, which compiles Python source into the archive; a POOP program's source is not Python's.
- `zipfile.Path`, a second path type over the same members, which `ZipFile`'s messages already read and write.
- Assigning a `ZipInfo`'s fields or a `ZipFile`'s `comment`. A library value's attributes are read, not assigned, in POOP (ADR 114).

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks. `zipfile`'s own sentences, `File is not a zip file`, `There is no item named 'nope' in the archive`, pass through as their mirrors. `open`'s mode is checked before `zipfile` reads it, since CPython's refusal names the call (`open() requires mode "r" or "w"`).

## Consequences

- `import zipfile` is answered with `import is forbidden — zipfile is already in scope as Zipfile, as in Zipfile.ZipFile("a.zip")`. The general sentence lists `Zipfile` among the injected names.
- A program's own class named `Zipfile` is refused as a shadow of an injected name.
- A program cannot set a member's date or compression through its `ZipInfo` after building it; `ZipInfo(name, date_time)` and `writestr`'s `compress_type` cover the common cases.
- `tests/test_types/test_zipfile.py` holds `Zipfile` to `zipfile.__all__` less `PyZipFile` and `Path`: a name a later Python adds fails it until `Zipfile` answers it.
