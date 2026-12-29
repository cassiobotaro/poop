# Design

The decisions and their consequences are ADRs 351 to 354. This file keeps what
is specific to the change.

## 1. The native object does the work

`FileInput` and each selector hold Python's own object, made with `begun` so
that what a program's subclass overrides is sent (ADR 334). `Pwd` and `Grp`
send Python's functions through `Os`'s bridge.

## 2. The program's objects stay the program's

`fileinput` and `selectors` keep what they are handed and answer it back. A
file's name goes in behind a stand-in that Python can open and that remembers
the object; a selector is handed the object itself, and reads its descriptor
through one method written here.
