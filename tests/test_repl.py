import ast
import codeop
import io
import re
import readline
import sys
from pathlib import Path

import pytest

from poop import repl, validators
from poop.errors import ExecutionError, ParseError, ValidationError
from poop.explain import SNIPPETS, forbidden_calls, snippet_for
from poop.interpreter import Interpreter
from poop.repl import (
    _CYAN,
    Repl,
    _displaying_through,
    _indent_for,
    _is_safe_expr,
    _PoopCompleter,
    _readline_input,
    _rl_color,
    _save_history,
    _setup_readline,
    _value_text,
)
from poop.report import format_error, report
from poop.transformers import DEFAULT_NAMESPACE
from poop.types.boolean import true
from poop.types.int import Int
from poop.types.none import none
from poop.types.string import Str
from poop.validators import DEFAULT_VALIDATORS
from tests._support import FeedInput, console

_DEFAULT_CALLS = forbidden_calls(DEFAULT_VALIDATORS)


def test_namespace_persists_across_calls(repl: Repl) -> None:
    ns = repl._ns
    repl._interpreter.run_source_repl("x = 42", ns)
    repl._interpreter.run_source_repl("y = x + 1", ns)
    assert ns["y"] == Int(43)


def test_repl_initial_namespace_contains_poop_bindings(repl: Repl) -> None:
    ns = repl._ns
    assert "_poop_true" in ns
    assert "_poop_false" in ns
    assert "_poop_int" in ns


def test_parse_error_does_not_kill_repl_namespace(repl: Repl) -> None:
    ns = repl._ns
    repl._interpreter.run_source_repl("x = 1", ns)
    with pytest.raises(ParseError):
        repl._interpreter.run_source_repl("def :", ns)
    assert "x" in ns


def test_validation_error_does_not_kill_repl_namespace(repl: Repl) -> None:
    ns = repl._ns
    repl._interpreter.run_source_repl("x = 1", ns)
    with pytest.raises(ValidationError):
        repl._interpreter.run_source_repl("if True:\n    pass", ns)
    assert "x" in ns


def test_execution_error_does_not_kill_repl_namespace(repl: Repl) -> None:
    ns = repl._ns
    repl._interpreter.run_source_repl("x = 1", ns)
    with pytest.raises(ExecutionError):
        repl._interpreter.run_source_repl("y = 1 / 0", ns)
    assert "x" in ns
    assert "y" not in ns


def test_repl_namespace_is_independent_of_default_namespace(repl: Repl) -> None:
    ns = repl._ns
    repl._interpreter.run_source_repl("sentinel_var = 99", ns)
    assert "sentinel_var" not in DEFAULT_NAMESPACE


# --- _indent_for ---


@pytest.mark.parametrize(
    ("buffer", "indent"),
    [
        ([], ""),
        (["x = 1"], ""),
        (["class Foo:"], "    "),
        (["    def m(self):"], "        "),
        (["    x = 1"], "    "),
        (["class Foo:   "], "    "),
        (["class Foo:", "    pass"], "    "),
    ],
    ids=[
        "empty-buffer",
        "plain-line",
        "colon-adds-four",
        "nested-colon-adds-four-more",
        "indented-non-colon-keeps-indent",
        "colon-with-trailing-whitespace",
        "only-the-last-line-counts",
    ],
)
def test_indent_for(buffer: list[str], indent: str) -> None:
    assert _indent_for(buffer) == indent


# --- _setup_readline ---


def test_setup_readline_does_not_crash(tmp_path: Path) -> None:
    _setup_readline({}, tmp_path / "history")


def test_setup_readline_with_nonempty_namespace_does_not_crash(
    tmp_path: Path,
) -> None:
    _setup_readline({"x": 1, "_poop_true": True}, tmp_path / "history")


def test_no_readline_when_stdin_is_not_a_terminal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A `Repl` on a pipe used to read `~/.poop_history` and register a saver
    # for it — every test that built one rewrote the developer's history.
    calls: list[object] = []
    monkeypatch.setattr(repl, "_setup_readline", lambda *a: calls.append(a))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    Repl(Interpreter())
    assert calls == []


def test_the_default_history_is_the_home_file_on_a_terminal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[object] = []
    monkeypatch.setattr(repl, "_setup_readline", lambda ns, h: calls.append(h))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    Repl(Interpreter())
    assert calls == [Path.home() / ".poop_history"]


def test_a_given_history_is_used_whatever_stdin_is(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: list[object] = []
    monkeypatch.setattr(repl, "_setup_readline", lambda ns, h: calls.append(h))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    Repl(Interpreter(), history=tmp_path / "h")
    assert calls == [tmp_path / "h"]


# --- _save_history ---


def test_save_history_does_not_crash(tmp_path: Path) -> None:
    _save_history(tmp_path / "history")


# --- _displayhook ---


def test_displayhook_stores_value_in_namespace(repl: Repl) -> None:
    ns = repl._ns
    repl._displayhook(42)
    assert ns["_"] == 42


def test_displayhook_none_is_not_stored(repl: Repl) -> None:
    ns = repl._ns
    repl._displayhook(42)
    repl._displayhook(None)
    assert ns["_"] == 42


def test_displayhook_prints_repr(
    repl: Repl, capsys: pytest.CaptureFixture[str]
) -> None:
    repl._displayhook("hello")
    assert "'hello'" in capsys.readouterr().out


def test_displayhook_none_prints_nothing(
    repl: Repl, capsys: pytest.CaptureFixture[str]
) -> None:
    repl._displayhook(None)
    assert capsys.readouterr().out == ""


def test_displayhook_poop_none_prints_nothing(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `.print()` answers POOP none, which must not echo.
    repl._displayhook(none)
    assert capsys.readouterr().out == ""


def test_displayhook_poop_none_does_not_clobber_underscore(repl: Repl) -> None:
    ns = repl._ns
    repl._displayhook(Int(7))
    repl._displayhook(none)
    assert ns["_"] == Int(7)


# --- run() integration ---


def test_run_exits_on_eof(repl: Repl, feed_input: FeedInput) -> None:
    feed_input(EOFError())
    repl.run()


def test_run_ctrl_c_clears_buffer_and_continues(
    repl: Repl, feed_input: FeedInput
) -> None:
    feed_input(KeyboardInterrupt(), EOFError())
    repl.run()


def test_run_restores_displayhook_after_exit(repl: Repl, feed_input: FeedInput) -> None:
    original = sys.displayhook
    feed_input(EOFError())
    repl.run()
    assert sys.displayhook is original


def test_run_restores_displayhook_on_exception(
    repl: Repl, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = sys.displayhook

    def _bad_input(_prompt: str) -> str:
        raise RuntimeError("unexpected")

    monkeypatch.setattr("builtins.input", _bad_input)
    with pytest.raises(RuntimeError):
        repl.run()
    assert sys.displayhook is original


def test_run_survives_an_exception_outside_exception(
    repl: Repl, feed_input: FeedInput
) -> None:
    feed_input('BaseException("x").raise_()', "1 + 1", EOFError())
    repl.run()
    assert repl._ns["_"] == Int(2)


def test_run_stores_last_result_in_underscore(
    repl: Repl, feed_input: FeedInput
) -> None:
    feed_input("1 + 1", EOFError())
    repl.run()
    assert repl._ns.get("_") == Int(2)


def test_run_strips_a_byte_order_mark_from_the_first_line(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    # `poop <file>` decodes with `utf-8-sig`; the piped path reads line by line
    # through `input()`, which does not strip the mark, so a BOM-prefixed
    # program answered `invalid non-printable character U+FEFF`.
    feed_input('\ufeff"hi".print()', EOFError())
    repl.run()
    out = capsys.readouterr()
    assert "hi" in out.out
    assert "U+FEFF" not in out.err


def test_run_spends_the_mark_only_on_the_first_line(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    # A mark is only a mark at the head of the stream; later in the session
    # U+FEFF is an ordinary invalid character and still says so.
    feed_input("x = 1", "\ufeffx.print()", EOFError())
    repl.run()
    assert "U+FEFF" in capsys.readouterr().err


def test_run_poop_error_printed_to_stderr(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_input("if True:\n    pass\n", "", EOFError())
    repl.run()
    assert "poop:" in capsys.readouterr().err


def test_run_poop_error_shows_the_source_line_and_caret(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    # The REPL holds the source; it used to cite a line that had scrolled away.
    feed_input("print(x)", EOFError())
    repl.run()
    err = capsys.readouterr().err
    assert "  1 | print(x)" in err
    assert "    | ^" in err


def test_run_poop_error_does_not_repeat_the_position(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_input("print(x)", EOFError())
    repl.run()
    assert "(line 1, col 0)" not in capsys.readouterr().err


def test_run_runtime_error_lists_the_chain(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    # The REPL reports through the CLI's renderer, so it gets the chain too.
    feed_input(
        'Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: KeyError.raise_("x")).run()',
        EOFError(),
    )
    repl.run()
    assert (
        "During handling of the above exception, another exception occurred:"
        in capsys.readouterr().err.splitlines()
    )


def test_run_runtime_error_shows_the_source_line(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_input("1 / 0", EOFError())
    repl.run()
    # The console's own newline at Ctrl+D ends stderr; the report is above it.
    assert capsys.readouterr().err.rstrip("\n").splitlines()[-4:] == [
        '  File "<repl-1>", line 1, in <module>',
        "    1 / 0",
        "    ~~^~~",
        "ZeroDivisionError: division by zero",
    ]


def test_run_error_line_refers_to_the_current_input_not_an_earlier_one(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    # A method defined in one input raises when called from a later, multi-line
    # input. Each frame is quoted from the input it ran in: the call site from
    # the current buffer (line 3), the method's `raise` from the earlier one
    # (line 2), never one buffer's line against the other.
    feed_input(
        "class Foo:",
        "    def bar(self): ValueError.raise_('boom')",
        "",
        "x = (",
        "    99",
        "    + Foo().bar()",
        ")",
        EOFError(),
    )
    repl.run()
    lines = capsys.readouterr().err.rstrip("\n").splitlines()
    assert lines[-7:] == [
        '  File "<repl-2>", line 3, in <module>',
        "    + Foo().bar()",
        "      ~~~~~~~~~^^",
        '  File "<repl-1>", line 2, in bar',
        "    def bar(self): ValueError.raise_('boom')",
        "                   ~~~~~~~~~~~~~~~~~^^^^^^^^",
        "ValueError: boom",
    ]
    assert "    99" not in lines


# --- _PoopCompleter ---


def test_poop_completer_name_matches_user_vars() -> None:
    ns: dict[str, object] = {"foo": 1, "bar": 2}
    c = _PoopCompleter(ns)
    assert c.complete("fo", 0) == "foo"
    assert c.complete("fo", 1) is None


def test_poop_completer_hides_poop_internals() -> None:
    ns: dict[str, object] = {"_poop_true": True, "x": 1}
    c = _PoopCompleter(ns)
    assert c.complete("_poop", 0) is None


def test_poop_completer_no_builtins_leak() -> None:
    ns: dict[str, object] = {}
    c = _PoopCompleter(ns)
    assert c.complete("pri", 0) is None
    assert c.complete("len", 0) is None


def test_poop_completer_callable_gets_paren() -> None:
    ns: dict[str, object] = {"my_fn": lambda: None}
    c = _PoopCompleter(ns)
    assert c.complete("my", 0) == "my_fn("


def test_poop_completer_attr_matches() -> None:
    ns: dict[str, object] = {"n": Int(1)}
    c = _PoopCompleter(ns)
    result = c.complete("n.ab", 0)
    assert result == "n.abs("


def test_poop_completer_attr_hides_dunder() -> None:
    ns: dict[str, object] = {"n": Int(1)}
    c = _PoopCompleter(ns)
    assert c.complete("n.__", 0) is None


def test_poop_completer_attr_hides_every_private_name() -> None:
    # The completer filtered `__`-prefixed names only, so Tab offered
    # `x._value` — the raw Python value `_reject_private` exists to keep out of
    # user code — plus `_abc_impl` and `_eq_group`, POOP internals with no
    # meaning in the language. `dir()` and `:methods` never showed them.
    c = _PoopCompleter({"x": Str("abc")})
    assert c._attr_matches("x._") == []
    assert c.complete("x._val", 0) is None


def test_poop_completer_name_hides_every_private_binding() -> None:
    # `_poop_`-prefixed was the old filter; any other `_` key is machinery too.
    c = _PoopCompleter({"_poop_true": True, "_secret": 1, "x": 1})
    assert c._name_matches("_") == []


def test_poop_completer_does_not_run_a_property() -> None:
    # Deciding whether to append `(` used to read the attribute off the
    # *instance*, which runs a `property` getter: pressing Tab executed
    # program code.
    calls: list[str] = []

    class WithProperty:
        @property
        def trap(self) -> str:
            calls.append("ran")
            return "value"

    c = _PoopCompleter({"obj": WithProperty()})
    assert c._attr_matches("obj.tra") == ["obj.trap"]
    assert calls == []


def test_poop_completer_attr_bad_expr_returns_none() -> None:
    ns: dict[str, object] = {}
    c = _PoopCompleter(ns)
    assert c.complete("nonexistent.foo", 0) is None


def test_poop_completer_attr_does_not_call_function() -> None:
    calls: list[str] = []

    def danger() -> str:
        calls.append("called")
        return "value"

    ns: dict[str, object] = {"danger": danger}
    c = _PoopCompleter(ns)
    assert c.complete("danger().up", 0) is None
    assert calls == []


def test_poop_completer_attr_rejects_walrus() -> None:
    ns: dict[str, object] = {}
    c = _PoopCompleter(ns)
    assert c.complete("(x := 1).bit_l", 0) is None
    assert "x" not in ns


def test_poop_completer_attr_rejects_subscript() -> None:
    ns: dict[str, object] = {"lst": [Int(1)]}
    c = _PoopCompleter(ns)
    assert c.complete("lst[0].ab", 0) is None


def test_poop_completer_attr_allows_literal() -> None:
    ns: dict[str, object] = {}
    c = _PoopCompleter(ns)
    assert c.complete("'hi'.upp", 0) == "'hi'.upper("


# --- colorized output (rich, one console per stream) ---


@pytest.mark.parametrize(
    ("value", "plain", "style"),
    [
        (Int(1), "1", "yellow"),
        (Str("hello"), "'hello'", "green"),
        (true, "True", "blue"),
        (none, "None", ""),
    ],
    ids=["int-is-yellow", "str-is-quoted-green", "bool-is-blue", "other-is-unstyled"],
)
def test_value_text(value: object, plain: str, style: str) -> None:
    text = _value_text(value)
    assert text.plain == plain
    assert text.style == style


def test_value_text_asks_a_string_of_the_program_s_for_its_repr() -> None:
    class Loud(Str):
        def __repr__(self) -> str:
            return "LOUD"

    assert _value_text(Loud("x")).plain == "LOUD"


def test_print_value_emits_ansi_on_a_terminal() -> None:
    buf = io.StringIO()
    Repl(Interpreter(), out=console(buf, terminal=True))._print_value(Int(1))
    out = buf.getvalue()
    assert "\x1b[" in out
    assert "1" in out


def test_print_value_plain_when_not_a_terminal() -> None:
    buf = io.StringIO()
    Repl(Interpreter(), out=console(buf, terminal=False))._print_value(Int(1))
    assert buf.getvalue() == "1\n"


def test_diagnostics_and_values_colorize_per_stream() -> None:
    # `poop 2>err.log`: stdout a tty, stderr a file. The value echo colorizes
    # off stdout while the diagnostic must not leak ANSI into redirected stderr.
    out_buf, err_buf = io.StringIO(), io.StringIO()
    r = Repl(
        Interpreter(),
        out=console(out_buf, terminal=True),
        err=console(err_buf, terminal=False),
    )
    r._print_value(Int(1))
    r._error("boom")
    assert "\x1b[" in out_buf.getvalue()
    assert err_buf.getvalue() == "poop: boom\n"


def test_diagnostic_colorizes_when_only_stderr_is_a_terminal() -> None:
    # The reverse (`poop >out.txt`): stderr a tty, stdout a file. The
    # diagnostic must still colorize off stderr.
    err_buf = io.StringIO()
    Repl(
        Interpreter(),
        out=console(io.StringIO(), terminal=False),
        err=console(err_buf, terminal=True),
    )._error("boom")
    out = err_buf.getvalue()
    assert "\x1b[" in out
    assert "poop: boom" in out


def test_report_keeps_the_caret_aligned_and_plain_off_a_terminal() -> None:
    buf = io.StringIO()
    report(
        ValidationError("if is forbidden", 1, 0), "if x:", console(buf, terminal=False)
    )
    out = buf.getvalue()
    assert "\x1b[" not in out
    assert "  1 | if x:" in out
    assert "    | ^" in out


def test_report_syntax_highlights_the_line_on_a_terminal() -> None:
    buf = io.StringIO()
    report(
        ValidationError("if is forbidden", 1, 0), "if x:", console(buf, terminal=True)
    )
    out = buf.getvalue()
    assert "\x1b[" in out  # coloured
    assert "poop: if is forbidden" in out  # the message survives intact
    # the offending line is quoted, but the highlighter splits its tokens with
    # ANSI codes, so assert on the tokens rather than the contiguous line.
    assert "if" in out
    assert "x:" in out
    assert "^" in out  # caret preserved


def test_rl_color_plain_when_not_a_terminal() -> None:
    assert _rl_color(console(io.StringIO(), terminal=False), ">>>", _CYAN) == ">>>"


def test_rl_color_wraps_with_readline_markers_on_a_terminal() -> None:
    result = _rl_color(console(io.StringIO(), terminal=True), ">>>", _CYAN)
    assert result.startswith("\001")
    assert _CYAN in result
    assert ">>>" in result


# --- meta-commands ---


def test_meta_methods_lists_messages(
    repl: Repl, capsys: pytest.CaptureFixture[str]
) -> None:
    repl._meta(':methods "abc"')
    out = capsys.readouterr().out
    assert "upper" in out
    assert "understands" in out


def test_meta_methods_on_a_class_shows_the_class_side(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The class side is a documented protocol that `dir()` did not list, so
    # the REPL could not show it either — `Foo name` was reachable only by
    # already knowing it existed.
    ns = repl._ns
    repl._interpreter.run_source_repl("class Foo(Object):\n    pass\n", ns)
    capsys.readouterr()
    repl._meta(":methods Foo")
    out = capsys.readouterr().out
    assert "superclass" in out
    # And the header names the receiver, not the metaclass behind it.
    assert out.startswith("Foo understands ")
    assert "PoopMeta" not in out


def test_meta_methods_literal_answers_poop_messages(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The literal must go through the pipeline: "abc" is a POOP Str,
    # not a Python str — it answers at/print/class_name.
    repl._meta(':methods "abc"')
    out = capsys.readouterr().out
    assert "class_name" in out
    assert "print" in out


def test_meta_methods_hides_underscored_names(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repl._meta(':methods "abc"')
    out = capsys.readouterr().out
    assert "__init__" not in out
    assert "_value" not in out


def test_meta_methods_works_on_namespace_variable(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    ns = repl._ns
    repl._interpreter.run_source_repl("nums = [1, 2]", ns)
    repl._meta(":methods nums")
    out = capsys.readouterr().out
    assert "append" in out


def test_meta_methods_without_arg_shows_usage(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repl._meta(":methods")
    out = capsys.readouterr()
    assert "poop: usage: :methods <expr>" in out.err
    assert out.out == ""


def test_meta_methods_rejects_calls(
    repl: Repl, capsys: pytest.CaptureFixture[str]
) -> None:
    repl._meta(":methods danger()")
    err = capsys.readouterr().err
    assert "calls are not evaluated" in err


def test_meta_methods_unknown_name_reports_error(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repl._meta(":methods missing_thing")
    assert "poop:" in capsys.readouterr().err


def test_meta_methods_does_not_widen_the_builtins_allow_list(repl: Repl) -> None:
    # `:methods` evaluates on its own, and `eval` plants CPython's builtins in
    # a namespace that has none — so one `:methods 1` before the first input
    # made `SystemError` (and every other builtin) reachable for the whole session.
    ns = repl._ns
    repl._meta(":methods 1")
    with pytest.raises(ExecutionError, match="NameError: 'SystemError' is a Python"):
        repl._interpreter.run_source_repl("SystemError.print()", ns)


def test_meta_explain_statement_uses_validator_message(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repl._meta(":explain if")
    out = capsys.readouterr().out
    assert "if_true" in out
    assert "(line" not in out


def test_meta_explain_builtin_call(
    repl: Repl, capsys: pytest.CaptureFixture[str]
) -> None:
    repl._meta(":explain len")
    assert "obj.len()" in capsys.readouterr().out


def test_meta_explain_tstring(repl: Repl, capsys: pytest.CaptureFixture[str]) -> None:
    repl._meta(":explain tstring")
    assert "forbidden" in capsys.readouterr().out


def test_meta_explain_unknown_lists_known_constructs(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repl._meta(":explain banana")
    out = capsys.readouterr()
    # The sentence is a diagnostic, the listing an answer: one per stream.
    assert "poop: no :explain topic for 'banana'." in out.err
    assert out.out.startswith("Known constructs:")
    assert "if" in out.out


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("copyright", "'copyright' is a Python builtin POOP does not offer"),
        (
            "SystemError",
            "'SystemError' is a Python exception POOP does not mirror",
        ),
    ],
    ids=["builtin", "exception"],
)
def test_meta_explain_a_withheld_builtin_answers_the_executors_sentence(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
    name: str,
    expected: str,
) -> None:
    # No validator refuses these, so there is no topic — and "no :explain
    # topic" would send the reader looking for a ban that is not there.
    repl._meta(f":explain {name}")
    out = capsys.readouterr().out
    assert expected in out
    assert "no :explain topic" not in out


def test_meta_explain_unknown_does_not_claim_the_construct_is_allowed(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repl._meta(":explain banana")
    assert "may simply be allowed" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("topic", "expected"),
    [
        ("import", "is not a module POOP mirrors"),
        ("invert", "bit_invert"),
        ("tstring", "t-strings are forbidden"),
        ("class_keyword", "built from its bases alone"),
        ("dunder_def", "does_not_understand"),
        ("delattr", "del_attr"),
        ("__import__", "forbidden"),
    ],
)
def test_meta_explain_covers_banned_constructs(
    repl: Repl, topic: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    repl._meta(f":explain {topic}")
    assert expected in capsys.readouterr().out


# These three answer name *choices* rather than constructs — there is no word a
# learner could type at `:explain` to reach them, so they are topicless by
# design.
_EXPLAIN_EXEMPT = {
    "NoBuiltinShadowValidator",
    "NoNamespaceShadowValidator",
    "NoPoopPrefixValidator",
}


def test_every_validator_is_reachable_from_explain() -> None:
    # `:explain` answers with the validator's own message, reached by running a
    # snippet through it — so a validator that no topic trips can never be
    # explained, and the fallback says nothing is known about it. The
    # call-name topics are derived and cannot drift; the syntax snippets are
    # hand-written, which is how `import`, `invert`, the unary operators and
    # `type_alias` went missing in the first place.
    names = {id(o): n for n, o in vars(validators).items() if isinstance(o, type)}
    snippets = [snippet_for(t, _DEFAULT_CALLS) for t in _DEFAULT_CALLS | set(SNIPPETS)]

    def trips(validator: object, source: str | None) -> bool:
        if source is None:
            return False
        try:
            validator.validate(ast.parse(source))
        except ValidationError:
            return True
        return False

    unreachable = {
        names.get(id(type(v)), repr(v))
        for v in DEFAULT_VALIDATORS
        if not any(trips(v, s) for s in snippets)
    }
    assert sorted(unreachable - _EXPLAIN_EXEMPT) == []


def _reported_literals() -> list[str]:
    """Every plain string a validator hands to `self.report(...)`.

    Read out of the source, in the shape `test_doc_counts.py` uses for the
    README's numbers: restating the messages here would put them in a second
    place to keep in step, which is the drift being guarded against.
    Composed messages (f-strings, the `make_*_validator` tables) are not
    literals and are covered by the reachability test above.
    """
    found: list[str] = []
    for path in sorted(Path(validators.__file__).parent.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "report"
                and node.args
            ):
                continue
            arg = node.args[0]
            branches = [arg.body, arg.orelse] if isinstance(arg, ast.IfExp) else [arg]
            found += [
                b.value
                for b in branches
                if isinstance(b, ast.Constant) and isinstance(b.value, str)
            ]
    return found


def test_every_message_a_validator_composes_is_explained() -> None:
    # Reachability is not coverage. `no_subscript` grew a second message for a
    # *store* and the `subscript` snippet stayed `x[0]`, a load — so the
    # reader who wrote `xs[0] = 9`, was told to use `obj.at_put(key, value)`
    # and typed `:explain subscript` was shown the *reading* substitute, which
    # is the one the second message exists to stop them getting.
    interp = Interpreter()
    reported = {
        error.args[0]
        for topic in _DEFAULT_CALLS | set(SNIPPETS)
        for error in interp.validate_all(snippet_for(topic, _DEFAULT_CALLS) or "")
    }
    missing = [m for m in _reported_literals() if m not in reported]
    assert missing == []


def test_meta_explain_without_arg_shows_usage(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repl._meta(":explain")
    out = capsys.readouterr()
    assert "poop: usage: :explain <construct>" in out.err
    assert out.out == ""


def test_meta_explain_every_known_construct_produces_output(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    for construct in sorted(_DEFAULT_CALLS | set(SNIPPETS)):
        repl._meta(f":explain {construct}")
        out = capsys.readouterr().out
        # Asserting `"forbidden" in out` only proxies for "a validator spoke",
        # and holds by luck of wording. Assert the two non-explanations
        # directly.
        assert f"{construct} is allowed in POOP." not in out, construct
        assert "no :explain topic" not in out, construct


def test_meta_help_lists_commands(
    repl: Repl, capsys: pytest.CaptureFixture[str]
) -> None:
    repl._meta(":help")
    out = capsys.readouterr().out
    assert ":methods" in out
    assert ":explain" in out


def test_meta_help_shows_topics_that_exist(
    repl: Repl, capsys: pytest.CaptureFixture[str]
) -> None:
    repl._meta(":help")
    shown = re.findall(r":explain (\w+)", capsys.readouterr().out)
    assert shown
    for topic in shown:
        repl._meta(f":explain {topic}")
    assert "no :explain topic" not in capsys.readouterr().err


def test_meta_help_names_the_affordances(
    repl: Repl, capsys: pytest.CaptureFixture[str]
) -> None:
    # `_`, Tab completion and the history file existed and were documented
    # nowhere a user could find them.
    repl._meta(":help")
    out = capsys.readouterr().out
    assert "_  " in out
    assert "last result" in out
    assert "Tab" in out
    assert "complete" in out
    assert "history" in out


def test_meta_unknown_command_suggests_help(
    repl: Repl,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repl._meta(":banana")
    assert ":help" in capsys.readouterr().err


def test_run_dispatches_meta_command(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_input(":explain if", EOFError())
    repl.run()
    assert "if_true" in capsys.readouterr().out


def test_run_meta_command_does_not_touch_buffer(
    repl: Repl, feed_input: FeedInput
) -> None:
    feed_input(":help", "x = 1 + 1", "x", EOFError())
    repl.run()
    assert repl._ns.get("x") == Int(2)


# --- _is_safe_expr ---


def test_is_safe_expr_rejects_syntax_error() -> None:
    assert _is_safe_expr("1 +") is False
    assert _is_safe_expr("x") is True


# --- readline unavailable / history fallbacks ---


def test_setup_readline_without_readline_module_is_a_noop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A build without readline must degrade quietly.
    monkeypatch.setattr("poop.repl._readline", None)
    _setup_readline({}, Path("unused"))


def test_setup_readline_missing_history_file_is_ignored(tmp_path: Path) -> None:
    _setup_readline({}, tmp_path / "does_not_exist")


def test_save_history_without_readline_is_a_noop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("poop.repl._readline", None)
    _save_history(Path("unused"))


def test_save_history_swallows_write_errors(tmp_path: Path) -> None:
    # A history path under a missing directory makes write_history_file raise;
    # the saver must swallow it so a crash at exit is impossible.
    _save_history(tmp_path / "nope" / "hist")


def test_readline_input_without_readline_falls_back_to_input(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("poop.repl._readline", None)
    monkeypatch.setattr("builtins.input", lambda prompt="": "typed")
    assert _readline_input(">>> ", "    ") == "typed"


def test_readline_input_pre_hook_inserts_indent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: dict[str, object] = {}
    monkeypatch.setattr(
        readline, "insert_text", lambda s: calls.__setitem__("insert", s)
    )
    monkeypatch.setattr(
        readline, "redisplay", lambda: calls.__setitem__("redisplay", True)
    )
    # Fire the registered pre-input hook synchronously so its body runs.
    monkeypatch.setattr(
        readline,
        "set_pre_input_hook",
        lambda hook: hook() if hook is not None else None,
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": "line")
    assert _readline_input(">>> ", "    ") == "line"
    assert calls["insert"] == "    "
    assert calls["redisplay"] is True


# --- run(): syntax error in a completed buffer ---


def test_run_syntax_error_clears_buffer_and_continues(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    # A definitive syntax error (not an incomplete line) is reported and the
    # buffer reset, so the next line starts fresh rather than re-parsing junk.
    feed_input(")", "x = 1 + 1", "x", EOFError())
    repl.run()
    assert "poop:" in capsys.readouterr().err
    assert repl._ns.get("x") == Int(2)


# --- :explain when the construct turns out to be allowed ---


def test_meta_explain_reports_an_allowed_construct(
    repl: Repl, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # If a topic's snippet trips no validator, `:explain` says so plainly rather
    # than pretending it is forbidden.
    monkeypatch.setitem(SNIPPETS, "noop", "x")
    repl._meta(":explain noop")
    assert "noop is allowed in POOP." in capsys.readouterr().out


@pytest.mark.parametrize("line", [":__class__", ":_meta", ":help-me", ":nope"])
def test_a_meta_command_reaches_only_a_meta_method(
    repl: Repl, line: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Dispatch is by name (`:foo` runs `_meta_foo`), so anything that is not
    # an identifier, or names no `_meta_*` method, is an unknown command.
    repl._meta(line)
    assert "unknown meta-command" in capsys.readouterr().err


# The prompts are put back as found: absent when they were absent, so a
# library asking `hasattr(sys, "ps1")` is answered as before the session.


def test_prompts_absent_before_are_absent_after(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delattr(sys, "ps1", raising=False)
    monkeypatch.delattr(sys, "ps2", raising=False)
    hook = sys.displayhook
    with _displaying_through(print, "> ", ". "):
        assert (sys.ps1, sys.ps2) == ("> ", ". ")
    assert not hasattr(sys, "ps1")
    assert not hasattr(sys, "ps2")
    assert sys.displayhook is hook


def test_prompts_present_before_are_restored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "ps1", "P> ", raising=False)
    monkeypatch.setattr(sys, "ps2", "P. ", raising=False)
    with _displaying_through(print, "> ", ". "):
        pass
    assert (sys.ps1, sys.ps2) == ("P> ", "P. ")


# --- exit and quit leave the session, as Python's do ---


@pytest.mark.parametrize(("line", "code"), [("exit()", None), ("quit(3)", 3)])
def test_exit_at_the_prompt_leaves_the_session(
    line: str,
    code: int | None,
    repl: Repl,
    feed_input: FeedInput,
    capsys: pytest.CaptureFixture[str],
) -> None:
    original = sys.displayhook
    feed_input(line, '"not reached".print()', EOFError())
    with pytest.raises(SystemExit) as exc_info:
        repl.run()
    assert exc_info.value.code == code
    assert "not reached" not in capsys.readouterr().out
    assert sys.displayhook is original


def test_exit_echoed_at_the_prompt_says_how_it_is_used(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_input("exit", EOFError())
    repl.run()
    assert "Use exit() or Ctrl-D (i.e. EOF) to exit" in capsys.readouterr().out


# --- a hinted syntax error at the prompt ---


def test_a_syntax_error_at_the_prompt_is_hinted_as_a_program_s_is(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    # The REPL learns of a syntax error from `codeop`, not from `parse`.
    feed_input("1.print()", '"still here".print()', EOFError())
    repl.run()
    captured = capsys.readouterr()
    assert (
        "poop: invalid decimal literal — a number takes a message in parentheses: (1).print(…)"
    ) in captured.err
    assert "  1 | 1.print()" in captured.err
    assert "still here" in captured.out


# --- where a syntax error at the prompt points ---


def _from_a_file(source: str) -> str:
    """What `source` shows when it is run from a file and fails to parse."""
    with pytest.raises(ParseError) as info:
        Interpreter().transform_source(source)
    return format_error(info.value, source)


def test_codeop_reports_a_mistake_at_the_end_of_an_input_with_no_position() -> None:
    # `codeop` compiles an input with no newline after it, and CPython then
    # has nothing to point at for a mistake at the token that ends the line:
    # offset 0, where a file's parse has the column past the last character.
    # It is why the REPL does not draw its caret from this report.
    with pytest.raises(SyntaxError) as info:
        codeop.compile_command("x.print().", "<repl>", "single")
    error = info.value
    assert (error.msg, error.offset, error.text) == ("invalid syntax", 0, "x.print().")


@pytest.mark.parametrize(
    "lines",
    [
        ("x = 1 +",),
        ("x.print().",),
        ("if x",),
        ("x = 1 + # c",),
        ("class A:", "    x = 1 +"),
        ("x print",),
    ],
    ids=[
        "at the end",
        "hinted, at the end",
        "a missing colon",
        "before a comment",
        "on a later line",
        "in the middle",
    ],
)
def test_a_syntax_error_at_the_prompt_is_drawn_as_a_file_s_is(
    repl: Repl,
    feed_input: FeedInput,
    capsys: pytest.CaptureFixture[str],
    lines: tuple[str, ...],
) -> None:
    feed_input(*lines, EOFError())
    repl.run()
    assert _from_a_file("\n".join(lines)) in capsys.readouterr().err


def test_an_input_only_the_prompt_refuses_keeps_the_prompt_s_report(
    repl: Repl, feed_input: FeedInput, capsys: pytest.CaptureFixture[str]
) -> None:
    # A file's parser accepts `return`; it is `compile` that refuses it, after
    # the parse, so there is no file's report to show in its place.
    feed_input("return", EOFError())
    repl.run()
    err = capsys.readouterr().err
    assert "poop: 'return' outside function\n  1 | return\n" in err
    assert "^" not in err


# --- a mistake inside a bracket that is still open ---

_IN_AN_OPEN_BRACKET = "c.if_true_if_false(\n    lambda: x print,"
_A_COMMA = "invalid syntax. Perhaps you forgot a comma?"


def test_a_file_s_parse_goes_back_to_a_bracket_the_input_leaves_open() -> None:
    # A file that holds the two lines ends there, so its parser reports the
    # bracket it found open. At the prompt the input has no end yet, and
    # `codeop` reports the mistake it met inside the bracket: the further of
    # the two, which is how the REPL tells which one to show.
    with pytest.raises(SyntaxError) as at_the_prompt:
        codeop.compile_command(_IN_AN_OPEN_BRACKET, "<repl>", "single")
    with pytest.raises(SyntaxError) as from_a_file:
        ast.parse(_IN_AN_OPEN_BRACKET)
    prompt_s, file_s = at_the_prompt.value, from_a_file.value
    assert (prompt_s.msg, prompt_s.lineno, prompt_s.offset) == (_A_COMMA, 2, 13)
    assert (file_s.msg, file_s.lineno, file_s.offset) == ("'(' was never closed", 1, 19)


@pytest.mark.parametrize(
    ("lines", "shown"),
    [
        (
            ("c.if_true_if_false(", "    lambda: x print,"),
            f"poop: {_A_COMMA} — or, if print is a message, write obj.print()\n"
            "  2 |     lambda: x print,\n"
            "    |             ^\n",
        ),
        (
            ("xs = [", "    1 2,"),
            f"poop: {_A_COMMA}\n  2 |     1 2,\n    |     ^\n",
        ),
        # `codeop` itself answers the bracket when nothing follows the
        # mistake, as Python's console does: the two reports are one.
        (
            ("c.if_true(", "    lambda: x print"),
            "poop: '(' was never closed\n  1 | c.if_true(\n    |          ^\n",
        ),
        # `codeop` stops at the dedent, before it reads the statement. The
        # file's report points as far, and has the sentence.
        (
            ("class A:", "    pass", "x.at(0) = 3"),
            "poop: cannot assign to the answer of a message — "
            "to change an element, write obj.at_put(key, value)\n"
            "  3 | x.at(0) = 3\n"
            "    | ^\n",
        ),
    ],
    ids=[
        "hinted, in an open bracket",
        "unhinted, in an open bracket",
        "a bracket left open with nothing after",
        "after a class body",
    ],
)
def test_the_prompt_shows_the_report_that_points_further(
    repl: Repl,
    feed_input: FeedInput,
    capsys: pytest.CaptureFixture[str],
    lines: tuple[str, ...],
    shown: str,
) -> None:
    feed_input(*lines, EOFError())
    repl.run()
    assert shown in capsys.readouterr().err
