# Design

The decisions and their consequences are ADRs 367 and 368. This file keeps what
is specific to the change.

## 1. The bridge does the work

Each function is Python's, sent through `Socket`'s bridge. What the bridge
would word by the kinds it was sent, a `list` of the wrong length, is worded in
`termios_.py` by what is wrong with it.

## 2. A mode is changed in place

`cfmakeraw` and `cfmakecbreak` assign to the `list` they are handed. They are
handed `lent`'s view of the program's `list` (ADR 338), so what they assign is
what the program reads.
