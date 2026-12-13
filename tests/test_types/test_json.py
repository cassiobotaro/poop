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


def test_json_mirrors_every_public_name_of_json() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Json) if is_message(name)}
    assert mirrored == set(json.__all__)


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
            "Json.dumps([1], sort_keys='yes')",
            "#dumps's sort_keys must be a bool, got a str",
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


# dump, load, JSONEncoder, JSONDecoder and cls (ADR 329)


def test_dump_writes_each_piece_to_the_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
f = Io.StringIO()
Json.dump({"b": [1, 2], "a": None}, f, sort_keys=True, indent=1)
f.getvalue().print()
"""
    assert (
        _printed(source, capsys)
        == json.dumps({"b": [1, 2], "a": None}, sort_keys=True, indent=1) + "\n"
    )


def test_dump_sends_write_to_any_object_that_answers_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Sink(object):
    def __init__(self):
        self.pieces = []
    def write(self, text):
        self.pieces.append(text)
sink = Sink()
Json.dump([1, "a"], sink)
sink.pieces.print()
"".join(sink.pieces).print()
"""
    pieces = list(json.JSONEncoder().iterencode([1, "a"]))
    assert _printed(source, capsys) == " ".join(pieces) + "\n" + '[1, "a"]\n'


def test_load_reads_the_file_and_takes_the_hooks(
    capsys: pytest.CaptureFixture[str], tmp_path: object
) -> None:
    source = """
f = Io.StringIO('{"a": 1.5}')
Json.load(f, parse_float=lambda text: "f" + text).print()
b = Io.BytesIO(b'[1, 2]')
Json.load(b).print()
"""
    assert _printed(source, capsys) == "{'a': 'f1.5'}\n1 2\n"


def test_a_program_s_encoder_answers_default(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Money(object):
    def __init__(self, cents):
        self.cents = cents
class Encoder(Json.JSONEncoder):
    def default(self, o):
        fallback = super().default
        return o.is_instance(Money).if_true_if_false(lambda: o.cents, lambda: fallback(o))
Json.dumps({"price": Money(250)}, cls=Encoder).print()
Try(lambda: Json.dumps({1, 2}, cls=Encoder)).except_(TypeError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == (
        '{"price": 250}\nTypeError: Object of type set is not JSON serializable\n'
    )


def test_cls_is_built_with_dumps_s_options_and_its_own(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Shouting(Json.JSONEncoder):
    def __init__(self, loud=False, **options):
        super().__init__(**options)
        self.loud = loud
    def encode(self, o):
        text = super().encode(o)
        return self.loud.if_true_if_false(lambda: text.upper(), lambda: text)
Json.dumps({"a": "b"}, cls=Shouting, loud=True, indent=None, sort_keys=True).print()
Shouting(indent=2).indent.print()
Shouting(indent=2).item_separator.print()
"""
    assert _printed(source, capsys) == '{"A": "B"}\n2\n,\n'


def test_an_unknown_option_is_refused_as_python_refuses_it() -> None:
    assert (
        "TypeError: JSONEncoder.__init__() got an unexpected keyword argument 'loud'"
    ) in _refusal("Json.dumps(1, loud=True)")


def test_cls_must_be_a_class() -> None:
    assert "TypeError: an int cannot be called — it is not a block" in _refusal(
        "Json.dumps(1, cls=5)"
    )


def test_an_encoder_s_iterencode_answers_the_pieces(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
pieces = Json.JSONEncoder(separators=(",", ":")).iterencode({"a": [1]})
pieces.print()
"".join(pieces).print()
"""
    assert _printed(source, capsys) == '<iterencode>\n{"a":[1]}\n'


def test_encode_joins_what_a_program_s_iterencode_answers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Fixed(Json.JSONEncoder):
    def iterencode(self, o, _one_shot=False):
        return ["[", "]"]
Fixed().encode([1, 2]).print()
"""
    assert _printed(source, capsys) == "[]\n"


def test_a_decoder_decodes_and_raw_decodes(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
decoder = Json.JSONDecoder(object_hook=lambda d: list(d.keys()))
decoder.decode(' {"a": 1, "b": 2} ').print()
decoder.raw_decode('{"x": 0} rest').print()
decoder.raw_decode('xx[1]', 2).print()
"""
    assert _printed(source, capsys) == "a b\n['x'] 8\n[1] 5\n"


def test_decode_refuses_extra_data_as_python_does() -> None:
    assert "JSONDecodeError: Extra data: line 1 column 5 (char 4)" in _refusal(
        'Json.JSONDecoder().decode("[1] 2")'
    )


def test_a_program_s_decoder_is_used_by_loads(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Tagged(Json.JSONDecoder):
    def decode(self, s):
        return ("tagged", super().decode(s))
Json.loads(b'[1]', cls=Tagged).print()
Json.loads('{"a": 1}', cls=Tagged, object_hook=lambda d: "hooked").print()
"""
    assert _printed(source, capsys) == "tagged [1]\ntagged hooked\n"


def test_decode_takes_a_str_only() -> None:
    assert "#decode expects a str, got a bytes" in _refusal(
        "Json.JSONDecoder().decode(b'[1]')"
    )


def test_the_coders_print_as_python_s_classes_name_them(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Json.JSONEncoder().print()
Json.JSONDecoder().print()
Json.JSONEncoder.name().print()
"""
    assert _printed(source, capsys) == "<JSONEncoder>\n<JSONDecoder>\nJSONEncoder\n"


def test_a_separator_must_be_a_str() -> None:
    source = """
encoder = Json.JSONEncoder()
encoder.item_separator = 5
encoder.encode([1, 2])
"""
    assert "TypeError: a JSONEncoder's item_separator must be a str, got an int" in (
        _refusal(source)
    )


def test_a_program_s_raw_decode_must_answer_a_pair() -> None:
    source = """
class Odd(Json.JSONDecoder):
    def raw_decode(self, s, idx=0):
        return 1
Odd().decode("[1]")
"""
    assert "TypeError: #raw_decode must answer a pair, got an int" in _refusal(source)
