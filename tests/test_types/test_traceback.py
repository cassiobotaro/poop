import traceback

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.traceback_ import Traceback

_ACCOUNT = """
class Account(object):
    def withdraw(self, n):
        return self.check(n)

    def check(self, n):
        return 1 / n

"""

_ACCOUNT_TRACE = """\
Traceback (most recent call last):
  File "bank.py", line 9, in <block>
    Try(lambda: Account().withdraw(0)).except_(
                ~~~~~~~~~~~~~~~~~~^^^
  File "bank.py", line 4, in withdraw
    return self.check(n)
           ~~~~~~~~~~^^^
  File "bank.py", line 7, in check
    return 1 / n
           ~~^~~
ZeroDivisionError: division by zero
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source, "bank.py")
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_traceback_mirrors_three_names_of_traceback_s_all() -> None:
    mirrored = {name for name in vars(Traceback) if is_message(name)}
    assert mirrored == {"format_exception", "format_exc", "print_exc"}
    assert mirrored <= set(traceback.__all__)


def test_traceback_is_named_traceback(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Traceback.name().print()", capsys) == "Traceback\n"


def test_traceback_has_no_instances() -> None:
    assert (
        "TypeError: Traceback has no instances — send its functions to the "
        "class, as in Traceback.format_exc()"
    ) in _refusal("Traceback()")


def test_traceback_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Traceback = 1")


def test_format_exc_answers_the_uncaught_report(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _ACCOUNT
        + """Try(lambda: Account().withdraw(0)).except_(
    ZeroDivisionError, lambda e: Traceback.format_exc().print(end="")
).run()
"""
    )
    assert _printed(source, capsys) == _ACCOUNT_TRACE


def test_format_exception_answers_one_line_to_an_item(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _ACCOUNT
        + """Try(lambda: Account().withdraw(0)).except_(
    ZeroDivisionError,
    lambda e: Traceback.format_exception(e).do(lambda line: line.print(end="")),
).run()
"""
    )
    assert _printed(source, capsys) == _ACCOUNT_TRACE


def test_format_exception_answers_a_list_of_lines(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: 1 / 0).except_(
    ZeroDivisionError, lambda e: Traceback.format_exception(e).len().print()
).run()
Try(lambda: 1 / 0).except_(
    ZeroDivisionError,
    lambda e: Traceback.format_exception(e).all(lambda l: l.endswith("\\n")).print(),
).run()
"""
    assert _printed(source, capsys) == "5\nTrue\n"


def test_a_negative_limit_keeps_the_innermost_frames(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _ACCOUNT
        + """Try(lambda: Account().withdraw(0)).except_(
    ZeroDivisionError, lambda e: Traceback.format_exc(-1).print(end="")
).run()
"""
    )
    assert _printed(source, capsys) == (
        "Traceback (most recent call last):\n"
        '  File "bank.py", line 7, in check\n'
        "    return 1 / n\n"
        "           ~~^~~\n"
        "ZeroDivisionError: division by zero\n"
    )


def test_a_positive_limit_keeps_the_outermost_frames(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _ACCOUNT
        + """Try(lambda: Account().withdraw(0)).except_(
    ZeroDivisionError,
    lambda e: Traceback.format_exception(e, limit=1).len().print(),
).run()
"""
    )
    assert _printed(source, capsys) == "5\n"


def test_a_limit_of_zero_leaves_the_sentence_alone(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: 1 / 0).except_(
    ZeroDivisionError, lambda e: Traceback.format_exc(0).print(end="")
).run()
"""
    assert _printed(source, capsys) == "ZeroDivisionError: division by zero\n"


_CHAINED = """
class Config(object):
    def load(self):
        return Try(lambda: {}.at("port")).except_(
            KeyError, lambda e: ValueError("no port").raise_from(e)
        ).run()

Try(lambda: Config().load()).except_(
    ValueError, lambda e: Traceback.format_exc(chain=CHAIN).print(end="")
).run()
"""


def test_the_chain_is_laid_out_as_the_uncaught_report_lays_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(_CHAINED.replace("CHAIN", "True"), capsys)
    assert printed.count("Traceback (most recent call last):") == 2
    assert (
        "\nThe above exception was the direct cause of the following exception:\n\n"
    ) in printed
    assert printed.index("KeyError") < printed.index("ValueError: no port")
    assert printed.endswith("ValueError: no port\n")


def test_chain_false_leaves_the_chain_out(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(_CHAINED.replace("CHAIN", "False"), capsys)
    assert printed.count("Traceback (most recent call last):") == 1
    assert "KeyError: dict has no key" not in printed


def test_an_error_never_raised_is_its_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
lines = Traceback.format_exception(ValueError("bad"))
lines.len().print()
lines.at(0).print(end="")
"""
    assert _printed(source, capsys) == "1\nValueError: bad\n"


def test_outside_a_handler_nothing_is_being_handled(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'Traceback.format_exc().print(end="")\nTraceback.print_exc()'
    Interpreter().run_source(source)
    captured = capsys.readouterr()
    assert captured.out == "NoneType: None\n"
    assert captured.err == "NoneType: None\n"


def test_print_exc_writes_to_standard_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _ACCOUNT
        + """Try(lambda: Account().withdraw(0)).except_(
    ZeroDivisionError, lambda e: Traceback.print_exc()
).run()
"""
    )
    Interpreter().run_source(source, "bank.py")
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == _ACCOUNT_TRACE


def test_print_exc_writes_to_the_file_it_is_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
out = Io.StringIO()
Try(lambda: 1 / 0).except_(
    ZeroDivisionError, lambda e: Traceback.print_exc(file=out)
).run()
out.getvalue().splitlines().at(-1).print()
"""
    assert _printed(source, capsys) == "ZeroDivisionError: division by zero\n"


def test_the_repl_quotes_an_earlier_input(
    capsys: pytest.CaptureFixture[str],
) -> None:
    interpreter = Interpreter()
    namespace = interpreter.new_namespace()
    interpreter.run_source_repl(
        "class A(object):\n    def f(self):\n        return 1 / 0\n",
        namespace,
        "<repl-1>",
    )
    interpreter.run_source_repl(
        "Try(lambda: A().f()).except_(ZeroDivisionError, "
        'lambda e: Traceback.format_exc().print(end="")).run()\n',
        namespace,
        "<repl-2>",
    )
    printed = capsys.readouterr().out
    assert '  File "<repl-1>", line 3, in f\n    return 1 / 0\n' in printed


def test_a_block_s_frame_is_named_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: 1 / 0).except_(
    ZeroDivisionError, lambda e: Traceback.format_exc().print(end="")
).run()
"""
    assert ", in <block>\n" in _printed(source, capsys)


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Traceback.format_exception(5)",
            "#format_exception's exc must be an error, got an int",
        ),
        (
            "Traceback.format_exc('1')",
            "#format_exc's limit must be an int, got a str",
        ),
        (
            "Traceback.format_exception(ValueError('x'), limit=True)",
            "#format_exception's limit must be an int, got a bool",
        ),
        (
            "Traceback.print_exc(file=1)",
            "#print_exc's file must be a file opened as text, got an int",
        ),
        (
            "Traceback.print_exc('5')",
            "#print_exc's limit must be an int, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    assert f"TypeError: {refusal}" in _refusal(source)


def test_a_thread_s_error_with_no_program_frame_is_still_reported(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # A message handed as the target raises from POOP's own code: no frame of
    # the program's is in its traceback, so the report quotes no source.
    source = """
t = Threading.Thread(target=Async.current_task, name="worker")
t.start()
t.join()
"after".print()
"""
    Interpreter().run_source(source)
    captured = capsys.readouterr()
    assert captured.out == "after\n"
    assert captured.err == (
        "Exception in thread worker:\n"
        "RuntimeError: no running event loop — send #current_task inside an "
        "async method\n"
    )
