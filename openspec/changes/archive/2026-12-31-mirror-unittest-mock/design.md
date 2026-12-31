# Design

The decisions and their consequences are ADRs 362 and 363. This file keeps what
is specific to the change.

## 1. One POOP object for each of Python's mocks

Python's mock keeps the POOP object that stands for it, so a child read twice
is one object. A mock given to another goes in as Python's, which is how a
parent records its child's calls.

## 2. A spec is a class of Python's

A POOP class refuses to hand out what its instances answer, and Python reads a
spec with `getattr`. A class that holds the same functions is built for it, and
`is_instance` answers for the program's.

## 3. A patch writes through a stand-in

Python's patcher reads the target's `__dict__`, writes and deletes. The stand-in
answers it for a POOP class or object, and keeps what each name held, since
Python is shown the spec and hands that back.
