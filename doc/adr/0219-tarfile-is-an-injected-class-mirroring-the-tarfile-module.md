# 219. Tarfile is an injected class mirroring the tarfile module

Date: 2026-12-08

## Status

Accepted

Amends [218. Zipfile is an injected class mirroring the zipfile module](0218-zipfile-is-an-injected-class-mirroring-the-zipfile-module.md)

## Context

ADR 218 mirrored `zipfile`. A program that packs a tree into a `.tar.gz`, unpacks a release it downloaded or lists what a tar archive holds has no spelling for it, and `import tarfile` is refused (ADR 9). `Shutil.make_archive` and `unpack_archive` (ADR 217) pack and unpack a whole tree, and no more.

The project owner asked for `tarfile` under the rules set for `Math` (ADR 94). `tarfile.__all__` holds the classes `TarFile` and `TarInfo`, `open` and `is_tarfile`, the format and encoding constants, `TarError` and its subclasses, the six `FilterError`s of Python 3.12's extraction filters, the three filters themselves, and `main`, the command line of `python -m tarfile`.

A `TarInfo` is built empty and then filled in: Python's own documentation adds a member by setting its `size`, `mtime` and `mode` before `addfile`. ADR 218 made `ZipInfo`'s fields read-only, citing ADR 115, but ADR 115 makes an attribute assignable where Python assigns it, and Python assigns both records' fields.

## Decision

`Tarfile` is injected into every program beside the other injected classes. It has no instances. It is built as `Zipfile` is (ADR 218): the module's classes are POOP types reached as attributes of the class, built by calling them, and answering Python's methods.

- `Tarfile.open` takes `tarfile.open`'s parameters, and its mode chooses the compression (`"w:gz"`, `"r:*"`, `"w|xz"`). It answers a `TarFile`. `Tarfile.TarFile` builds one directly over an uncompressed archive and refuses a compressed mode, pointing at `Tarfile.open`. `With` closes either.
- `TarFile` answers `getmember`, `getmembers`, `getnames`, `next`, `list`, `extractfile`, `extract`, `extractall`, `add`, `addfile`, `gettarinfo` and `close`, and `name` is an attribute. A member read as a stream is a binary `File`, as `Path.open` answers one, or `None` for a member that is not a file.
- `extract`'s and `extractall`'s `filter` is a filter's name (`"data"`) or a block over a `TarInfo` and a path; `add`'s `filter` is a block over a `TarInfo` that answers it, changed or not, or `None` to leave the member out. The three filters are messages of the class.
- `TarInfo` is built by calling it. Its fields (`name`, `size`, `mtime`, `mode`, `type`, `linkname`, `uid`, `gid`, `uname`, `gname` and the rest) are attributes, read and assigned as Python's are (ADR 115): an assignment is checked for its kind, `info.size = "big"` answers `TypeError: #TarInfo's size must be an int, got a str`. It answers `replace`, `get_info`, `tobuf` and the `is*` messages.
- The exceptions are mirrored under `Exception`, as `tarfile` derives them. The filter errors are built from a sentence, as every other exception is, where Python builds them from a member and a path.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111).

This amends ADR 218: a `ZipInfo`'s fields and a `ZipFile`'s `comment` are assigned as Python's are, with the same check of their kind. The rest of ADR 218 stands.

Left out:

- `main`, the command line of `python -m tarfile`; POOP has no module to run.
- `TarFile`'s `tarinfo`, `fileobject` and `extraction_filter` hooks, which take Python classes a subclass supplies.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks. `tarfile`'s own sentences, `unknown compression type 'nope'`, `'../up' would be extracted to '/tmp/up', which is outside the destination`, pass through as their mirrors.

## Consequences

- `import tarfile` is answered with `import is forbidden — tarfile is already in scope as Tarfile, as in Tarfile.open("a.tar.gz")`. The general sentence lists `Tarfile` among the injected names.
- A program's own class named `Tarfile` is refused as a shadow of an injected name.
- A program builds a member's record as Python's documentation shows, and a `ZipInfo` can now carry a date or compression set after it is built.
- `poop/types/_field.py` holds the assignable field both records use, so a later record type with fields Python assigns reuses it.
- `tests/test_types/test_tarfile.py` holds `Tarfile` to `tarfile.__all__` less `main`: a name a later Python adds fails it until `Tarfile` answers it.
