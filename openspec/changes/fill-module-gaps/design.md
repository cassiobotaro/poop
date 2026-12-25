# Design

The decisions, their alternatives and their consequences are ADRs 321 to 324.
This file keeps what is specific to the change.

## 1. Bisect

`_searched` hands `bisect` the native elements of an exact `List` or `Tuple`,
and a `_Sent` for anything else that answers `at`: an object whose `__len__`,
`__getitem__` and `insert` send `len`, `at` and `insert`. The length is asked
for only when `hi` is absent, as CPython does.

## 2. LoggerAdapter

Written in POOP's terms over the messages of the logger it holds, with no
native adapter. `Logger._send` already finds the program's line past POOP's
frames, so `%(lineno)d` needs no `stacklevel`.

## 3. Action

`_ActionShim` is the native action `argparse` runs. It holds the program's
action, and its `__call__` and `format_usage` send the program's. `add_argument`
hands `argparse` a builder in place of the class. Each native parser holds its
POOP parser, for the action to be handed.

## 4. subTest

`TestCase` holds the native test it runs as in a slot. `SubTest` is an
`AbstractContextManager`, as `Contextlib`'s managers are, over the native
test's own `subTest`.
