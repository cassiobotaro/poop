import ast
import codeop
import re

import pytest

from poop import Interpreter
from poop.errors import (
    ExecutionError,
    ParseError,
    TransformError,
    ValidationError,
)
from poop.transformers import DEFAULT_NAMESPACE
from poop.transformers.boolean import BooleanTransformer
from poop.types.boolean import Boolean
from poop.types.float import Float
from poop.types.int import Int
from poop.types.tuple import Tuple
from poop.validators import DEFAULT_VALIDATORS


def test_valid_code_runs_successfully() -> None:
    Interpreter().run_source("x = 1 + 2")


def test_syntax_error_raises_parse_error() -> None:
    with pytest.raises(ParseError):
        Interpreter().run_source("def :")


def test_if_statement_raises_validation_error() -> None:
    with pytest.raises(ValidationError, match="if statements"):
        Interpreter().run_source("if True:\n    pass")


def test_if_expression_raises_validation_error() -> None:
    with pytest.raises(ValidationError, match="ternary"):
        Interpreter().run_source("x = 1 if True else 2")


def test_error_message_includes_line_number() -> None:
    with pytest.raises(ValidationError, match="line 2"):
        Interpreter().run_source("x = 1\nif True:\n    pass")


def test_runtime_error_raises_execution_error() -> None:
    with pytest.raises(ExecutionError):
        Interpreter().run_source("x = 1 / 0")


def test_custom_validators_replace_defaults() -> None:
    Interpreter(validators=[]).run_source("if True:\n    pass")


def test_an_interpreter_hands_out_validators_no_caller_can_change() -> None:
    assert isinstance(Interpreter().validators, tuple)
    given = list(DEFAULT_VALIDATORS)
    interp = Interpreter(validators=given)
    given.clear()
    assert interp.validators == DEFAULT_VALIDATORS


def test_the_default_namespace_is_read_only() -> None:
    with pytest.raises(TypeError):
        # The checker refuses the assignment too; this pins the run-time refusal.
        DEFAULT_NAMESPACE["Try"] = None  # ty: ignore[invalid-assignment]


def test_transformer_failure_raises_transform_error() -> None:
    class BoomTransformer:
        def transform(self, tree: ast.Module) -> ast.Module:
            raise RuntimeError("boom")

    with pytest.raises(TransformError) as exc_info:
        Interpreter(transformers=[BoomTransformer()]).run_source("x = 1")
    assert "boom" in str(exc_info.value)
    assert "BoomTransformer" in str(exc_info.value)
    assert exc_info.value.transformer == "BoomTransformer"
    assert isinstance(exc_info.value.__cause__, RuntimeError)


def test_new_namespace_is_a_fresh_copy_each_time() -> None:
    interp = Interpreter(namespace={"k": 1})
    first = interp.new_namespace()
    first["k"] = 2
    assert interp.new_namespace() == {"k": 1}


def test_true_literal_becomes_boolean_instance() -> None:
    assert isinstance(BooleanTransformer.BINDINGS["_poop_true"], Boolean)


def test_false_literal_becomes_boolean_instance() -> None:
    assert isinstance(BooleanTransformer.BINDINGS["_poop_false"], Boolean)


def test_custom_transformers_bypass_boolean_substitution() -> None:
    tree = ast.parse("x = True")
    compiled = compile(tree, "<string>", mode="exec")
    ns: dict[str, object] = {}
    exec(compiled, ns)  # noqa: S102
    assert ns["x"] is True
    assert not isinstance(ns["x"], Boolean)


def test_int_divmod_returns_tuple_of_ints() -> None:
    result = Int(17).divmod(Int(5))
    assert isinstance(result, Tuple)
    assert result.at(Int(0)) == Int(3)
    assert result.at(Int(1)) == Int(2)


def test_float_divmod_returns_tuple_of_floats() -> None:
    result = Float(17.0).divmod(Float(5.0))
    assert isinstance(result, Tuple)
    quotient, remainder = result._items
    assert isinstance(quotient, Float)
    assert isinstance(remainder, Float)
    assert quotient._value == pytest.approx(3.0)
    assert remainder._value == pytest.approx(2.0)


def test_subscript_raises_validation_error() -> None:
    with pytest.raises(ValidationError, match=re.escape("obj.at(key)")):
        Interpreter().run_source("x = [1, 2, 3]\ny = x[0]")


def test_slice_subscript_is_forbidden() -> None:
    # no_subscript now also blocks slice notation
    with pytest.raises(ValidationError):
        Interpreter().run_source("x = [1, 2, 3]\ny = x[1:2]")


# --- a store is refused with the message that writes ---
#
# Both messages named a reader whatever the context, so `xs[0] = 9` was
# answered with `use obj.at(key)`: advice that reads where the program wrote.


def test_a_subscript_store_names_at_put() -> None:
    with pytest.raises(ValidationError, match=re.escape("obj.at_put(key, value)")):
        Interpreter().run_source("x = [1, 2, 3]\nx[0] = 9")


def test_a_dict_store_names_at_put_too() -> None:
    # The receiver that had the substitute all along, and was never told.
    with pytest.raises(ValidationError, match=re.escape("obj.at_put(key, value)")):
        Interpreter().run_source('d = {}\nd["a"] = 1')


def test_an_augmented_store_is_a_store() -> None:
    with pytest.raises(ValidationError, match=re.escape("obj.at_put(key, value)")):
        Interpreter().run_source("x = [1, 2, 3]\nx[0] += 1")


def test_a_subscript_del_names_pop() -> None:
    with pytest.raises(
        ValidationError,
        match=re.escape("del obj[key] is forbidden — use obj.pop(key) instead"),
    ):
        Interpreter().run_source('d = {"a": 1}\ndel d["a"]')


def test_a_slice_del_removes_one_element_at_a_time() -> None:
    with pytest.raises(
        ValidationError,
        match=re.escape("remove elements one at a time with obj.pop(index)"),
    ):
        Interpreter().run_source("x = [1, 2, 3]\ndel x[0:2]")


def test_a_slice_store_says_what_can_be_done_instead() -> None:
    # There is no whole-slice write in POOP, so this one may not point at
    # `slice`, which only reads.
    with pytest.raises(ValidationError) as exc_info:
        Interpreter().run_source("x = [1, 2, 3]\nx[0:2] = [9]")
    message = str(exc_info.value)
    assert "slice assignment" in message
    assert "obj.at_put(index, value)" in message


def test_a_load_still_names_the_reader() -> None:
    with pytest.raises(ValidationError, match=re.escape("obj.slice(start, stop)")):
        Interpreter().run_source("x = [1, 2, 3]\ny = x[1:2]")


def test_async_method_inside_class_passes_validation() -> None:
    Interpreter().run_source(
        "class Foo:\n    async def bar(self):\n        return 1\nFoo()\n"
    )


def test_free_async_function_raises() -> None:
    with pytest.raises(ValidationError, match="free async functions are forbidden"):
        Interpreter().run_source("async def foo():\n    return 1\n")


def test_async_for_in_an_async_method_reports_the_loop() -> None:
    with pytest.raises(ValidationError, match="async for loops are forbidden"):
        Interpreter().run_source(
            "class Foo:\n"
            "    async def bar(self):\n"
            "        async for x in self.items():\n"
            "            x\n"
        )


def test_async_with_in_an_async_method_reports_the_with() -> None:
    with pytest.raises(ValidationError, match="async with is forbidden"):
        Interpreter().run_source(
            "class Foo:\n"
            "    async def bar(self):\n"
            "        async with self.lock() as l:\n"
            "            l\n"
        )


def test_async_yield_from_raises() -> None:
    with pytest.raises(ValidationError, match="yield from"):
        Interpreter().run_source(
            "class Foo:\n    async def bar(self):\n        yield from [1]\n"
        )


def test_validators_only_reports_await_and_async_for_together() -> None:
    errors = Interpreter().validate_all(
        "class Foo:\n"
        "    async def bar(self):\n"
        "        await self.x()\n"
        "        async for x in self.items():\n"
        "            x\n"
    )
    messages = [str(e) for e in errors]
    assert any("await is forbidden" in m for m in messages)
    assert any("async for" in m for m in messages)


def test_validate_all_reports_every_occurrence_not_just_the_first() -> None:
    # Three `if`s used to answer exactly one, making a migration a
    # fix-one/rerun/repeat loop.
    errors = Interpreter().validate_all(
        "class C:\n"
        "    def m(self):\n"
        "        if a:\n"
        "            pass\n"
        "        if b:\n"
        "            pass\n"
        "        if c:\n"
        "            pass\n"
    )
    assert [e.lineno for e in errors] == [3, 5, 7]


def test_validate_all_reports_in_source_order() -> None:
    # Emitted in DEFAULT_VALIDATORS order before: lines 3, 4, 5, 6 came back
    # as 5, 6, 4, 3.
    errors = Interpreter().validate_all(
        "class C:\n"
        "    def m(self):\n"
        "        x = len(a)\n"
        "        y = a and b\n"
        "        z = print(c)\n"
        "        w = not d\n"
    )
    assert [e.lineno for e in errors] == [3, 4, 5, 6]


def test_validate_all_sorts_by_column_within_a_line() -> None:
    errors = Interpreter().validate_all(
        "class C:\n    def m(self):\n        len(print(a))\n"
    )
    assert [e.col_offset for e in errors] == sorted(e.col_offset for e in errors)
    assert len(errors) == 2


def test_validate_all_descends_into_a_rejected_node() -> None:
    # An `if` inside an `if` is two rewrites; reporting only the outer one
    # would restore the fix-one/rerun loop.
    errors = Interpreter().validate_all(
        "class C:\n"
        "    def m(self):\n"
        "        if a:\n"
        "            if b:\n"
        "                pass\n"
    )
    assert [e.lineno for e in errors] == [3, 4]


def test_validate_all_reports_a_chained_comparison_once() -> None:
    # `in` twice in one Compare is one node and one rewrite.
    errors = Interpreter().validate_all(
        "class C:\n    def m(self):\n        a in b in c\n"
    )
    assert len(errors) == 1


def test_run_source_still_stops_at_the_first_error() -> None:
    # Collecting is for --validators-only; running a program still fails fast.
    with pytest.raises(ValidationError):
        Interpreter().run_source(
            "class C:\n    def m(self):\n        if a:\n            pass\n"
        )


# --- the validators' own sentence for a construct ---


def test_explain_answers_a_statement_topic_in_its_validators_words() -> None:
    assert Interpreter().explain("raise") == [
        "raise is forbidden — use ExcType.raise_('msg') instead"
    ]


def test_explain_answers_a_forbidden_builtin() -> None:
    assert Interpreter().explain("print") == [
        "print() is forbidden — use obj.print() instead"
    ]


def test_explain_answers_every_sentence_of_a_topic_that_has_several() -> None:
    # `subscript` shows a read, a write and two slices to `no_subscript`.
    assert len(Interpreter().explain("subscript")) == 4


def test_explain_answers_nothing_for_a_construct_with_no_topic() -> None:
    assert Interpreter().explain("frobnicate") == []


def test_explain_reads_the_interpreters_own_validators() -> None:
    assert Interpreter(validators=[]).explain("raise") == []
    assert Interpreter(validators=[]).explain("print") == []


# --- the report of a syntax error the REPL met ---


def _refused_at_the_prompt(source: str) -> SyntaxError:
    """What `codeop` raises for `source`, as the REPL compiles an input."""
    with pytest.raises(SyntaxError) as info:
        codeop.compile_command(source, "<repl>", "single")
    return info.value


def test_parse_error_answers_what_a_file_s_parse_of_the_text_raises() -> None:
    source = "x = 1 +"
    with pytest.raises(ParseError) as info:
        Interpreter().transform_source(source)
    from_a_file = info.value
    error = Interpreter().parse_error(_refused_at_the_prompt(source), source)
    assert (error.message, error.lineno, error.col_offset) == (
        from_a_file.message,
        from_a_file.lineno,
        from_a_file.col_offset,
    )
    assert error.col_offset == 7


def test_parse_error_keeps_the_prompt_s_report_when_it_points_further() -> None:
    # A file's parse of an input whose bracket is still open goes back to the
    # bracket, on line 1. `codeop` found the mistake inside it, on line 2.
    source = "f(\n    x print,"
    error = Interpreter().parse_error(_refused_at_the_prompt(source), source)
    assert (error.message, error.lineno, error.col_offset) == (
        "invalid syntax. Perhaps you forgot a comma? — "
        "or, if print is a message, write obj.print()",
        2,
        4,
    )


def test_parse_error_answers_the_file_s_report_when_both_point_at_one_place() -> None:
    # After a class body with no blank line `codeop` stops at the dedent with
    # a bare `invalid syntax`, where the file's parse reads the statement.
    source = "class A:\n    pass\nx.at(0) = 3"
    error = Interpreter().parse_error(_refused_at_the_prompt(source), source)
    assert (error.message, error.lineno, error.col_offset) == (
        "cannot assign to the answer of a message — "
        "to change an element, write obj.at_put(key, value)",
        3,
        0,
    )


def test_parse_error_keeps_the_report_of_a_text_a_file_s_parser_accepts() -> None:
    # `return` alone parses; it is `compile` that refuses it at the prompt.
    source = "return"
    error = Interpreter().parse_error(_refused_at_the_prompt(source), source)
    assert (error.message, error.lineno, error.col_offset) == (
        "'return' outside function",
        1,
        None,
    )
