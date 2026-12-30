# Design

The decision, its alternative and its consequences are ADR 356.

`_own` reads a message off the native file and refuses the one it lacks.
`_under` keeps the native under a file with the object that stands for it, so
`f.buffer` is one object, and `Io.TextIOWrapper` puts the program's own there.
