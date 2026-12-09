# 171. Urllib is an injected class and urllib.parse its attribute

Date: 2026-12-08

## Status

Accepted

Amended by [172. Urllib.request reaches the network as Python does](0172-urllib-request-reaches-the-network-as-python-does.md)

## Context

A POOP program that reads the parts of a URL, builds a query string or quotes a path does it by hand, and `import urllib` is refused (ADR 9). The project owner asked for Python's `urllib` and `http` packages.

`urllib` is a package of four modules. `parse` splits, joins and quotes URLs and never reaches the network. `request`, `error` and `robotparser` open connections, and would be POOP's first access to the network; that is a decision of its own.

ADR 94 made a module an injected class with its functions as messages, and later ADRs did the same for other modules. `urllib` differs in being a package: a Python program reads its modules as attributes, `urllib.parse.quote(s)`, or imports from one, `from urllib.parse import quote`. A class per module named after the dotted path (`UrllibParse`) would be a spelling no Python program uses, and injecting every function of `urllib.parse` under its own name would add twenty-one names to every program.

`urllib.parse`'s results are named tuples whose fields are attributes, and whose `username`, `password`, `hostname` and `port` are properties. ADR 114 made a named tuple's fields attributes and dropped the underscore from its helpers, and ADR 115 made every Python attribute an attribute.

## Decision

`Urllib` is injected into every program. It has no instances, and each mirrored module of the package is a class held as its attribute, as the module is an attribute of the package in Python. Today that is `Urllib.parse`, which has no instances either.

Every name in Python 3.15's `urllib.parse.__all__` is reachable on `Urllib.parse` under its name: the fifteen functions as messages with `urllib.parse`'s parameters, and the six result classes (`ParseResult`, `SplitResult`, `DefragResult` and their `...Bytes` twins) as attributes.

A result is a POOP named tuple (ADR 114) of its class. Its fields are attributes, and so are `username`, `password`, `hostname` and `port` (ADR 115). `geturl`, `encode` and `decode` are messages, and Python's `_replace` is `replace`, as on every named tuple. A `str` URL answers a `str` result and a `bytes` URL a `bytes` one.

URLs and their parts are `str` or `bytes`, as in Python. A wrong kind is refused in POOP's words, `#urlparse's url must be a str or a bytes, got an int`, rather than CPython's `'int' object has no attribute 'decode'`, which names a method the program never sent. What `urllib.parse` refuses itself is raised as the mirror of its exception with its own sentence: `Cannot mix str and non-str arguments`, `bad query field: 'a'`, `Port out of range 0-65535`.

`urlencode`'s `quote_via` is a block of four arguments, called as Python calls the function.

## Consequences

- `import urllib`, `import urllib.parse` and `from urllib.parse import ...` are answered with `import is forbidden — urllib is already in scope as Urllib, as in Urllib.parse.quote("a b")`. The general sentence lists `Urllib`.
- A program's own class named `Urllib` is refused as a shadow of an injected name.
- `Urllib.request`, `Urllib.error` and `Urllib.robotparser` are not mirrored by this decision. A later ADR that mirrors one adds it as another attribute of `Urllib`.
- `tests/test_types/test_urllib.py` holds `Urllib.parse` to `urllib.parse.__all__`: a name a later Python adds fails it until POOP answers it.
