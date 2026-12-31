# 362. Unittest holds mock

Date: 2026-12-31

## Status

Accepted

Amends [196. Unittest runs a program's test cases](0196-unittest-runs-a-program-s-test-cases.md)

## Context

ADR 196 gave a POOP program its test cases, and nothing to stand for what a test must not reach: a network, a clock, a file. A program writes such an object by hand, a class for each. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for `unittest.mock`.

A mock answers every message. A POOP object already answers many: `Object` has `print`, `repr`, `hash` and others, which a Python object leaves to builtin functions. So the two sets overlap, where in Python they do not.

Python's mocks record calls, compare them, word the failures and follow a spec. Rewriting that would drift from Python's.

## Decision

`Unittest.mock` is a class held by `Unittest`, as `Html.parser` is held by `Html`. It holds `Mock`, `MagicMock`, `NonCallableMock`, `NonCallableMagicMock`, `AsyncMock`, `ThreadingMock`, `PropertyMock`, `create_autospec`, `mock_open`, `seal`, `call`, `sentinel`, `ANY`, `DEFAULT`, `InvalidSpecError` and `patch`, which ADR 363 decides.

- Each mock wraps Python's, which keeps the calls. What a call is given and what it answers are the program's own objects, not converted, so `m(xs)` records the list `xs` itself.
- The messages of `Object` are answered by the mock itself: `m.print()` prints the mock. They are mocked when the spec's class writes its own, or when a program assigns one, `m.print = Unittest.mock.Mock()`.
- An operator of a `MagicMock` is configured by its Python name, as an argument: `MagicMock(**{"__len__.return_value": 3})`. `m.__len__` is refused in a POOP program, as every name with a leading underscore is. `m.len()` is a message like any other, and answers a mock.
- A mock is shown with no address, `<Mock name='pay'>`, as POOP shows every object.
- A class of the program that extends a mock has children of its own class, and what it overrides is what Python's mock sends (ADR 334).
- `mock_open` answers the messages of POOP's `File` beside those of Python's, so `opened().do(...)` reads line by line.
- `FILTER_DIR` is left out. Python reads it off the module as a setting.

A `PropertyMock` is put on a class with `patch.object(Shop, "size", new_callable=Unittest.mock.PropertyMock)`. Python's other form writes it on `type(m)`, a class made for each mock, which POOP does not make.

## Consequences

A test can check that a message `print` was sent only with a spec that writes it, or with a mock assigned by name.

A name a later Python adds to `unittest.mock` fails `tests/test_types/test_unittest_mock.py` until POOP answers it or lists it as left out.

A program that names `Unittest` loads `unittest.mock` too, and with it part of `asyncio`. One that does not name it loads neither (ADR 325).
