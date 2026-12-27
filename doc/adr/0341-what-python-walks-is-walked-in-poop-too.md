# 341. What Python walks is walked in POOP too

Date: 2026-12-27

## Status

Accepted

Amends [97. Decimal is the decimal type and carries the decimal module](0097-decimal-is-the-decimal-type-and-carries-the-decimal-module.md)

Amends [136. Sqlite3 is an injected class mirroring the sqlite3 module](0136-sqlite3-is-an-injected-class-mirroring-the-sqlite3-module.md)

Amends [144. ElementTree is an injected class mirroring xml.etree.ElementTree](0144-elementtree-is-an-injected-class-mirroring-xml-etree-elementtree.md)

Amends [157. Configparser is an injected class mirroring the configparser module](0157-configparser-is-an-injected-class-mirroring-the-configparser-module.md)

Amends [164. Dbm is an injected class mirroring the dbm module](0164-dbm-is-an-injected-class-mirroring-the-dbm-module.md)

Amends [195. Os is an injected class mirroring files, directories and the environment](0195-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md)

Amended by [344. An enum and a flag answer the collection protocol](0344-an-enum-and-a-flag-answer-the-collection-protocol.md)

## Context

`for section in config`, `sorted(os.environ)` and `list(db)` walk a parser, the environment and an open database in Python. In POOP a `ConfigParser`, a `SectionProxy`, `Os.environ`, a `Dbm` database and a context's `flags` and `traps` answered `at` and `keys` and no collection message, so `config.do(…)`, `Os.environ.sorted()` and `list(db)` were refused. ADRs 157, 164 and 195 listed the messages of a mapping one by one and left the walk out; none says why.

Several collections that did answer `do` and `map`, a `Shelf`, a `WeakSet`, an `IPv4Network` and a `Message` among them, did not answer `iter`, the message the refusal of `iter()` names. A `Sqlite3.Row` is sliced, reversed and asked `in` in Python, and an `Element` is sliced and reversed; neither was in POOP.

## Decision

- A mirror that is a mapping in Python is walked by its keys and answers the whole collection protocol: `ConfigParser`, `RawConfigParser`, `SectionProxy`, `Os.environ`, `Os.environb`, a `Dbm` database and a `SignalDict` join the `Shelf` and the cookie jars on `_KeyedMixin`.
- They answer the rest of what Python's have: `values` on a parser, `update` on the environment, a database and a `SignalDict`, and `get`, `includes` and `len` on a `SignalDict`. `==` compares each with a mapping by its entries, and none is hashable.
- Every collection answers `iter`. One with no iterator type of its own answers a `collection_iterator`.
- A `Row` answers `includes`, `slice` and `reversed`, the last two with a `tuple`. An `Element` answers `slice` and `reversed`, each with a `list`.

An enum class and a `Flag` value keep the short list of ADR 103, `do`, `list`, `len` and `iter` on the class: a member may have the name of any other message. A lazy view goes on refusing `includes` and says to materialize it.

## Consequences

- `tests/test_what_python_walks.py` walks each of these in both languages.
- A mirror added for a mapping answers the protocol by naming `_KeyedMixin`, with `keys`, `at` and `len`.
- `Os.environ`, a `Dbm` database and a `SignalDict` can no longer be hashed, as Python's mappings cannot.
