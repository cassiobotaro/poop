# 370. ElementTree holds XMLPullParser

Date: 2027-01-02

## Status

Accepted

Amends [144. ElementTree is an injected class mirroring xml.etree.ElementTree](0144-elementtree-is-an-injected-class-mirroring-xml-etree-elementtree.md)

## Context

ADR 144 left the parser and builder classes out of `ElementTree`. `iterparse` reads a document as it goes, and it reads a file: it waits for the next part of a document that is still arriving. Python's `XMLPullParser` is fed what there is and answers the events met so far. The project owner asked for it, as ADR 286 requires.

## Decision

`ElementTree.XMLPullParser` is Python's, with its `events` and with `feed`, `read_events`, `flush` and `close`. A program may extend it.

- `read_events` answers a generator, as Python's does, of the tuples `iterparse` answers. An element read twice is the same object.
- A malformed part is taken by `feed` and fails in `read_events`, with `ParseError`, as in Python.
- A second `close` raises `AttributeError`, the class Python's raises, in a sentence of POOP's: Python's names a parser that is gone.

`QName`, `XMLParser`, `TreeBuilder` and `C14NWriterTarget` stay out, and so does the `parser` parameter. They were not asked for.

## Consequences

A program reads XML from a `Socket` or from an `Async` stream without holding a thread for it. The elements read stay in the tree the parser builds, so a program reading a document with no end sends `clear` to those it is done with, as in Python.
