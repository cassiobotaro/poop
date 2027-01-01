# Design

The decisions and their consequences are ADRs 364 and 365. This file keeps what
is specific to the change.

## 1. The native object is made in `__new__`

Python's `BaseHandler` and `CookiePolicy` have no `__init__`, so a subclass
that writes one sends no `super()`. The object of Python's is there before the
program's `__init__` runs, and the mirror's `__init__` only begins it.

## 2. One mirror for each of Python's objects

A handler is sent the request several times, and compares it. The mirror a
program holds is kept weakly beside Python's object, so it is found again and
is not kept alive.

## 3. A class of two handlers is made of two of Python's

A program's class may extend two handlers. The class of Python's behind it is
made of the ones behind its bases, in their order.
