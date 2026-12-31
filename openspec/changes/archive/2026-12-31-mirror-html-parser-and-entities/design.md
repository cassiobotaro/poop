# Design

The decision and its consequences are ADR 361. This file keeps what is specific
to the change.

## 1. The empty handlers answer by themselves

Python's `handle_*` methods do nothing, and `handle_startendtag` sends the
other two. Each is written here in POOP, so a `super()` send never crosses to
Python's object. The messages that change the parser's state do cross.
