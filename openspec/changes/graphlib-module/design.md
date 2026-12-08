# Design

The decision, its alternatives and its consequences are ADR 152
(`doc/adr/0152-graphlib-is-an-injected-class-mirroring-the-graphlib-module.md`).
This file keeps what is specific to the change.

## 1. `Graphlib` is built like `Statistics`

`poop/types/graphlib_.py` holds a `@final` class
`Graphlib(Object, name="Graphlib")` with `__slots__ = ()`, a `__new__` that
refuses, and two class attributes, `TopologicalSorter` and `CycleError`.
`poop/transformers/graphlib_.py` holds `NAMESPACE = {"Graphlib": Graphlib}`,
added to `_BINDING_SOURCES`.

## 2. `TopologicalSorter`

A `@final` POOP class with one slot, the native `graphlib.TopologicalSorter`.
Nodes cross unchanged: POOP values hash and compare as values, so the native
sorter keys on them directly and `get_ready` answers a `Tuple` of the objects
the program gave. A `graph` must be a POOP mapping; each value is walked with
`a_collection`. `static_order` answers a `StaticOrder`, an `_IteratorBase`
named `static_order`, over a generator that lists the native walk on its
first step, so a cycle is raised when the walk starts, as in Python.

## 3. Refusals

`CycleError` is built with `PoopExcMeta` under the `ValueError` mirror, as
`StatisticsError` is, and registered in `NATIVE_TO_POOP`. Its message is
`graphlib`'s first argument and the cycle's POOP repr. `graphlib`'s other
`ValueError`s are raised as the mirror with `name()` rewritten as `#name` and
`must be called` as `must be sent`. An unhashable node keeps POOP's own
sentence for an unhashable dict key.

## 4. `import graphlib`

`no_import`'s table of mirrored modules gains `graphlib` and its sentence.
