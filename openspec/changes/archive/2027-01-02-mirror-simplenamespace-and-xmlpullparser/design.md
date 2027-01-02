# Design

The decisions and their consequences are ADRs 369 and 370. This file keeps what
is specific to the change.

## 1. The attributes are the object's own

A `SimpleNamespace` keeps no native one: its attributes are its `__dict__`'s, as
those of a program's object are. `Pickle` and `Pprint` make the native one when
they write it, entered in their memo first, since a namespace may hold itself.

## 2. Pickle reads it where it stands

The data's `types.SimpleNamespace` is a stand-in that records its state, as a
program's class is, and the process that reads foreign globals lets one through.
