# 174. Ftplib is an injected class mirroring the ftplib module

Date: 2026-12-08

## Status

Accepted

Amended by [206. A refusal spells none, a file opened as text or bytes, and a list of strs](0206-a-refusal-spells-none-a-file-opened-as-text-or-bytes-and-a-list-of-strs.md)

Amended by [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

## Context

A POOP program that moves files over FTP has no client: `import ftplib` is refused (ADR 9). ADRs 171, 172 and 173 brought the mail clients in, with the network reached as in Python (ADR 139).

`ftplib.__all__` holds `FTP`, `FTP_TLS`, four exceptions and `all_errors`, the tuple `(Error, OSError, EOFError)` a program catches every failure of a session with. A transfer hands each block or line to a callback, or reads what it stores from a file opened as binary. `ntransfercmd`, `transfercmd`, `makeport` and `makepasv` answer sockets or the address of one, which POOP has no type for. `FTP_TLS` takes an `ssl` context, which POOP does not mirror.

## Decision

`Ftplib` is injected into every program beside the other injected classes. It has no instances.

- `FTP(host="", user="", passwd="", acct="", timeout=None, source_address=None, *, encoding="utf-8")` connects and logs in as Python's does when given a host and a user; `connect` and `login` do it later. `FTP_TLS` takes `context` as none only, as `HTTPSConnection` does (ADR 140), and answers `auth`, `prot_p`, `prot_c` and `ccc`.
- Every other method is a message under its name with Python's parameters: `getwelcome`, `set_debuglevel`, `set_pasv`, `acct`, `abort`, `sendcmd`, `voidcmd`, `retrbinary`, `retrlines`, `storbinary`, `storlines`, `nlst`, `dir`, `mlsd`, `rename`, `delete`, `cwd`, `size`, `mkd`, `rmd`, `pwd`, `quit` and `close`. A reply is a `str`, as in Python.
- A callback is a block, sent each block as `bytes` or each line as `str`. A file to store is a `File` opened as binary, from `Path.open("rb")` or `Io.BytesIO`. `dir` takes a block as its last argument, as Python takes a callable there. `mlsd` answers a `list` of `(name, facts)` tuples, where Python answers a generator.
- `host`, `port`, `welcome`, `encoding` and `passiveserver` are attributes (ADR 114).
- A session is a context manager for `With`, which sends `QUIT` when the body ends.
- `Error` and its four subclasses are mirrored in Python's tree, `Error` under `Exception`. `all_errors` is a `tuple` of `Error`, `OSError` and `EOFError`, which `except_` takes as it takes any tuple of classes.
- `FTP_PORT` is an attribute of `Ftplib`.

Left out: `ntransfercmd`, `transfercmd`, `makeport`, `makepasv`, `sendport` and `sendeprt`, which hand out or need a socket or its address.

A wrong kind is refused in POOP's words, naming the message: `ftp.storbinary("STOR a", "x")` answers `#storbinary's fp must be a File opened as binary, got a str`.

## Consequences

- `import ftplib` is answered with `import is forbidden — ftplib is already in scope as Ftplib, as in Ftplib.FTP("ftp.example.com")`. The general sentence lists `Ftplib`.
- A POOP program reads and writes files, with no guard, on any server the user running it can reach.
- `tests/test_types/test_ftplib.py` holds `Ftplib` to `ftplib.__all__` and runs every transfer against a server on the loopback address, over a passive data line.
