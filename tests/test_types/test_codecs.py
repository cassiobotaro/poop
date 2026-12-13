import codecs
lazy import pathlib
lazy from collections.abc import Iterator

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types import codecs_
from poop.types._selectors import is_message
from poop.types.codecs_ import Codecs

# Each opens or wraps a file, which `Path.open` does, or is a class a Python
# codec extends (ADR 238).
_LEFT_OUT = {
    "open",
    "EncodedFile",
    "Codec",
    "IncrementalEncoder",
    "IncrementalDecoder",
    "StreamReader",
    "StreamWriter",
    "StreamReaderWriter",
    "StreamRecoder",
    "getreader",
    "getwriter",
}

# `codecs.unregister` is no name of `codecs.__all__`, but a program removes
# the codec it registered with it, as a Python program does (ADR 298).
_BEYOND_ALL = {"unregister"}

_BOMS = [name for name in codecs.__all__ if name.startswith("BOM")]


@pytest.fixture(autouse=True)
def _registry_left_as_found() -> Iterator[None]:
    """Unregister what a test's program registered and left registered.

    Python's codec registry is the process's, so a search block one program
    leaves behind answers every later lookup in the suite.
    """
    yield
    for search in list(codecs_._searches):
        codecs_._searches.remove(search)
        codecs.unregister(search)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_codecs_mirrors_codecs_s_all_but_files_and_base_classes() -> None:
    mirrored = {name for name in vars(Codecs) if is_message(name)}
    assert mirrored == (set(codecs.__all__) | _BEYOND_ALL) - _LEFT_OUT


def test_codecs_is_named_codecs(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Codecs.name().print()", capsys) == "Codecs\n"


def test_codecs_has_no_instances() -> None:
    assert (
        "TypeError: Codecs has no instances — send its functions to the "
        'class, as in Codecs.encode("olá", "utf-8")'
    ) in _refusal("Codecs()")


def test_codecs_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Codecs = 1")


@pytest.mark.parametrize("name", _BOMS)
def test_a_byte_order_mark_is_what_codecs_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Codecs.{name}.print()", capsys) == f"{getattr(codecs, name)!r}\n"


def test_text_is_encoded_and_decoded(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Codecs.encode("olá").print()
Codecs.encode("olá", "latin-1").print()
Codecs.encode("é", "ascii", "replace").print()
Codecs.encode("é", "ascii", errors="ignore").print()
Codecs.decode(b"ol\\xc3\\xa1").print()
Codecs.decode(bytearray(b"ol\\xe1"), "latin1").print()
Codecs.decode(b"\\xff\\xfea\\x00", "utf-16").print()
Codecs.decode(b"a\\xff", "ascii", "replace").print()
"""
    assert _printed(source, capsys) == (
        "b'ol\\xc3\\xa1'\nb'ol\\xe1'\nb'?'\nb''\nolá\nolá\na\na�\n"
    )


def test_a_codec_is_looked_up(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Codecs.lookup("utf8").name.print()
Codecs.lookup("latin-1").name.print()
info = Codecs.lookup("utf-8")
info.encode("hé").repr().print()
info.decode(b"h\\xc3\\xa9", "strict").repr().print()
info.print()
Codecs.getencoder("ascii")("a").repr().print()
Codecs.getdecoder("utf-16")(b"\\xff\\xfea\\x00").repr().print()
"""
    assert _printed(source, capsys) == (
        "utf-8\niso8859-1\n(b'h\\xc3\\xa9', 2)\n('hé', 3)\n<CodecInfo 'utf-8'>\n"
        "(b'a', 1)\n('a', 4)\n"
    )


def test_text_is_coded_in_pieces(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
e = Codecs.getincrementalencoder("utf-16")()
e.encode("a").print()
e.encode("b", True).print()
e.getstate().class_name().print()
e.reset().print()
e.setstate(0).print()
e.print()
d = Codecs.getincrementaldecoder("utf-8")("replace")
d.decode(b"\\xc3").repr().print()
d.decode(b"\\xa9", True).print()
d.reset().print()
d.print()
Codecs.iterencode(["a", "é"], "utf-8").repr().print()
Codecs.iterdecode([b"\\xc3", b"\\xa9", b"!"], "utf-8").repr().print()
Codecs.iterdecode([b"a\\xff"], "ascii", "ignore").repr().print()
"""
    assert _printed(source, capsys) == (
        "b'\\xff\\xfea\\x00'\nb'b\\x00'\nint\nNone\nNone\n<IncrementalEncoder>\n"
        "''\né\nNone\n<IncrementalDecoder>\n[b'a', b'\\xc3\\xa9']\n['é', '!']\n['a']\n"
    )


def test_every_codec_python_has_is_taken(capsys: pytest.CaptureFixture[str]) -> None:
    source = "\n".join(
        [
            'Codecs.encode("abc", "rot13").print()',
            'Codecs.decode(Codecs.encode(b"hi", "base64"), "base64").print()',
            'Codecs.decode(b"\\x80", "cp1252").print()',
            'Codecs.lookup("base64").name.print()',
            'Codecs.getencoder("utf-32")("a").at(1).print()',
            'Codecs.iterencode(["a"], "idna").at(0).print()',
            'Codecs.encode("é", "ascii", "namereplace").print()',
        ]
    )
    assert _printed(source, capsys) == (
        "nop\nb'hi'\n€\nbase64\n1\nb'a'\nb'\\\\N{LATIN SMALL LETTER E WITH ACUTE}'\n"
    )


def test_a_failure_is_python_s_and_answers_where(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Show:\n"
        "    def show(self, e):\n"
        "        e.encoding.print()\n"
        "        e.start.print()\n"
        "        e.end.print()\n"
        "        e.reason.print()\n"
        'Try(lambda: Codecs.encode("é", "ascii"))'
        ".except_(UnicodeEncodeError, lambda e: Show().show(e)).run()"
    )
    assert _printed(source, capsys) == "ascii\n0\n1\nordinal not in range(128)\n"
    assert "can't decode byte 0xff" in _caught(
        "UnicodeDecodeError", 'Codecs.decode(b"\\xff")', capsys
    )
    assert "can't decode byte 0xff" in _caught(
        "ValueError",
        'Codecs.getincrementaldecoder("utf-8")().decode(b"\\xff", True)',
        capsys,
    )
    assert "unknown encoding: nope" in _caught(
        "LookupError", 'Codecs.lookup("nope")', capsys
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Codecs.encode(5)", "#encode expects a str or bytes, got an int"),
        ("Codecs.decode(5)", "#decode expects a str or bytes, got an int"),
        ("Codecs.lookup(5)", "#lookup"),
        (
            'Codecs.lookup("utf-8").encode(5)',
            "#encode expects a str or bytes, got an int",
        ),
        ('Codecs.encode(b"x", "utf-8")', "#encode: this codec does not take a Bytes"),
        ('Codecs.encode("x", "base64")', "#encode: this codec does not take a Str"),
        (
            'Codecs.lookup("utf-8").decode("x")',
            "#decode: this codec does not take a Str",
        ),
        (
            'Codecs.getincrementaldecoder("utf-8")().decode("x")',
            "#decode: this codec does not take a Str",
        ),
        (
            'Codecs.getincrementalencoder("utf-8")().encode("a", "yes")',
            "#encode's final must be a bool, got a str",
        ),
        (
            'Codecs.getincrementaldecoder("utf-8")().decode(b"a", "yes")',
            "#decode's final must be a bool, got a str",
        ),
        (
            'Codecs.getincrementalencoder("utf-8")().setstate("a")',
            "#setstate's state must be an int, got a str",
        ),
        (
            'Codecs.iterencode(5, "utf-8")',
            "#iterencode expects a collection, got an int",
        ),
        (
            'Codecs.getincrementalencoder("utf-8")().class_()()',
            "IncrementalEncoder has no constructor",
        ),
        (
            'Codecs.getincrementaldecoder("utf-8")().class_()()',
            "IncrementalDecoder has no constructor",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


# A codec a program builds: text upper-cased as UTF-8 bytes, read back lower.
_SHOUT = """
class Up:
    def __init__(self, errors):
        self.errors = errors
    def encode(self, text, final):
        return text.upper().encode()
    def setstate(self, state):
        state.print()
class Down:
    def __init__(self, errors):
        self.seen = 0
    def decode(self, data, final):
        self.seen = self.seen + data.len()
        return data.decode().lower()
    def getstate(self):
        return (b"", self.seen)
    def reset(self):
        self.seen = 0
class Shout:
    def info(self):
        return Codecs.CodecInfo(
            lambda text, errors="strict": (text.upper().encode(), text.len()),
            lambda data, errors="strict": (data.decode().lower(), data.len()),
            incrementalencoder=Up,
            incrementaldecoder=lambda errors: Down(errors),
            name="shout",
        )
    def search(self, name):
        return (name == "shout").if_true_if_false(lambda: self.info(), lambda: None)
search = Shout().search
Codecs.register(search)
"""


def test_a_program_registers_its_own_codec(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _SHOUT + "\n".join(
        [
            '"abc".encode("shout").print()',
            'b"ABC".decode("shout").print()',
            'bytearray(b"ABC").decode("shout").print()',
            'bytes("hi", "shout").print()',
            'Codecs.encode("abc", "shout").print()',
            'Codecs.decode(b"ABC", "shout", "strict").print()',
            'Codecs.lookup("SHOUT").print()',
            'Codecs.lookup("shout").name.print()',
            'Codecs.lookup("shout").encode("ab").repr().print()',
            'Codecs.getdecoder("shout")(b"AB").repr().print()',
            # A name the block answers None for is looked up past it.
            'Try(lambda: Codecs.lookup("whisper"))'
            ".except_(LookupError, lambda e: e.message().print()).run()",
            "other = lambda name: None",
            "Codecs.register(other)",
            "Codecs.unregister(other)",
            "Codecs.unregister(search)",
            'Try(lambda: "a".encode("shout"))'
            ".except_(LookupError, lambda e: e.message().print()).run()",
            # Removing what is not registered does nothing, as in Python.
            "Codecs.unregister(search).print()",
        ]
    )
    assert _printed(source, capsys) == (
        "b'ABC'\nabc\nabc\nb'HI'\nb'ABC'\nabc\n<CodecInfo 'shout'>\nshout\n"
        "(b'AB', 2)\n('ab', 2)\nunknown encoding: whisper\nunknown encoding: shout\nNone\n"
    )
    assert codecs_._searches == []


def test_a_program_s_codec_codes_in_pieces(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _SHOUT + "\n".join(
        [
            'Codecs.iterencode(["a", "b"], "shout").repr().print()',
            'Codecs.iterdecode([b"A", b"B"], "shout").repr().print()',
            'e = Codecs.getincrementalencoder("shout")()',
            'e.encode("x").print()',
            # What the program's coder does not answer is Python's base's.
            "e.getstate().print()",
            "e.reset().print()",
            "e.setstate(7).print()",
            'd = Codecs.getincrementaldecoder("shout")("ignore")',
            'd.decode(b"XY").print()',
            "d.reset().print()",
        ]
    )
    assert _printed(source, capsys) == (
        "[b'A', b'B']\n['a', 'b']\nb'X'\n0\nNone\n7\nNone\nxy\nNone\n"
    )


def test_a_file_is_read_and_written_in_a_program_s_codec(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "shout.txt"
    source = _SHOUT + "\n".join(
        [
            f"p = Path({str(target)!r})",
            'p.write_text("hello", encoding="shout")',
            "p.read_bytes().print()",
            'p.read_text(encoding="shout").print()',
            'f = p.open(encoding="shout")',
            "f.read().print()",
            "f.close()",
        ]
    )
    assert _printed(source, capsys) == "b'HELLO'\nhello\nhello\n"


def test_a_codec_is_handed_the_handler_only_when_one_is_named(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            "only = lambda name: Codecs.CodecInfo("
            "lambda text: (text.encode(), 1), lambda data: (data.decode(), 1))",
            "Codecs.register(only)",
            '"ab".encode("only").print()',
            'b"ab".decode("only").print()',
            'Codecs.encode("ab", "only").print()',
            'Codecs.lookup("only").encode("ab").repr().print()',
            'Codecs.lookup("only").name.print()',
            'Codecs.lookup("only").print()',
            'Try(lambda: "ab".encode("only", "strict"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            "Codecs.unregister(only)",
        ]
    )
    assert _printed(source, capsys) == (
        "b'ab'\nab\nb'ab'\n(b'ab', 1)\nNone\n<CodecInfo None>\n"
        "block expects 1 argument, got 2\n"
    )


def test_a_codec_answers_what_its_blocks_answer(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            "odd = lambda name: Codecs.CodecInfo("
            "lambda text: (text, 1), lambda data: (5, 1))",
            "Codecs.register(odd)",
            'Codecs.encode("ab", "odd").print()',
            'Codecs.decode(b"ab", "odd").print()',
            'Try(lambda: "ab".encode("odd"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            'Try(lambda: b"ab".decode("odd"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            "Codecs.unregister(odd)",
        ]
    )
    assert _printed(source, capsys) == (
        "ab\n5\n'odd' encoder returned 'str' instead of 'bytes' — the Codecs "
        "message encode answers what the codec answers\n'odd' decoder returned "
        "'int' instead of 'str' — the Codecs message decode answers what the "
        "codec answers\n"
    )


def test_a_failure_in_a_program_s_codec_is_the_program_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            "bad = lambda name: Codecs.CodecInfo("
            'lambda text: TypeError.raise_("mine"), '
            'lambda data: TypeError.raise_("also mine"))',
            "Codecs.register(bad)",
            'Try(lambda: b"ab".decode("bad"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            'Try(lambda: Codecs.encode("ab", "bad"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            'Try(lambda: "ab".encode("bad"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            "Codecs.unregister(bad)",
        ]
    )
    assert _printed(source, capsys) == "also mine\nmine\nmine\n"


def test_a_codec_block_called_with_more_than_it_takes_says_so(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The machinery hands each block the data: one that takes nothing is
    # refused by its arity, not as a codec that does not take a Str.
    source = "\n".join(
        [
            'bare = lambda name: Codecs.CodecInfo(lambda: (b"", 0), lambda: ("", 0))',
            "Codecs.register(bare)",
            'Try(lambda: Codecs.encode("ab", "bare"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            'Try(lambda: Codecs.decode(b"ab", "bare"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            "Codecs.unregister(bare)",
        ]
    )
    assert _printed(source, capsys) == (
        "block expects 0 arguments, got 1\nblock expects 0 arguments, got 1\n"
    )


def test_an_incremental_coder_without_setstate_ignores_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            "class Plain:",
            "    def __init__(self, errors):",
            "        self.errors = errors",
            "    def encode(self, text, final):",
            "        return text.encode()",
            'plain = lambda name: (name == "plain").if_true_if_false(',
            "    lambda: Codecs.CodecInfo(",
            '        lambda text, errors="strict": (text.encode(), text.len()),',
            '        lambda data, errors="strict": (data.decode(), data.len()),',
            "        incrementalencoder=Plain,",
            '        name="plain",',
            "    ),",
            "    lambda: None,",
            ")",
            "Codecs.register(plain)",
            'e = Codecs.getincrementalencoder("plain")()',
            "e.setstate(5).print()",
            "e.getstate().print()",
            'e.encode("ok").print()',
            "Codecs.unregister(plain)",
        ]
    )
    assert _printed(source, capsys) == "None\n0\nb'ok'\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Codecs.encode(memoryview(b"abc"), "base64")', "b'YWJj\\n'"),
        ('Codecs.decode(memoryview(b"abc"), "utf-8")', "abc"),
    ],
    ids=["encode", "decode"],
)
def test_a_codec_is_handed_a_memoryview_s_bytes(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


def test_a_search_block_answers_a_codec_info_or_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            "five = lambda name: 5",
            "Codecs.register(five)",
            'Try(lambda: "ab".encode("anything"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            "Codecs.unregister(five)",
        ]
    )
    assert _printed(source, capsys) == (
        "a search block Codecs.register was handed must answer a CodecInfo "
        "or None, got an int\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            "Codecs.register(5)",
            "#register expects a block over an encoding's name, got an int",
        ),
        (
            "Codecs.CodecInfo(5, lambda data: data)",
            "#CodecInfo expects an encoder, got an int",
        ),
        (
            "Codecs.CodecInfo(lambda text: text, 5)",
            "#CodecInfo expects a decoder, got an int",
        ),
        (
            "Codecs.CodecInfo(lambda t: t, lambda d: d, incrementalencoder=5)",
            "#CodecInfo expects an incremental encoder, got an int",
        ),
        (
            "Codecs.CodecInfo(lambda t: t, lambda d: d, name=5)",
            "#CodecInfo expects a str, got an int",
        ),
        (
            "Codecs.CodecInfo(lambda t: t, lambda d: d, 5)",
            "#CodecInfo takes no stream reader or writer — "
            "Path.open reads and writes a file in any codec",
        ),
    ],
)
def test_a_codec_is_built_from_blocks(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


# Python's error-handler registry has no unregister, so each test's handler
# has a name of its own.
def test_a_program_adds_and_reads_error_handlers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            "class Mark:",
            "    def handle(self, e):",
            '        return ("<{}>".format(e.end), e.end)',
            "mark = Mark().handle",
            'Codecs.register_error("poop-test-mark", mark).print()',
            '"aé".encode("ascii", "poop-test-mark").print()',
            'b"a\\xffb".decode("utf-8", "poop-test-mark").print()',
            'Codecs.encode("aé", "ascii", "poop-test-mark").print()',
            'Codecs.getincrementalencoder("ascii")("poop-test-mark")'
            '.encode("é").print()',
            # The handler a program registered is the block it registered.
            '(Codecs.lookup_error("poop-test-mark") == mark).print()',
            'Codecs.lookup_error("replace").print()',
            'Try(lambda: "é".encode("ascii")).except_(UnicodeEncodeError, '
            'lambda e: Codecs.lookup_error("replace")(e).repr().print()).run()',
            # A handler may re-raise what it was handed, as `strict` does.
            'Codecs.register_error("poop-test-raise", lambda e: e.raise_())',
            'Try(lambda: "é".encode("ascii", "poop-test-raise"))'
            ".except_(UnicodeEncodeError, lambda e: e.message().print()).run()",
        ]
    )
    assert _printed(source, capsys) == (
        "None\nb'a<2>'\na<2>b\nb'a<2>'\nb'<1>'\nTrue\n<block>\n('?', 1)\n"
        "'ascii' codec can't encode character '\\xe9' in position 0: "
        "ordinal not in range(128)\n"
    )


def test_python_s_handlers_answer_what_python_s_do(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            'e = UnicodeEncodeError("ascii", "aé", 1, 2, "bad")',
            "Codecs.ignore_errors(e).repr().print()",
            "Codecs.replace_errors(e).repr().print()",
            "Codecs.xmlcharrefreplace_errors(e).repr().print()",
            "Codecs.backslashreplace_errors(e).repr().print()",
            "Codecs.namereplace_errors(e).repr().print()",
            'd = UnicodeDecodeError("utf-8", b"a\\xff", 1, 2, "bad")',
            "Codecs.replace_errors(d).repr().print()",
            "Codecs.backslashreplace_errors(d).repr().print()",
            'Try(lambda: "é".encode("ascii")).except_(UnicodeEncodeError, '
            "lambda e: Codecs.replace_errors(e).repr().print()).run()",
            "Try(lambda: Codecs.strict_errors(e))"
            ".except_(UnicodeEncodeError, lambda x: x.message().print()).run()",
            'Try(lambda: Codecs.lookup_error("strict")(e))'
            ".except_(UnicodeEncodeError, lambda x: x.message().print()).run()",
        ]
    )
    assert _printed(source, capsys) == (
        "('', 2)\n('?', 2)\n('&#233;', 2)\n('\\\\xe9', 2)\n"
        "('\\\\N{LATIN SMALL LETTER E WITH ACUTE}', 2)\n('�', 2)\n"
        "('\\\\xff', 2)\n('?', 1)\n"
        "'ascii' codec can't encode character '\\xe9' in position 1: bad\n"
        "'ascii' codec can't encode character '\\xe9' in position 1: bad\n"
    )


def test_a_unicode_error_is_built_from_poop_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            'UnicodeEncodeError("ascii", "é", 0, 1, "bad").print()',
            'UnicodeDecodeError("utf-8", b"\\xff", 0, 1, "bad").object.print()',
            'UnicodeTranslateError("é", 0, 1, "m").end.print()',
        ]
    )
    assert _printed(source, capsys) == (
        "UnicodeEncodeError: 'ascii' codec can't encode character '\\xe9' in "
        "position 0: bad\nb'\\xff'\n1\n"
    )


def test_python_s_failures_of_a_handler_are_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "\n".join(
        [
            'Codecs.register_error("poop-test-five", lambda e: 5)',
            'Try(lambda: "é".encode("ascii", "poop-test-five"))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            'Try(lambda: Codecs.replace_errors(ValueError("x")))'
            ".except_(TypeError, lambda e: e.message().print()).run()",
            'Try(lambda: Codecs.lookup_error("nope"))'
            ".except_(LookupError, lambda e: e.message().print()).run()",
        ]
    )
    assert _printed(source, capsys) == (
        "encoding error handler must return (str/bytes, int) tuple\n"
        "don't know how to handle ValueError in error callback\n"
        "unknown error handler name 'nope'\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Codecs.register_error("poop-test-bad", 5)',
            "#register_error expects a block over a UnicodeError, got an int",
        ),
        (
            "Codecs.register_error(5, lambda e: e)",
            "#register_error expects a str, got an int",
        ),
        ("Codecs.lookup_error(5)", "#lookup_error expects a str, got an int"),
        (
            "Codecs.replace_errors(5)",
            "#replace_errors expects a UnicodeError, got an int",
        ),
        (
            "Codecs.strict_errors(5)",
            "#strict_errors expects a UnicodeError, got an int",
        ),
        (
            'Codecs.lookup_error("ignore")(5)',
            "#lookup_error expects a UnicodeError, got an int",
        ),
        (
            'UnicodeEncodeError(1, "é", 0, 1, "bad")',
            "#UnicodeEncodeError's encoding must be a str, got an int",
        ),
        (
            'UnicodeDecodeError("utf-8", "x", 0, 1, "bad")',
            "#UnicodeDecodeError's object must be a bytes, got a str",
        ),
        (
            'UnicodeTranslateError("é", "0", 1, "m")',
            "#UnicodeTranslateError's start must be an int, got a str",
        ),
    ],
)
def test_a_handler_s_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str
) -> None:
    assert sentence in _refusal(send)
