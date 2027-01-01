import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types import mirrors
from poop.types.error import Error
from poop.types.exceptions import (
    MIRROR_NAMES,
    MIRRORS,
    MirrorName,
    PoopExcMeta,
    poop_class_of,
)
from poop.types.object import MessageNotUnderstood, Object
from poop.types.string import Str

_ValueError = MIRRORS["ValueError"]
_KeyError = MIRRORS["KeyError"]
_LookupError = MIRRORS["LookupError"]
_Exception = MIRRORS["Exception"]


def test_a_mirror_matches_the_native_exception_it_stands_for() -> None:
    # The whole design: Try matches with isinstance(), which is POOP's own
    # code, so __instancecheck__ is enough and no translation layer is needed.
    assert isinstance(ValueError("x"), _ValueError)
    assert isinstance(KeyError("k"), _KeyError)


def test_a_mirror_matches_natives_through_the_hierarchy() -> None:
    assert isinstance(KeyError("k"), _LookupError)
    assert isinstance(IndexError(), _LookupError)
    assert isinstance(ValueError("v"), _Exception)


def test_a_mirror_does_not_over_match() -> None:
    assert not isinstance(KeyError("k"), _ValueError)
    assert not isinstance(ValueError("v"), _KeyError)


def test_a_mirror_is_still_raisable_and_caught_as_its_native() -> None:
    # `raise_` depends on this: it does `raise exc_type(*args)`.
    with pytest.raises(ValueError):
        raise _ValueError("boom")


def test_user_subclass_does_not_inherit_native_and_catch_everything() -> None:
    # The trap: inheriting the root's `_native = Exception` would make
    # except_(MyError, ...) catch every exception in the program.
    class MyError(_Exception):  # ty: ignore[unsupported-base]
        pass

    assert isinstance(MyError("x"), MyError)
    assert not isinstance(ValueError("v"), MyError)
    assert not isinstance(KeyError("k"), MyError)


def test_user_subclass_of_a_mirror_matches_only_itself() -> None:
    class MyValueError(_ValueError):  # ty: ignore[unsupported-base]
        pass

    assert not isinstance(ValueError("v"), MyValueError)
    assert isinstance(MyValueError("x"), _ValueError)


def test_a_user_exception_lands_inside_the_object_tree() -> None:
    # Before this, `class MyError(Exception)` sat outside Object entirely and
    # `MyError("x").class_name()` failed.
    class MyError(_Exception):  # ty: ignore[unsupported-base]
        pass

    assert issubclass(MyError, Object)
    assert MyError("x").class_name() == Str("MyError")


def test_mirrors_answer_the_class_side_protocol() -> None:
    assert _ValueError.name() == Str("ValueError")
    assert _KeyError.superclass() is _LookupError
    assert _ValueError.superclass() is _Exception


def test_poop_class_of_answers_the_mirror_for_a_native() -> None:
    assert poop_class_of(ValueError("v")) is _ValueError


def test_poop_class_of_answers_a_user_exception_itself() -> None:
    class MyError(_Exception):  # ty: ignore[unsupported-base]
        pass

    assert poop_class_of(MyError("x")) is MyError


def test_poop_class_of_never_leaks_an_unmirrored_native() -> None:
    # SystemError has no mirror; the nearest one answers rather than the raw
    # class escaping back out.
    answered = poop_class_of(SystemError())
    assert isinstance(answered, PoopExcMeta)
    assert answered is _Exception


def test_every_mirror_is_a_poop_class() -> None:
    for mirror in MIRRORS.values():
        assert isinstance(mirror, PoopExcMeta)
        assert issubclass(mirror, Object)


# --- through the interpreter ---


def test_except_catches_the_raw_valueerror_int_raises() -> None:
    Interpreter().run_source(
        "class P:\n"
        "    def run(self):\n"
        '        Try(lambda: int("abc")).except_(\n'
        "            ValueError, lambda e: e.kind().name()\n"
        "        ).run()\n"
        "P().run()\n"
    )


def test_except_lookup_error_catches_the_raw_keyerror_dict_raises() -> None:
    Interpreter().run_source(
        "class P:\n"
        "    def run(self):\n"
        '        return Try(lambda: {"a": 1}.at("zzz")).except_(\n'
        "            LookupError, lambda e: e.kind().name()\n"
        "        ).run()\n"
        "P().run()\n"
    )


def test_unmatched_exception_is_still_reraised() -> None:
    with pytest.raises(ExecutionError, match="KeyError"):
        Interpreter().run_source(
            "class P:\n"
            "    def run(self):\n"
            '        Try(lambda: {"a": 1}.at("zzz")).except_(\n'
            "            ValueError, lambda e: 0\n"
            "        ).run()\n"
            "P().run()\n"
        )


def test_raise_still_works_after_the_name_is_rewritten() -> None:
    # `raise_` is a class-side message on `PoopExcMeta`, so the mirror this
    # rewrites to answers it — no ordering constraint between the two
    # transformers any more.
    Interpreter().run_source(
        "class P:\n"
        "    def run(self):\n"
        '        Try(lambda: ValueError.raise_("boom")).except_(\n'
        "            ValueError, lambda e: e.message()\n"
        "        ).run()\n"
        "P().run()\n"
    )


def test_poop_class_of_falls_back_to_the_root_for_unmirrored_base() -> None:
    # A BaseException subtree with no mirror (GeneratorExit is not under
    # Exception) answers with the root BaseException mirror rather than leaking
    # the raw native class back to user code (ADR 294).
    assert poop_class_of(GeneratorExit()) is MIRRORS["BaseException"]


def test_keyboard_interrupt_is_mirrored_outside_exception(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Ctrl-C's exception, raised as `Signal.default_int_handler` raises it, is
    # one a program names and catches to tidy up (ADR 236).
    source = """
Try(lambda: Signal.default_int_handler(2, None)).except_(KeyboardInterrupt, lambda e: e.class_name().print()).run()
Try(lambda: KeyboardInterrupt.raise_()).except_(KeyboardInterrupt, lambda e: "caught".print()).run()
KeyboardInterrupt.is_subclass(Exception).print()
Try(lambda: Try(lambda: KeyboardInterrupt.raise_()).except_(Exception, lambda e: "wrong".print()).run()).except_(KeyboardInterrupt, lambda e: "passed Exception".print()).run()
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().out == (
        "KeyboardInterrupt\ncaught\nFalse\npassed Exception\n"
    )
    assert poop_class_of(KeyboardInterrupt()) is MIRRORS["KeyboardInterrupt"]


def test_base_exception_is_the_root_every_mirror_sits_under(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # As in CPython's tree, `except_(BaseException, …)` catches what
    # `except_(Exception, …)` lets through, and a program subclasses it (ADR 294).
    source = """
Try(lambda: exit(3)).except_(BaseException, lambda e: e.class_name().print()).run()
Try(lambda: KeyboardInterrupt.raise_()).except_(BaseException, lambda e: e.class_name().print()).run()
class Stop(BaseException):
    pass
Try(lambda: Try(lambda: Stop.raise_("s")).except_(Exception, lambda e: "wrong".print()).run()).except_(BaseException, lambda e: e.message().print()).run()
Exception.is_subclass(BaseException).print()
SystemExit.is_subclass(BaseException).print()
CancelledError.is_subclass(BaseException).print()
BaseExceptionGroup.is_subclass(BaseException).print()
BaseException.print()
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().out == (
        "SystemExit\nKeyboardInterrupt\ns\nTrue\nTrue\nTrue\nTrue\nBaseException\n"
    )


def test_unbound_local_error_is_mirrored_under_name_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Reading a method's local before its assignment raises it, and a
    # handler used to be told `NameError` (ADR 294).
    source = """
class A:
    def f(self):
        x = n
        n = 3
        return x
Try(lambda: A().f()).except_(UnboundLocalError, lambda e: e.class_name().print()).run()
Try(lambda: A().f()).except_(NameError, lambda e: e.class_name().print()).run()
UnboundLocalError.is_subclass(NameError).print()
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "UnboundLocalError\nUnboundLocalError\nTrue\n"


def test_ioerror_and_environment_error_name_the_oserror_mirror(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `IOError is OSError` and `EnvironmentError is OSError` in Python (ADR 294).
    source = """
Try(lambda: OSError.raise_("x")).except_(IOError, lambda e: e.class_name().print()).run()
Try(lambda: Path("/no/such/file").read_text()).except_(EnvironmentError, lambda e: e.class_name().print()).run()
(IOError == OSError).print()
(EnvironmentError == OSError).print()
"""
    Interpreter().run_source(source)
    assert capsys.readouterr().out == "OSError\nFileNotFoundError\nTrue\nTrue\n"


def test_an_alias_is_reserved_as_the_mirror_names_are() -> None:
    from poop.errors import ValidationError  # noqa: PLC0415 — the refusal's class

    with pytest.raises(ValidationError, match="'IOError' is a POOP builtin name"):
        Interpreter().run_source("IOError = 5\n")


# `raise_` as a real message


def test_raise_from_a_computed_class() -> None:
    """`RaiseTransformer` matched a literal uppercase Name, so every other way
    of naming the same class answered `does not understand #raise_`."""
    Interpreter().run_source(
        "err = ValueError\n"
        'Try(lambda: err.raise_("boom")).except_(\n'
        "    ValueError, lambda e: e.message()\n"
        ").run()\n"
    )


def test_raise_from_a_class_read_out_of_a_collection() -> None:
    Interpreter().run_source(
        'errors = {"e": ValueError}\n'
        'Try(lambda: errors.at("e").raise_("boom")).except_(\n'
        "    ValueError, lambda e: e.message()\n"
        ").run()\n"
    )


def test_a_handler_can_re_raise_what_it_caught(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The one that matters: `Try` swallows an exception as soon as a handler
    # matches and `raise` is banned, so before this there was no way to
    # re-raise at all.
    Interpreter().run_source(
        "Try(lambda:\n"
        '    Try(lambda: ValueError.raise_("original")).except_(\n'
        "        ValueError, lambda e: e.kind().raise_(e.message())\n"
        "    ).run()\n"
        ').except_(ValueError, lambda e: ("re-raised: " + e.message()).print()).run()\n'
    )
    assert capsys.readouterr().out == "re-raised: original\n"


def test_a_user_error_class_answers_raise() -> None:
    Interpreter().run_source(
        "class MyError(Exception):\n"
        "    pass\n"
        'Try(lambda: MyError.raise_("mine")).except_(\n'
        "    MyError, lambda e: e.message()\n"
        ").run()\n"
    )


def test_a_class_that_is_not_an_error_cannot_be_raised(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The rewrite assumed any capitalized receiver was raisable, so this
    # answered `A() takes no arguments` — the constructor of a class the
    # program never asked to build.
    Interpreter().run_source(
        "class A(Object):\n"
        "    pass\n"
        'Try(lambda: A.raise_("x")).except_(Exception, lambda e: e.message().print())'
        ".run()\n"
    )
    assert "A cannot be raised" in capsys.readouterr().out


def test_raise_carries_keyword_arguments() -> None:
    """An exception whose fields arrive by keyword must still be raisable."""
    Interpreter().run_source(
        "class MyError(Exception):\n"
        "    def __init__(self, message, code):\n"
        "        super().__init__(message)\n"
        "        self.code = code\n"
        'Try(lambda: MyError.raise_("boom", code=42)).except_(\n'
        "    MyError, lambda e: e.message()\n"
        ").run()\n"
    )


def test_raise_keeps_no_keyword_for_itself(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `cls` is the name the class-side message gives its own receiver, which
    # is the one keyword it could take away from a program's exception.
    Interpreter().run_source(
        "class Tagged(Exception):\n"
        "    def __init__(self, cls):\n"
        "        self.cls = cls\n"
        'Try(lambda: Tagged.raise_(cls="x")).except_(\n'
        "    Tagged, lambda e: e.cls.print()\n"
        ").run()\n"
    )
    assert capsys.readouterr().out.strip() == "x"


def test_a_class_that_is_not_an_error_refuses_any_keyword(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "class Plain(Object):\n"
        "    pass\n"
        'Try(lambda: Plain.raise_(cls="x")).except_(\n'
        "    Exception, lambda e: e.message().print()\n"
        ").run()\n"
    )
    assert capsys.readouterr().out.strip() == (
        "Plain cannot be raised — only a class descending from Exception can"
    )


def test_the_end_of_input_has_a_mirror() -> None:
    """`Str.input` is the one message that reads from outside the program.

    The reachability argument in this module's docstring was one short: end of
    input needs no files and no modules, only a pipe, and a program could not
    name what it was catching.
    """
    assert "EOFError" in MIRRORS
    assert isinstance(EOFError("x"), MIRRORS["EOFError"])
    assert not isinstance(ValueError("x"), MIRRORS["EOFError"])
    assert MIRRORS["EOFError"].name() == Str("EOFError")


def test_the_unicode_family_is_mirrored_under_value_error() -> None:
    assert issubclass(MIRRORS["UnicodeError"], MIRRORS["ValueError"])
    for name in ("UnicodeEncodeError", "UnicodeDecodeError", "UnicodeTranslateError"):
        assert issubclass(MIRRORS[name], MIRRORS["UnicodeError"])


# The mirrors inherit `BaseException`, so `args`, `add_note` and
# `with_traceback` arrived on all 17 — plus `obj` on AttributeError and `value`
# on StopIteration. `dir` listed them, so `:methods ValueError` advertised
# names the caught error already refused, and what they answered said they were
# not POOP's: a raw tuple, a raw method descriptor, and a refusal naming
# `BaseException` and a `'str' object` no program mentioned.
@pytest.mark.parametrize("kind", sorted(MIRRORS))
@pytest.mark.parametrize("name", ["args", "add_note", "with_traceback"])
def test_a_mirror_refuses_the_names_it_inherited_from_baseexception(
    kind: MirrorName, name: str
) -> None:
    with pytest.raises(MessageNotUnderstood, match=f"#{name} is Python's"):
        getattr(MIRRORS[kind], name)


@pytest.mark.parametrize("kind", sorted(MIRRORS))
@pytest.mark.parametrize("name", ["args", "add_note", "with_traceback"])
def test_dir_does_not_advertise_a_refused_name(kind: MirrorName, name: str) -> None:
    assert name not in dir(MIRRORS[kind])


def test_args_is_an_instance_s_to_answer() -> None:
    with pytest.raises(MessageNotUnderstood, match="a caught error answers #args"):
        MIRRORS["ValueError"].args  # noqa: B018


def test_a_name_only_one_native_carries_is_refused_only_there() -> None:
    # `obj` and `value` ride on the metaclass with the other three, so the
    # refusal asks the native before claiming a name is Python's.
    with pytest.raises(MessageNotUnderstood, match="#obj is Python's"):
        MIRRORS["AttributeError"].obj  # noqa: B018
    # A caught or built one answers it: a generator's return value.
    with pytest.raises(MessageNotUnderstood, match="a caught error answers #value"):
        MIRRORS["StopIteration"].value  # noqa: B018
    # ValueError has neither in CPython, so neither sentence would be true.
    with pytest.raises(MessageNotUnderstood, match="try :methods"):
        MIRRORS["ValueError"].obj  # noqa: B018
    with pytest.raises(MessageNotUnderstood, match="try :methods"):
        MIRRORS["ValueError"].value  # noqa: B018


def test_the_class_and_the_caught_error_agree_on_a_python_attribute() -> None:
    # The disagreement the item was: the instance side refused it while the
    # class advertised it. Both refuse now.
    error = Error(MIRRORS["ValueError"]("m"))
    with pytest.raises(MessageNotUnderstood):
        error.with_traceback  # noqa: B018
    with pytest.raises(MessageNotUnderstood):
        MIRRORS["ValueError"].with_traceback  # noqa: B018


def test_the_class_side_messages_still_answer() -> None:
    assert MIRRORS["ValueError"].name() == Str("ValueError")
    assert MIRRORS["ValueError"].superclass() is MIRRORS["Exception"]
    with pytest.raises(ValueError, match="still raisable"):
        MIRRORS["ValueError"].raise_("still raisable")


def test_mirror_names_match_the_hierarchy() -> None:
    # `MirrorName` exists so a type checker can hold the keys; this keeps the
    # literal and the table it describes from drifting apart.
    assert set(MIRROR_NAMES) == set(MIRRORS)
    assert len(MIRROR_NAMES) == len(MIRRORS)


# The instance side: an exception a program *built* is a whole POOP object.


def test_a_built_exception_answers_message_and_kind() -> None:
    e = MIRRORS["ValueError"]("x")
    assert e.message() == Str("x")
    assert e.kind() is MIRRORS["ValueError"]
    assert e.kind().name() == Str("ValueError")


def test_a_built_exception_can_be_raised_later(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'Try(lambda: ValueError("x").raise_())'
        ".except_(ValueError, lambda e: e.message().print()).run()"
    )
    assert capsys.readouterr().out == "x\n"


def test_a_user_subclass_with_a_field_is_raised_and_caught(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "class Field(Exception):\n"
        "    def __init__(self, code):\n"
        "        self.code = code\n"
        '        super().__init__("code")\n'
        "Try(lambda: Field(7).raise_())"
        ".except_(Field, lambda e: e.kind().name().print()).run()"
    )
    assert capsys.readouterr().out == "Field\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('ValueError("x").print()', "ValueError: x"),
        ("ValueError().print()", "ValueError"),
        ('ValueError("x").repr().print()', "ValueError: x"),
        # A sequence's `print` writes `str` of each element, and an
        # exception's `str` is its bare message; its displayed form is the
        # sequence's `repr`'s to show.
        ('[ValueError("x")].repr().print()', "[ValueError: x]"),
    ],
    ids=["print", "empty_message", "repr", "nested"],
)
def test_a_built_exception_prints_as_a_caught_one_does(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(source)
    assert capsys.readouterr().out.strip() == expected


def test_str_of_a_built_exception_stays_the_bare_message() -> None:
    # `poop_message`, CPython's traceback and a program's own `__str__`
    # override all read `str(exc)`; the displayed form is `print`'s.
    assert str(MIRRORS["ValueError"]("x")) == "x"


def test_a_built_exception_refuses_with_traceback() -> None:
    with pytest.raises(MessageNotUnderstood) as exc_info:
        MIRRORS["ValueError"]("x").with_traceback  # noqa: B018
    assert str(exc_info.value) == (
        "ValueError does not understand #with_traceback — "
        "#with_traceback is Python's; POOP does not offer it"
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('e = ValueError("x", 5)\ne.args.repr().print()', "('x', 5)"),
        ('e = ValueError("x")\ne.args = [1, 2]\ne.args.repr().print()', "(1, 2)"),
        ('ValueError("x").add_note("n").print()', "None"),
        ('OSError(2, "gone").args.repr().print()', "(2, 'gone')"),
        (
            "class Field(Exception):\n"
            "    def __init__(self, code):\n"
            "        self.code = code\n"
            "Field(7).args.repr().print()",
            "(7,)",
        ),
        (
            'Try(lambda: ValueError("x").set_attr("args", 5)).except_('
            "TypeError, lambda e: e.message().print()).run()",
            "#args expects a collection, got an int",
        ),
    ],
    ids=["read", "assigned", "note", "natives", "never_sent_to_super", "refused"],
)
def test_a_built_exception_answers_args_and_add_note(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(source)
    assert capsys.readouterr().out == f"{expected}\n"


def test_a_name_only_one_native_carries_is_refused_only_there_on_instances() -> None:
    with pytest.raises(MessageNotUnderstood, match="Python's"):
        MIRRORS["AttributeError"]("x").obj  # noqa: B018 — the read is the message
    with pytest.raises(MessageNotUnderstood, match="try :methods"):
        MIRRORS["ValueError"]("x").obj  # noqa: B018


def test_a_built_exception_does_not_advertise_a_refused_name() -> None:
    listed = {str(name) for name in MIRRORS["ValueError"]("x").dir()}
    assert {"message", "kind", "raise_", "print", "args", "add_note"} <= listed
    assert "with_traceback" not in listed


# `raise_from`: `raise X from Y`, sent to the built `X`


def _outer(source: str) -> BaseException:
    """The exception a program let escape, as CPython left it."""
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(source)
    escaped = info.value.__cause__
    assert escaped is not None
    return escaped


def test_raise_from_a_caught_error_sets_its_exception_as_the_cause() -> None:
    escaped = _outer(
        "Try(lambda: 1 / 0).except_(\n"
        '    ZeroDivisionError, lambda e: KeyError("outer").raise_from(e)\n'
        ").run()\n"
    )
    assert isinstance(escaped, KeyError)
    assert isinstance(escaped.__cause__, ZeroDivisionError)


def test_raise_from_a_built_exception_uses_it_as_it_is() -> None:
    escaped = _outer('KeyError("outer").raise_from(ValueError("inner"))\n')
    assert isinstance(escaped.__cause__, ValueError)
    assert str(escaped.__cause__) == "inner"
    assert escaped.__suppress_context__


def test_raise_from_none_suppresses_the_context() -> None:
    escaped = _outer(
        "Try(lambda: 1 / 0).except_(\n"
        '    ZeroDivisionError, lambda e: KeyError("outer").raise_from(None)\n'
        ").run()\n"
    )
    assert escaped.__cause__ is None
    assert escaped.__suppress_context__


@pytest.mark.parametrize(
    ("arguments", "got"),
    [
        ("5", "an int"),
        ("ValueError", "the class ValueError"),
        ("", "nothing"),
        ('ValueError("a"), ValueError("b")', "2 arguments"),
    ],
    ids=["value", "class", "nothing", "two"],
)
def test_raise_from_refuses_anything_but_one_exception_or_none(
    arguments: str, got: str
) -> None:
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(f'KeyError("outer").raise_from({arguments})\n')
    assert info.value.message == (
        f"TypeError: #raise_from takes an exception or none, got {got}"
    )


def test_raise_on_a_built_exception_refuses_an_argument_in_cpythons_shape() -> None:
    # No hint to give, so CPython's sentence, with the exception's class named.
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source('ValueError("x").raise_(1)\n')
    assert info.value.message == (
        "TypeError: ValueError.raise_() takes 1 positional argument but 2 were given"
    )


def test_timeout_error_is_raised_and_reported() -> None:
    with pytest.raises(ExecutionError, match="TimeoutError: slow"):
        Interpreter().run_source('TimeoutError.raise_("slow")')


def test_timeout_error_sits_under_os_error_as_in_cpython(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "TimeoutError.is_subclass(Exception).print()\n"
        "TimeoutError.superclass().name().print()\n"
        'Try(lambda: TimeoutError.raise_("x")).except_(\n'
        "    OSError, lambda e: e.kind().name().print()\n"
        ").run()\n"
    )
    assert capsys.readouterr().out == "True\nOSError\nTimeoutError\n"


def test_os_error_class_points_at_the_caught_error_for_its_fields() -> None:
    with pytest.raises(
        ExecutionError,
        match="OSError does not understand #errno — #errno is Python's; "
        "a caught error answers #errno",
    ):
        Interpreter().run_source("OSError.errno")


@pytest.mark.parametrize(
    ("name", "parent"),
    [
        ("BlockingIOError", "OSError"),
        ("ChildProcessError", "OSError"),
        ("ConnectionError", "OSError"),
        ("BrokenPipeError", "ConnectionError"),
        ("ConnectionAbortedError", "ConnectionError"),
        ("ConnectionRefusedError", "ConnectionError"),
        ("ConnectionResetError", "ConnectionError"),
        ("InterruptedError", "OSError"),
        ("ProcessLookupError", "OSError"),
    ],
)
def test_the_os_error_family_is_mirrored_whole(
    name: str, parent: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # ADR 237: a program meets each of these through `Os`, `Subprocess` or the
    # network, so each is a class it names.
    Interpreter().run_source(f"{name}.superclass().name().print()")
    assert capsys.readouterr().out == f"{parent}\n"


def test_a_caught_os_error_answers_its_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'Try(lambda: Path("/no/such/dir/f.txt").read_text()).except_(\n'
        "    OSError,\n"
        "    lambda e: [e.kind().name(), e.errno == Errno.ENOENT, e.strerror,\n"
        "               e.filename, e.filename2].print(),\n"
        ").run()\n"
        "Try(lambda: Os.kill(999999999, 0)).except_(\n"
        "    ProcessLookupError, lambda e: (e.errno == Errno.ESRCH).print()\n"
        ").run()\n"
    )
    assert capsys.readouterr().out == (
        "FileNotFoundError True No such file or directory /no/such/dir/f.txt None\n"
        "True\n"
    )


def test_an_os_error_built_from_its_fields_reads_as_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'OSError(2, "gone", "f.txt").print()\n'
        'OSError(Errno.EPIPE, "broken").kind().name().print()\n'
        'e = OSError("plain")\n'
        "[e.errno, e.strerror].print()\n"
        "e.errno = 5\n"
        "e.errno.print()\n"
        'BlockingIOError(Errno.EAGAIN, "again", 3).characters_written.print()\n'
    )
    assert capsys.readouterr().out == (
        "FileNotFoundError: [Errno 2] gone: 'f.txt'\nBrokenPipeError\nNone None\n5\n3\n"
    )


@pytest.mark.parametrize(
    ("name", "parent"),
    [
        ("ImportError", "Exception"),
        ("ModuleNotFoundError", "ImportError"),
        ("ImportCycleError", "ImportError"),
        ("MemoryError", "Exception"),
        ("BufferError", "Exception"),
        ("ReferenceError", "Exception"),
    ],
)
def test_import_memory_and_buffer_errors_are_mirrored(
    name: str, parent: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # ADR 238: each reached a handler as `Exception` before.
    Interpreter().run_source(f"{name}.superclass().name().print()")
    assert capsys.readouterr().out == f"{parent}\n"


def test_a_buffer_resized_under_a_view_is_a_buffer_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'b = Io.BytesIO(b"abc")\n'
        "view = b.getbuffer()\n"
        'Try(lambda: b.write(b"more" * 100)).except_(\n'
        "    BufferError, lambda e: e.kind().name().print()\n"
        ").run()\n"
    )
    assert capsys.readouterr().out.startswith("BufferError\n")


def test_a_missing_module_in_a_pickle_is_a_module_not_found_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'Try(lambda: Pickle.loads(b"cnosuchmodule\\nthing\\n.")).except_(\n'
        "    ImportError, lambda e: e.kind().name().print()\n"
        ").run()\n"
        'ImportError("gone", name="m").name.print()\n'
    )
    assert capsys.readouterr().out == "ModuleNotFoundError\nm\n"


def test_cancelled_error_is_a_root_outside_exception(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "CancelledError.is_subclass(Exception).print()\nCancelledError.name().print()\n"
    )
    assert capsys.readouterr().out == "False\nCancelledError\n"


def test_an_exception_handler_does_not_catch_a_cancellation() -> None:
    with pytest.raises(ExecutionError, match="CancelledError"):
        Interpreter().run_source(
            "Try(lambda: CancelledError.raise_()).except_(\n"
            '    Exception, lambda e: "caught".print()\n'
            ").run()\n"
        )


def test_a_cancellation_is_named_as_a_cause(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        "Try(lambda: TimeoutError().raise_from(CancelledError())).except_(\n"
        "    TimeoutError, lambda e: e.cause().kind().name().print()\n"
        ").run()\n"
    )
    assert capsys.readouterr().out == "CancelledError\n"


@pytest.mark.parametrize("child", ["Exception", "CancelledError", "SystemExit"])
def test_one_root_holds_the_instance_side(child: str) -> None:
    # `BaseException` is the one root, as in CPython's tree, and the others
    # sit under it, so its instance side is the one every mirror inherits
    # (ADR 294).
    message = vars(MIRRORS["BaseException"])["message"]
    assert getattr(message, "__func__", message).__qualname__ == "BaseException.message"
    mirror = getattr(mirrors, child)
    assert "message" not in vars(mirror)
    assert any("message" in vars(base) for base in mirror.__mro__[1:])


def test_an_os_error_with_an_init_of_its_own_holds_what_it_passes_up(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source("""
class Missing(OSError):
    def __init__(self, path, code):
        super().__init__(code, "gone", path)
        self.code = code


class Silent(OSError):
    def __init__(self, path, code):
        self.code = code


class Worded(FileNotFoundError):
    def __init__(self, path, *, where):
        super().__init__(path + " is not in " + where)


shown = lambda e: [e.args, e.errno, e.strerror, e.filename].repr().print()
shown(Missing("a.txt", 2))
shown(Silent("a.txt", 2))
shown(Worded("a.txt", where="here"))
Try(lambda: Missing.raise_("a.txt", 2)).except_(OSError, lambda e: shown(e)).run()
""")
    assert capsys.readouterr().out == (
        "[(2, 'gone'), 2, 'gone', 'a.txt']\n"
        "[(), None, None, None]\n"
        "[('a.txt is not in here',), None, None, None]\n"
        "[(2, 'gone'), 2, 'gone', 'a.txt']\n"
    )


def test_an_os_error_built_from_its_own_parts_has_no_errno(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source("""
error = Urllib.error.HTTPError("http://a.example/", 404, "Gone", None, None)
[error.args, error.errno, error.strerror, error.filename].repr().print()
error = Smtplib.SMTPResponseException(550, b"no")
[error.args, error.errno, error.strerror].repr().print()
""")
    assert capsys.readouterr().out == (
        "[(), None, None, 'http://a.example/']\n[(550, b'no'), None, None]\n"
    )


def test_a_subclass_of_blocking_io_error_reads_a_number_as_its_file(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source("""
class Busy(BlockingIOError):
    limit = 1


Busy(11, "busy", 7).filename.print()
BlockingIOError(11, "busy", 7).characters_written.print()
""")
    assert capsys.readouterr().out == "7\n7\n"


def test_the_name_an_error_is_about_is_a_str(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source("""
AttributeError("gone", name="size").name.upper().print()
NameError("gone").name.print()
error = NameError("gone", name="x")
error.name = "y"
error.name.upper().print()
""")
    assert capsys.readouterr().out == "SIZE\nNone\nY\n"
