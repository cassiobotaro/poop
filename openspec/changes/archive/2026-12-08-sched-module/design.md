# Design

The decision, its alternatives and its consequences are ADR 263
(`doc/adr/0263-sched-is-an-injected-class-mirroring-the-sched-module.md`). This file keeps what is specific to the change.

## 1. `Sched` is built like `Graphlib`

`poop/types/sched_.py` holds a `@final` class `Sched(Object, name="Sched")`
with `__slots__ = ()`, a `__new__` that refuses, and `scheduler` and `Event`
as attributes. `poop/transformers/sched_.py` holds
`NAMESPACE = {"Sched": Sched}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. The scheduler wraps the native one

`Scheduler` holds a native `sched.scheduler` built with two bound methods:
the clock calls the program's block and crosses its answer to a native
number, and the wait calls the program's block with a POOP number. The
defaults are `Block(Time.monotonic)` and `Block(Time.sleep)`. Times, delays
and priorities cross as natives, so CPython orders and adds them; the action,
its arguments and its keywords stay POOP values, so the block receives what
the program gave.

`Event` is a `Tuple` subclass holding the native event, as `Time.struct_time`
holds its native; its six fields are properties. `cancel` hands the native
back to the native scheduler.

## 3. `import sched`

`no_import`'s table of mirrored modules gains `sched`, with its sentence.
