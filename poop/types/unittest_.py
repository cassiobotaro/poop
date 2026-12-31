"""`Unittest`, the injected class that mirrors part of Python's `unittest`.

Built as `Subprocess` is
(`doc/adr/0196-unittest-runs-a-program-s-test-cases.md`): `TestCase`,
`IsolatedAsyncioTestCase` and `SkipTest` are attributes, and `main`, `skip`, `skipIf`, `skipUnless` and
`expectedFailure` are messages of the class. A program
subclasses `TestCase`, as in Python, and names each test `test_…`; `main` finds
those classes among the program's own names and runs them with Python's own
runner, so the dots, the report and the summary are CPython's.

The asserts are CPython's too: each converts its operands to Python values and
hands them to a native `unittest.TestCase`, whose failure class is POOP's
`AssertionError`, so the sentences and the diffs are the ones a Python test
prints. A failure's traceback is the uncaught report's (ADR 93): the program's
own frames, never the runner's.
"""

import re
import sys
import types
import unittest
from inspect import isawaitable, iscoroutinefunction, unwrap
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._alias import unalias
from poop.types._argument import a_block, a_class, a_text, with_kin
from poop.types._attr_guard import _checked_name
from poop.types._bridge import to_poop, to_python
from poop.types._descriptor import message
from poop.types._hooked import crossing, hooked, past
from poop.types._live import Crossing, live
from poop.types._message import article, describe_operand
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unequal import programs_own, unequal
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.block import Block
from poop.types.boolean import to_boolean, true
from poop.types.contextlib_ import AbstractContextManager
from poop.types.coroutine import Coroutine
from poop.types.dict import Dict
from poop.types.error import Error
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.re_ import Pattern
from poop.types.string import Str
from poop.types.traceback_ import _lines, _program_namespace
from poop.types.tuple import Tuple
from poop.types.unittest_patch import MockModule
from poop.types.with_ import protocol_of

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass

SkipTest = module_mirror(unittest.SkipTest, "Exception")

# Python's own defaults, `TestCase.maxDiff` and `TestCase.longMessage`.
_MAX_DIFF = 80 * 8

# What CPython's `unittest.main` exits with when it ran nothing and skipped
# nothing; `unittest.main._NO_TESTS_EXITCODE`, which the stubs do not list.
_NO_TESTS = 5


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _msg(value: object, selector: str) -> str | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s msg must be a str, got {_kind(value)}")


def _pattern(value: object, selector: str) -> str | re.Pattern[str]:
    if isinstance(value, Pattern) and isinstance(value._native.pattern, str):
        return cast("re.Pattern[str]", value._native)
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s expected_regex must be a str or a Pattern, got {_kind(value)}"
    )


def _classes(value: object, selector: str) -> tuple[type[BaseException], ...]:
    """The exception classes `assertRaises` waits for: one, or a tuple of them."""
    raw = tuple(value) if isinstance(value, (Tuple, tuple)) else (value,)
    if raw and all(
        isinstance(each, type) and issubclass(each, BaseException) for each in raw
    ):
        return cast("tuple[type[BaseException], ...]", raw)
    raise mirrors.TypeError(
        f"#{selector}'s expected_exception must be an exception class "
        f"or a tuple of them, got {_kind(value)}"
    )


def _a_class(value: object, selector: str) -> type | tuple[type, ...]:
    """A class, or a tuple of them, as `isinstance` takes it."""
    if isinstance(value, Tuple):
        return cast(
            "tuple[type, ...]",
            tuple(a_class(unalias(each), selector) for each in value),
        )
    return a_class(unalias(value), selector)


def _kinds(value: object, selector: str) -> type | tuple[type, ...]:
    """A class to check against, with what counts as one."""
    named = _a_class(value, selector)
    each = named if isinstance(named, tuple) else (named,)
    kinds = with_kin(each)
    return named if len(kinds) == len(each) else kinds


def _class_name(classes: tuple[type[BaseException], ...]) -> str:
    return " or ".join(each.__name__ for each in classes)


@final
class _Asserter(unittest.TestCase):
    """The native case each assert is sent to: CPython's checks and sentences."""

    failureException = mirrors.AssertionError

    def runTest(self) -> None:
        """Never run: it lets the case be built with no test method."""


def _written(case: type, name: str) -> object:
    """What the body of `case`, or of a class it extends, holds under `name`."""
    return next((vars(k)[name] for k in case.__mro__ if name in vars(k)), None)


# The classes `assertEqual`'s own checks name, as a program does.
_KINDS: dict[object, type] = {dict: Dict, list: List, str: Str, tuple: Tuple}


def _seen(value: object) -> object:
    return _KINDS[value] if isinstance(value, type) else to_poop(value)


# What a native case asks itself for: `assertEqual` of two lists is
# `assertListEqual`, that is `assertSequenceEqual`, and most fail by `fail`.
_HOOKS = {
    name: crossing(name, _seen)
    for name in dir(unittest.TestCase)
    if name.startswith("assert") or name == "fail"
}


def _native_kind(value: object) -> object:
    """The native class behind the one `assertSequenceEqual` is told to expect."""
    kind = unalias(value)
    return next((native for native, poop in _KINDS.items() if poop is kind), None)


class TestCase(Object, name="TestCase"):
    """What a program subclasses to write tests: `def test_sum(self): ...`.

    The asserts `unittest.TestCase` answers, under its names and with its
    parameters, but for the ones ADR 196 leaves out. Each converts its
    operands to Python values, so `[1, 2]` and a POOP `list` compare and
    print as Python's.
    """

    __slots__ = ("__weakref__", "_running", "_test")

    # The native test this case runs as, which `subTest` reports through: none
    # for a case the runner did not build. Set here, since a program's
    # `__init__` need not send `super()` its own.
    _running: unittest.TestCase | None

    # The test it runs, by name, which its text and its `id` give.
    _test: str

    def __new__(cls, *_args: object, **_kwargs: object) -> Self:
        case = super().__new__(cls)
        case._running = None
        case._test = "runTest"
        return case

    def __init__(self, methodName: object = "runTest") -> None:  # noqa: N803 — `unittest`'s name
        self._test = a_text(methodName, "TestCase", "methodName", "runTest")
        if self._test != "runTest" and _written(type(self), self._test) is None:
            raise mirrors.ValueError(
                f"no such test method in {type(self).__name__}: {self._test}"
            )

    maxDiff: ClassVar[object] = Int(_MAX_DIFF)
    longMessage: ClassVar[object] = true
    failureException: ClassVar[object] = mirrors.AssertionError

    # --- fixtures ---

    def setUp(self) -> NoneClass:
        return none

    def tearDown(self) -> NoneClass:
        return none

    # Run once for the class, around its tests, as Python's are; a program
    # overrides them with `@classmethod` (ADR 239).
    @classmethod
    def setUpClass(cls) -> NoneClass:
        return none

    @classmethod
    def tearDownClass(cls) -> NoneClass:
        return none

    def skipTest(self, reason: object) -> Never:
        raise SkipTest(_faithful(reason))

    def fail(self, msg: object = None) -> Never:
        raise self._failure(_msg(msg, "fail"))

    def subTest(self, msg: object = MISSING, **params: object) -> SubTest:
        """A manager that reports its body's failure alone and lets the test go on."""
        return SubTest(self, msg, params)

    def addCleanup(
        self, function: object, /, *args: object, **kwargs: object
    ) -> NoneClass:
        """Sends `function` after the test and its `tearDown`, the last added first."""
        block = a_block(function, "addCleanup", "a block", spelt="lambda: …")
        # A case no runner built never runs, so there is no end to send it at.
        if self._running is not None:
            self._running.addCleanup(block, *args, **kwargs)
        return none

    # --- what a report names it by ---

    def id(self) -> Str:
        return Str(f"{type(self).__name__}.{self._test}")

    def shortDescription(self) -> Str | NoneClass:
        """The first line of the test's docstring, which a report prints."""
        entry = _written(type(self), self._test)
        test = entry._fn if isinstance(entry, Block) else entry
        doc = getattr(getattr(test, "__func__", test), "__doc__", None)
        return none if not doc else Str(doc.strip().split("\n")[0].strip())

    def countTestCases(self) -> Int:
        return Int(1)

    # Python's own two: the same test of the same class.

    def __eq__(self, other: object) -> Boolean:
        if type(self) is not type(other):
            return unequal(other)
        return to_boolean(self._test == other._test)

    def __hash__(self) -> int:
        return hash((type(self), self._test))

    def __str__(self) -> str:
        return f"{self._test} ({type(self).__name__}.{self._test})"

    def __repr__(self) -> str:
        return f"<{type(self).__name__} testMethod={self._test}>"

    # --- the native case ---

    def _failure(self, text: str | None) -> BaseException:
        """What a failed assert raises: `failureException`, a program's or not."""
        return cast("Any", self.failureException)(to_poop(text))

    def _native(self) -> _Asserter:
        native = hooked(_Asserter, self, _HOOKS)()
        if programs_own(type(self), "failureException"):
            cast("Any", native).failureException = self._failure
        limit = to_python(self.maxDiff)
        native.maxDiff = limit if isinstance(limit, int) else None
        native.longMessage = bool(_unwrap_bool(self.longMessage, default=True))
        return native

    def _check(
        self, selector: str, *operands: object, msg: object, **options: object
    ) -> NoneClass:
        check: Callable[..., object] = getattr(past(self._native()), selector)
        check(*operands, msg=_msg(msg, selector), **options)
        return none

    def _values(
        self, selector: str, first: object, second: object, msg: object
    ) -> NoneClass:
        return self._check(selector, to_python(first), to_python(second), msg=msg)

    # --- equality and order ---

    def assertEqual(
        self, first: object, second: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertEqual", first, second, msg)

    def assertNotEqual(
        self, first: object, second: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertNotEqual", first, second, msg)

    def assertAlmostEqual(
        self,
        first: object,
        second: object,
        places: object = None,
        msg: object = None,
        delta: object = None,
    ) -> NoneClass:
        return self._check(
            "assertAlmostEqual",
            to_python(first),
            to_python(second),
            msg=msg,
            places=to_python(places),
            delta=to_python(delta),
        )

    def assertNotAlmostEqual(
        self,
        first: object,
        second: object,
        places: object = None,
        msg: object = None,
        delta: object = None,
    ) -> NoneClass:
        return self._check(
            "assertNotAlmostEqual",
            to_python(first),
            to_python(second),
            msg=msg,
            places=to_python(places),
            delta=to_python(delta),
        )

    def assertGreater(self, a: object, b: object, msg: object = None) -> NoneClass:
        return self._values("assertGreater", a, b, msg)

    def assertGreaterEqual(self, a: object, b: object, msg: object = None) -> NoneClass:
        return self._values("assertGreaterEqual", a, b, msg)

    def assertLess(self, a: object, b: object, msg: object = None) -> NoneClass:
        return self._values("assertLess", a, b, msg)

    def assertLessEqual(self, a: object, b: object, msg: object = None) -> NoneClass:
        return self._values("assertLessEqual", a, b, msg)

    # --- truth and identity ---

    def assertTrue(self, expr: object, msg: object = None) -> NoneClass:
        return self._check("assertTrue", to_python(expr), msg=msg)

    def assertFalse(self, expr: object, msg: object = None) -> NoneClass:
        return self._check("assertFalse", to_python(expr), msg=msg)

    # Identity is the POOP object's own: `to_python` builds a fresh `list`
    # for a `List`, so `assertIs(xs, xs)` would fail on the converted pair.
    def assertIs(self, expr1: object, expr2: object, msg: object = None) -> NoneClass:
        return self._check("assertIs", expr1, expr2, msg=msg)

    def assertIsNot(
        self, expr1: object, expr2: object, msg: object = None
    ) -> NoneClass:
        return self._check("assertIsNot", expr1, expr2, msg=msg)

    def assertIsNone(self, obj: object, msg: object = None) -> NoneClass:
        return self._check("assertIsNone", None if obj is none else obj, msg=msg)

    def assertIsNotNone(self, obj: object, msg: object = None) -> NoneClass:
        return self._check("assertIsNotNone", None if obj is none else obj, msg=msg)

    def assertIsInstance(
        self, obj: object, cls: object, msg: object = None
    ) -> NoneClass:
        return self._check(
            "assertIsInstance", obj, _kinds(cls, "assertIsInstance"), msg=msg
        )

    def assertNotIsInstance(
        self, obj: object, cls: object, msg: object = None
    ) -> NoneClass:
        return self._check(
            "assertNotIsInstance",
            obj,
            _kinds(cls, "assertNotIsInstance"),
            msg=msg,
        )

    def assertIsSubclass(
        self, cls: object, superclass: object, msg: object = None
    ) -> NoneClass:
        parents = _kinds(superclass, "assertIsSubclass")
        return self._check("assertIsSubclass", unalias(cls), parents, msg=msg)

    def assertNotIsSubclass(
        self, cls: object, superclass: object, msg: object = None
    ) -> NoneClass:
        parents = _kinds(superclass, "assertNotIsSubclass")
        return self._check("assertNotIsSubclass", unalias(cls), parents, msg=msg)

    # What the object answers `has_attr` for.
    def assertHasAttr(self, obj: object, name: object, msg: object = None) -> NoneClass:
        return self._check("assertHasAttr", obj, _checked_name(name), msg=msg)

    def assertNotHasAttr(
        self, obj: object, name: object, msg: object = None
    ) -> NoneClass:
        return self._check("assertNotHasAttr", obj, _checked_name(name), msg=msg)

    # --- containers and text ---

    def assertIn(
        self, member: object, container: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertIn", member, container, msg)

    def assertNotIn(
        self, member: object, container: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertNotIn", member, container, msg)

    def assertCountEqual(
        self, first: object, second: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertCountEqual", first, second, msg)

    def assertSequenceEqual(
        self, seq1: object, seq2: object, msg: object = None, seq_type: object = None
    ) -> NoneClass:
        return self._check(
            "assertSequenceEqual",
            to_python(seq1),
            to_python(seq2),
            msg=msg,
            seq_type=_native_kind(seq_type),
        )

    def assertListEqual(
        self, list1: object, list2: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertListEqual", list1, list2, msg)

    def assertTupleEqual(
        self, tuple1: object, tuple2: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertTupleEqual", tuple1, tuple2, msg)

    def assertSetEqual(
        self, set1: object, set2: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertSetEqual", set1, set2, msg)

    def assertDictEqual(self, d1: object, d2: object, msg: object = None) -> NoneClass:
        return self._values("assertDictEqual", d1, d2, msg)

    def assertMultiLineEqual(
        self, first: object, second: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertMultiLineEqual", first, second, msg)

    def assertRegex(
        self, text: object, expected_regex: object, msg: object = None
    ) -> NoneClass:
        return self._check(
            "assertRegex",
            to_python(text),
            _pattern(expected_regex, "assertRegex"),
            msg=msg,
        )

    def assertNotRegex(
        self, text: object, unexpected_regex: object, msg: object = None
    ) -> NoneClass:
        return self._check(
            "assertNotRegex",
            to_python(text),
            _pattern(unexpected_regex, "assertNotRegex"),
            msg=msg,
        )

    def assertStartsWith(
        self, s: object, prefix: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertStartsWith", s, prefix, msg)

    def assertNotStartsWith(
        self, s: object, prefix: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertNotStartsWith", s, prefix, msg)

    def assertEndsWith(
        self, s: object, suffix: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertEndsWith", s, suffix, msg)

    def assertNotEndsWith(
        self, s: object, suffix: object, msg: object = None
    ) -> NoneClass:
        return self._values("assertNotEndsWith", s, suffix, msg)

    # --- errors ---

    def assertRaises(
        self, expected_exception: object, *args: object, **kwargs: object
    ) -> Error:
        return self._raised("assertRaises", expected_exception, None, args, kwargs)

    def assertRaisesRegex(
        self,
        expected_exception: object,
        expected_regex: object,
        *args: object,
        **kwargs: object,
    ) -> Error:
        return self._raised(
            "assertRaisesRegex",
            expected_exception,
            _pattern(expected_regex, "assertRaisesRegex"),
            args,
            kwargs,
        )

    def _raised(
        self,
        selector: str,
        expected: object,
        regex: str | re.Pattern[str] | None,
        args: tuple[object, ...],
        kwargs: dict[str, object],
    ) -> Error:
        """The error the block raised, as a handler of `Try` is handed it.

        A block is the only form: Python's other one is a `with` statement,
        which POOP spells as a block anyway.
        """
        classes = _classes(expected, selector)
        if not args or not callable(args[0]):
            raise mirrors.TypeError(
                f"#{selector} needs a block that raises, "
                f"as in self.{selector}(ZeroDivisionError, lambda: 1 / 0)"
            )
        block, *rest = args
        try:
            cast("Callable[..., object]", block)(*rest, **kwargs)
        except BaseException as exc:
            # `isinstance`, never an `except` clause: a mirror matches its
            # native twin only through its metaclass (`exceptions.py`).
            if not any(isinstance(exc, each) for each in classes):
                raise
            if regex is not None and not re.search(regex, str(exc)):
                pattern = regex if isinstance(regex, str) else regex.pattern
                raise self._failure(f'"{pattern}" does not match "{exc}"') from None
            return Error(exc)
        raise self._failure(f"{_class_name(classes)} not raised")


async def _nothing() -> NoneClass:
    return none


class IsolatedAsyncioTestCase(TestCase, name="IsolatedAsyncioTestCase"):
    """A `TestCase` whose tests may be async methods: `async def test_sum(self)`.

    Each test has an event loop of its own, which `asyncSetUp`, the test,
    `asyncTearDown` and the cleanups share, as in Python.
    """

    __slots__ = ()

    def asyncSetUp(self) -> Coroutine:
        return Coroutine._of(_nothing())

    def asyncTearDown(self) -> Coroutine:
        return Coroutine._of(_nothing())

    def addAsyncCleanup(
        self, func: object, /, *args: object, **kwargs: object
    ) -> NoneClass:
        """`addCleanup`, for a block that answers a coroutine, which is awaited."""
        block = a_block(func, "addAsyncCleanup", "a block", spelt="lambda: …")

        async def cleanup() -> None:
            await _awaited("addAsyncCleanup's block", block(*args, **kwargs))

        if self._running is not None:
            self._running.addCleanup(cleanup)
        return none

    def enterAsyncContext(self, cm: object) -> Coroutine:
        """Enters `cm`, which is exited after the test, and answers what it gives."""
        enter, exit_ = protocol_of(
            cm, ("__aenter__", "__aexit__"), "asynchronous context manager"
        )

        async def entered() -> object:
            value = await _awaited("the manager's enter", enter(cm))
            self.addAsyncCleanup(lambda: exit_(cm, none, none, none))
            return value

        return Coroutine._of(entered())


async def _awaited(what: str, answer: object) -> object:
    if not isawaitable(answer):
        got = "none" if _is_absent(answer) else describe_operand(answer)
        raise mirrors.TypeError(
            f"{what} answered {got}, which cannot be awaited — write it as async def"
        )
    return await answer


@final
class SubTest(AbstractContextManager, name="SubTest"):
    """What `subTest` answers: `With(lambda: self.subTest(n=n)).do(lambda _: ...)`."""

    __slots__ = ()

    def __init__(self, case: TestCase, msg: object, params: dict[str, object]) -> None:
        # Outside a run `unittest`'s own manager lets a failure through, as
        # it does for a case that is not running.
        running = case._running or _Asserter()
        said = () if msg is MISSING else (to_python(msg),)
        natives = {name: to_python(value) for name, value in params.items()}
        self._native = running.subTest(*said, **natives)


class _Marked(Block[..., object], name="block"):
    """A test that `skip` or `expectedFailure` was sent, holding the mark.

    Still a block, so a class body binds it as a method; `_native_case`
    hands the mark to the native test as Python's decorators set it.
    """

    __slots__ = ("_expecting", "_why")

    def __init__(
        self, fn: Callable[..., object], why: str | None, *, expecting: bool
    ) -> None:
        super().__init__(fn)
        self._why = why
        self._expecting = expecting


# The classes `skip` was sent, with its reason: `PoopMeta` keeps a class's
# attributes to the ones its body wrote.
_SKIPPED: dict[type, str] = {}


def _mark(test: object, selector: str, why: str | None, *, expecting: bool) -> object:
    """`test` with the mark `selector` gives it: a test method, or a whole case."""
    if isinstance(test, type) and issubclass(test, TestCase):
        if expecting:
            raise mirrors.TypeError(
                "#expectedFailure expects a test, got the class "
                f"{test.__name__} — send it each test that is expected to fail"
            )
        _SKIPPED[test] = cast("str", why)
        return test
    if isinstance(test, _Marked):
        return _Marked(
            test._fn,
            why if why is not None else test._why,
            expecting=expecting or test._expecting,
        )
    if isinstance(test, Block):
        return _Marked(test._fn, why, expecting=expecting)
    if callable(test):
        return _Marked(cast("Callable[..., object]", test), why, expecting=expecting)
    raise mirrors.TypeError(
        f"#{selector} expects a test or a TestCase class, got {_kind(test)}"
    )


def _reason(value: object, selector: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s reason must be a str, got {_kind(value)}")


def _skipper(why: str, selector: str) -> Block[..., object]:
    return Block(lambda test: _mark(test, selector, why, expecting=False))


_UNCHANGED: Block[..., object] = Block(lambda test: test)


def _test_names(case: type) -> list[str]:
    """The test methods of `case`, as CPython's loader orders them: by name.

    A class beside `TestCase` among the bases holds tests too. The nearest class
    that writes a name decides what it is, so `test_slow = None` leaves an
    inherited test out.
    """
    written: dict[str, object] = {}
    for klass in case.__mro__:
        if klass not in TestCase.__mro__:
            written = {**vars(klass), **written}
    return sorted(
        name
        for name, value in written.items()
        if name.startswith("test") and (isinstance(value, message) or callable(value))
    )


class _Sent(unittest.TestCase):
    """A native test that sends itself to an instance of the program's class."""

    _poop: TestCase


class _SentAsync(_Sent, unittest.IsolatedAsyncioTestCase):
    """`_Sent` with an event loop: an async test is awaited in it."""


def _is_async(entry: object) -> bool:
    """Whether a class body wrote `entry` as `async def`.

    What the class holds answers a `Coroutine` and is no coroutine function
    itself (ADR 76).
    """
    held = getattr(entry, "__func__", getattr(entry, "_fn", entry))
    return callable(held) and iscoroutinefunction(unwrap(held))


def _sending_async(name: str) -> Callable[[_Sent], object]:
    async def send(self: _Sent) -> None:
        await _awaited(name, getattr(self._poop, name)())

    send.__name__ = name
    return send


def _native_case(case: type[TestCase]) -> type[unittest.TestCase]:
    """A native test class whose tests are sent to a fresh instance of `case`.

    Python's loader builds one instance a test, and so does this: each native
    test holds its own instance of the program's class.
    """

    is_async = issubclass(case, IsolatedAsyncioTestCase)
    base = _SentAsync if is_async else _Sent

    def init(self: _Sent, methodName: str = "runTest") -> None:  # noqa: N803 — `unittest`'s name
        base.__init__(self, methodName)
        self._poop = case(Str(methodName))
        self._poop._running = self
        self._poop._test = methodName

    def send(name: str) -> Callable[[_Sent], object]:
        def plain(self: _Sent) -> None:
            getattr(self._poop, name)()

        plain.__name__ = name
        entry = _written(case, name)
        awaited = is_async and _is_async(entry)
        test: Any = _sending_async(name) if awaited else plain
        if isinstance(entry, _Marked):
            # The attributes Python's own decorators set, which its runner reads.
            if entry._why is not None:
                test.__unittest_skip__ = True
                test.__unittest_skip_why__ = entry._why
            if entry._expecting:
                test.__unittest_expecting_failure__ = True
        return test

    # The program's class alone: a POOP program is no module, so the `__main__.`
    # CPython puts first would name nothing a reader wrote.
    def asked(name: str) -> Callable[[_Sent], object]:
        return lambda self: to_python(getattr(self._poop, name)())

    namespace: dict[str, object] = {
        # Where CPython's report places a class fixture's failure, as for a
        # script's: `setUpClass (__main__.TestSum)`.
        "__module__": "__main__",
        "__init__": init,
        "__str__": lambda self: str(self._poop),
        "failureException": case.failureException,
        **{name: asked(name) for name in ("countTestCases", "id", "shortDescription")},
        "setUp": send("setUp"),
        "tearDown": send("tearDown"),
        "setUpClass": classmethod(lambda _klass: case.setUpClass()),
        "tearDownClass": classmethod(lambda _klass: case.tearDownClass()),
        **{name: _sending_async(name) for name in _ASYNC_FIXTURES if is_async},
        **{name: send(name) for name in _test_names(case)},
    }
    why = next((_SKIPPED[k] for k in case.__mro__ if k in _SKIPPED), None)
    if why is not None:
        namespace["__unittest_skip__"] = True
        namespace["__unittest_skip_why__"] = why
    return type(case.__name__, (base,), namespace)


class _Result(unittest.TextTestResult):
    """CPython's text result, with POOP's traceback in place of Python's."""

    def _exc_info_to_string(
        self,
        err: tuple[type[BaseException], BaseException, object],
        test: unittest.TestCase,  # noqa: ARG002 — CPython's signature
    ) -> str:
        return "".join(_lines(err[1], None, True))


_ASYNC_FIXTURES = ("asyncSetUp", "asyncTearDown")

_MODULE_FIXTURES = ("setUpModule", "tearDownModule")


def _run_in_program_module(
    runner: unittest.TextTestRunner,
    suite: unittest.TestSuite,
    namespace: dict[str, object],
) -> unittest.TestResult:
    """Run `suite` with the program standing as the module its tests are in.

    CPython's suite looks up `setUpModule` and `tearDownModule` on the module
    a test class names, `__main__` for a script's, so for the run `__main__`
    is a module holding the program's own, as blocks bound to those names
    (ADR 239). The interpreter's own `__main__` is put back after.
    """
    program = types.ModuleType("__main__")
    for name in _MODULE_FIXTURES:
        fixture = namespace.get(name)
        if callable(fixture):
            setattr(program, name, fixture)
    previous = sys.modules.get("__main__")
    sys.modules["__main__"] = program
    try:
        return runner.run(suite)
    finally:
        if previous is None:
            del sys.modules["__main__"]
        else:
            sys.modules["__main__"] = previous


def _cases(namespace: dict[str, object]) -> list[type[TestCase]]:
    """The program's test classes, by the name each is bound to, as `dir` sorts."""
    return [
        value
        for _, value in sorted(namespace.items())
        if isinstance(value, type)
        and issubclass(value, TestCase)
        and value not in {TestCase, IsolatedAsyncioTestCase}
    ]


@final
class TestResult(Object, name="TestResult"):
    """What `main(exit=False)` answers, as `TestProgram.result` in Python."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, native: unittest.TestResult) -> None:
        self._native = native

    @property
    def testsRun(self) -> Int:
        return Int(self._native.testsRun)

    @property
    def failures(self) -> List:
        return _reports(self._native.failures)

    @property
    def errors(self) -> List:
        return _reports(self._native.errors)

    @property
    def skipped(self) -> List:
        return _reports(self._native.skipped)

    def wasSuccessful(self) -> Boolean:
        return to_boolean(self._native.wasSuccessful())

    def __str__(self) -> str:
        native = self._native
        return (
            f"<TestResult run={native.testsRun} errors={len(native.errors)} "
            f"failures={len(native.failures)}>"
        )

    def __repr__(self) -> str:
        return str(self)


# A test is reported by its name, and what a program adds stands as given.
_REPORTS = Crossing(lambda pair: Tuple(*(Str(str(part)) for part in pair)), to_python)


def _reports(pairs: list[tuple[unittest.TestCase, str]]) -> List:
    return live(pairs, _REPORTS)


@final
class TestProgram(Object, name="TestProgram"):
    """What `main(exit=False)` answers: the run, its `result` an attribute."""

    __slots__ = (
        "__weakref__",
        "_result",
    )

    def __init__(self, result: TestResult) -> None:
        self._result = result

    @property
    def result(self) -> TestResult:
        return self._result


@final
class Unittest(Object, name="Unittest"):
    """Python's `unittest`, as a class: `class TestSum(Unittest.TestCase): ...`.

    `TestCase`, `IsolatedAsyncioTestCase`, `SkipTest`, `main`, `mock`, and the
    four decorators as messages that answer a block or take the test. `tests/test_types/test_unittest.py`
    holds the class to `unittest.__all__`, less what ADR 196 leaves out.
    """

    __slots__ = ()

    TestCase = TestCase
    IsolatedAsyncioTestCase = IsolatedAsyncioTestCase
    SkipTest = SkipTest
    mock = MockModule

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Unittest has no instances — send its functions to the class, "
            "as in Unittest.main()"
        )

    @staticmethod
    def main(
        *,
        exit: object = True,  # noqa: A002 — Python's own name
        verbosity: object = 1,
        failfast: object = False,
    ) -> TestProgram:
        namespace = _program_namespace()
        loader = unittest.TestLoader()
        suite = unittest.TestSuite(
            loader.loadTestsFromTestCase(_native_case(case))
            for case in _cases(namespace)
        )
        level = _faithful(verbosity)
        if not isinstance(level, int) or isinstance(level, bool):
            raise mirrors.TypeError(
                f"#main's verbosity must be an int, got {_kind(verbosity)}"
            )
        # What the program printed comes before the runner's report.
        sys.stdout.flush()
        runner = unittest.TextTestRunner(
            stream=sys.stderr,
            verbosity=level,
            failfast=bool(_unwrap_bool(failfast, default=False)),
            resultclass=cast("Any", _Result),
        )
        native = _run_in_program_module(runner, suite, namespace)
        if _unwrap_bool(exit, default=True):
            if not native.wasSuccessful():
                sys.exit(1)
            if native.testsRun == 0 and not native.skipped:
                sys.exit(_NO_TESTS)
            sys.exit(0)
        return TestProgram(TestResult(native))

    @staticmethod
    def skip(reason: object) -> Block[..., object]:
        return _skipper(_reason(reason, "skip"), "skip")

    @staticmethod
    def skipIf(condition: object, reason: object) -> Block[..., object]:
        why = _reason(reason, "skipIf")
        return _skipper(why, "skipIf") if _unwrap_bool(condition, False) else _UNCHANGED

    @staticmethod
    def skipUnless(condition: object, reason: object) -> Block[..., object]:
        why = _reason(reason, "skipUnless")
        return (
            _UNCHANGED
            if _unwrap_bool(condition, False)
            else _skipper(why, "skipUnless")
        )

    @staticmethod
    def expectedFailure(test_item: object) -> object:
        return _mark(test_item, "expectedFailure", None, expecting=True)
