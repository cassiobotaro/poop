import json

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.json_ import Json


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


# `json`'s names that `Json` leaves out: the two that read and write a file,
# which POOP has none of, and the encoder and decoder classes, which a class
# with no instances cannot stand for.
_UNMIRRORED = {"dump", "load", "JSONDecoder", "JSONEncoder"}


def test_json_mirrors_every_public_name_of_json_but_files_and_coders() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Json) if is_message(name)}
    assert mirrored == set(json.__all__) - _UNMIRRORED


def test_json_is_named_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Json.name().print()", capsys) == "Json\n"


def test_json_has_no_instances() -> None:
    assert (
        "TypeError: Json has no instances — send its functions to the class, "
        "as in Json.dumps([1, 2])"
    ) in _refusal("Json()")


def test_json_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Json = 1")


def test_a_file_function_is_not_understood() -> None:
    assert "Json does not understand #dump" in _refusal("Json.dump([1], 2)")


# dumps


@pytest.mark.parametrize(
    ("poop", "python"),
    [
        (
            '{"a": [1, 2.5, True, None], "b": "ç"}',
            {"a": [1, 2.5, True, None], "b": "ç"},
        ),
        ("(1, (2, 3))", [1, [2, 3]]),
        ("frozendict({1: False})", {1: False}),
        ("{True: 1, None: 2, 1.5: 3}", {True: 1, None: 2, 1.5: 3}),
        ('"x"', "x"),
        ("10 ** 30", 10**30),
        ("[]", []),
    ],
)
def test_dumps_answers_what_json_dumps_answers(
    poop: str, python: object, capsys: pytest.CaptureFixture[str]
) -> None:
    printed = _printed(f"Json.dumps({poop}).print()", capsys)
    assert printed == json.dumps(python) + "\n"


def test_dumps_answers_a_str(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Json.dumps([1]).class_name().print()", capsys) == "str\n"


def test_dumps_takes_json_dumps_keyword_parameters(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        'Json.dumps({"b": 1, "a": (2,), "ç": 3}, sort_keys=True, indent=2, '
        'ensure_ascii=False, separators=[",", ": "]).print()',
        capsys,
    )
    expected = json.dumps(
        {"b": 1, "a": [2], "ç": 3},
        sort_keys=True,
        indent=2,
        ensure_ascii=False,
        separators=(",", ": "),
    )
    assert printed == expected + "\n"


def test_dumps_takes_a_str_indent(capsys: pytest.CaptureFixture[str]) -> None:
    printed = _printed('Json.dumps([1], indent="\\t").print()', capsys)
    assert printed == json.dumps([1], indent="\t") + "\n"


def test_dumps_skips_keys_it_cannot_encode(capsys: pytest.CaptureFixture[str]) -> None:
    printed = _printed('Json.dumps({(1,): 2, "a": 3}, skipkeys=True).print()', capsys)
    assert printed == '{"a": 3}\n'


def test_dumps_hands_a_poop_value_to_default(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "Json.dumps({1, 2}, default=lambda o: o.sorted()).print()"
    assert _printed(source, capsys) == "[1, 2]\n"


def test_default_receives_a_program_s_own_object(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Point:
    def __init__(self, x):
        self.x = x

    def as_json(self):
        return {"x": self.x}


Json.dumps([Point(1)], default=lambda p: p.as_json()).print()
"""
    assert _printed(source, capsys) == '[{"x": 1}]\n'


@pytest.mark.parametrize(
    ("source", "kind"),
    [("{1, 2}", "set"), ("range(3)", "range"), ('b"x"', "bytes"), ("1j", "complex")],
)
def test_dumps_refuses_a_value_with_no_json_form_naming_its_poop_type(
    source: str, kind: str
) -> None:
    assert f"TypeError: Object of type {kind} is not JSON serializable" in _refusal(
        f"Json.dumps({source})"
    )


def test_dumps_refuses_a_list_that_holds_itself() -> None:
    source = "xs = [1]\nxs.append(xs)\nJson.dumps(xs)"
    assert "ValueError: Circular reference detected" in _refusal(source)


def test_dumps_walks_a_cycle_until_recursion_with_check_circular_off() -> None:
    # Python's `json` recurses until the stack gives out, and so does POOP's.
    source = "xs = [1]\nxs.append(xs)\nJson.dumps(xs, check_circular=False)"
    refusal = _refusal(source)
    assert "RecursionError" in refusal
    assert "Circular reference detected" not in refusal


def test_dumps_encodes_a_value_shared_but_not_circular(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "xs = [1]\nJson.dumps([xs, xs]).print()"
    assert _printed(source, capsys) == "[[1], [1]]\n"


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            'Json.dumps([float("nan")], allow_nan=False)',
            "ValueError: Out of range float values are not JSON compliant: nan",
        ),
        (
            "Json.dumps({(1,): 2})",
            "TypeError: keys must be str, int, float, bool or None, not tuple",
        ),
    ],
)
def test_dumps_raises_json_s_own_refusals_as_mirrors(
    source: str, sentence: str
) -> None:
    assert sentence in _refusal(source)


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            "Json.dumps([1], indent=1.5)",
            "#dumps's indent must be none, an int or a str, got a float",
        ),
        (
            'Json.dumps([1], separators=(",", 2))',
            "#dumps's separators must be a pair of str, got a tuple",
        ),
        (
            'Json.dumps([1], separators=",")',
            "#dumps's separators must be a pair of str, got a str",
        ),
        (
            "Json.dumps([1], sort_keys=1)",
            "#dumps's sort_keys must be a bool, got an int",
        ),
        (
            "Json.dumps([1], default=3)",
            "#dumps's default must be a block, got an int — "
            "write .dumps(…, default=lambda item: …)",
        ),
    ],
)
def test_dumps_refuses_a_wrong_kind_of_argument(source: str, sentence: str) -> None:
    assert f"TypeError: {sentence}" in _refusal(source)


# loads


def test_loads_answers_poop_values(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
x = Json.loads('{"a": [1, 2.5, true, null], "b": "c"}')
x.class_name().print()
x.at("a").print()
x.at("a").len().print()
x.at("b").upper().print()
"""
    assert _printed(source, capsys) == "dict\n1 2.5 True None\n4\nC\n"


@pytest.mark.parametrize("text", ['b"[1, 2]"', 'bytearray(b"[1, 2]")'])
def test_loads_takes_bytes(text: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed(f"Json.loads({text}).print()", capsys) == "1 2\n"


@pytest.mark.parametrize(
    ("hook", "text", "printed"),
    [
        ('parse_float=lambda s: s + "!"', "[1.5]", "1.5!\n"),
        ("parse_int=lambda s: s.len()", "[123]", "3\n"),
        ("parse_constant=lambda s: s.lower()", "[NaN]", "nan\n"),
        ("object_hook=lambda d: d.len()", '[{"a": 1, "b": 2}]', "2\n"),
        (
            "object_pairs_hook=lambda ps: ps.at(0).at(0)",
            '[{"k": 1}]',
            "k\n",
        ),
        ("array_hook=lambda a: a.len()", "[[1, 2, 3]]", "1\n"),
    ],
)
def test_loads_hooks_are_blocks_over_poop_values(
    hook: str, text: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Json.loads('{text}', {hook}).print()", capsys) == printed


def test_a_hook_s_own_refusal_passes_through() -> None:
    source = 'Json.loads("[1]", parse_int=lambda s: 1 / 0)'
    assert "ZeroDivisionError: division by zero" in _refusal(source)


def test_a_hook_s_value_error_passes_through_unchanged() -> None:
    source = 'Json.loads("[1]", parse_int=lambda s: int("x"))'
    assert "ValueError: 'x' is not a valid int" in _refusal(source)


@pytest.mark.parametrize(
    ("text", "sentence"),
    [
        (
            '"{"',
            "JSONDecodeError: Expecting property name enclosed in double quotes: "
            "line 1 column 2 (char 1)",
        ),
        ('""', "JSONDecodeError: Expecting value: line 1 column 1 (char 0)"),
        ('b"\\xff"', "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff"),
    ],
)
def test_loads_raises_json_s_refusal_in_json_s_sentence(
    text: str, sentence: str
) -> None:
    assert sentence in _refusal(f"Json.loads({text})")


def test_a_malformed_text_raises_json_decode_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Json.loads("{")).except_(
    Json.JSONDecodeError, lambda e: e.kind().name().print()
).run()
Try(lambda: Json.loads("{")).except_(ValueError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == (
        "JSONDecodeError\nJSONDecodeError: Expecting property name enclosed in "
        "double quotes: line 1 column 2 (char 1)\n"
    )


def test_a_bad_byte_is_a_value_error_but_no_json_decode_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Json.loads(b"\\xff")).except_(
    Json.JSONDecodeError, lambda e: "decode".print()
).except_(ValueError, lambda e: "value".print()).run()
"""
    assert _printed(source, capsys) == "value\n"


def test_json_decode_error_takes_json_s_constructor() -> None:
    source = 'Json.JSONDecodeError.raise_("mine", "a\\nb", 3)'
    assert "JSONDecodeError: mine: line 2 column 2 (char 3)" in _refusal(source)


def test_json_decode_error_refuses_a_wrong_kind_of_document() -> None:
    source = 'Json.JSONDecodeError.raise_("mine", 2, 1)'
    assert "TypeError: #JSONDecodeError's doc must be a str, got an int" in _refusal(
        source
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Json.loads(5)", "#loads expects a str, a bytes or a bytearray, got an int"),
        (
            'Json.loads("[1]", object_hook=1)',
            "#loads's object_hook must be a block, got an int — "
            "write .loads(…, object_hook=lambda item: …)",
        ),
    ],
)
def test_loads_refuses_a_wrong_kind_of_argument(source: str, sentence: str) -> None:
    assert f"TypeError: {sentence}" in _refusal(source)


def test_a_round_trip_answers_an_equal_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
data = {"name": "poop", "tags": ["a", "b"], "n": 3, "ok": True, "none": None}
(Json.loads(Json.dumps(data)) == data).print()
"""
    assert _printed(source, capsys) == "True\n"
