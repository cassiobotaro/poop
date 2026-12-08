# Design

The decision, its alternatives and its consequences are ADR 190
(`doc/adr/0190-elementtree-is-an-injected-class-mirroring-xml-etree-elementtree.md`).
This file keeps what is specific to the change.

## 1. A wrapper around CPython's element

`Element` holds a CPython `Element` in `_native` and answers a new wrapper
for each child it hands out. `==` and `hash` follow the native element, so
`root.find("a") == root.at(0)` holds as `is` does in Python.

## 2. A live `attrib`

CPython's `Element` refuses any `attrib` but an exact `dict`, and POOP's
`Dict` is a subclass. `e.attrib` answers a `Dict` whose raw storage is
`_Attributes`, a `MutableMapping` over the native element's attributes that
converts keys and values each way, so writes through it reach the element.

## 3. Collections

`Element` mixes in `_IterableMixin` over its children and answers `len`,
`at` (an int or a slice), `at_put` and `includes`. Its own `find` and `iter`
are Python's methods and override the collection ones.

## 4. Files

A source is a `str` or `bytes` name, the native path behind a POOP path, or
the native file behind a `File`; every native call goes through `Path`'s
`answer`, so a disk failure is worded as `Path` words it.

## 5. Failures

`ET.ParseError` is raised as `ElementTree.ParseError`, built with
`module_mirror` on `Exception`. A native `TypeError`, `KeyError` or
`LookupError` is raised as its mirror with its sentence.

## 6. `import xml`

`no_import`'s table gains `xml`, matched on the top-level package, so every
submodule import names `ElementTree`.
