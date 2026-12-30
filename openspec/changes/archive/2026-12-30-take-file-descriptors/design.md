# Design

The decision, its alternatives and its consequences are ADR 355. This file
keeps what is specific to the change.

## 1. Reading a descriptor off an object

`Select` and `Subprocess` hand Python an object of their own that sends the
program's `fileno` and answers a native `int`. It stood for objects of the
program's class alone, and now stands for any POOP object that answers
`fileno`, a `Connection` among them.

## 2. Filling a buffer

`a_buffer_to_fill` in `_argument.py` is the check `File.readinto` made, which
`recv_bytes_into` shares.

## 3. A property that raises

`Process.sentinel` raises `ValueError` before the process starts, as Python's
does. The two sweeps of the tests that read every attribute skip it.
