import base64

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.base64_ import Base64


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


# `base64`'s names that `Base64` leaves out: the command line's `main`, and
# `binascii` and `bytes_types`, which `base64` holds for itself.
_UNMIRRORED = {"main", "binascii", "bytes_types"}


def test_base64_mirrors_every_name_of_the_base64_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    expected = {name for name in dir(base64) if is_message(name)} - _UNMIRRORED
    assert {name for name in vars(Base64) if is_message(name)} == expected


def test_base64_is_named_base64(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Base64.name().print()", capsys) == "Base64\n"


def test_base64_has_no_instances() -> None:
    assert (
        "TypeError: Base64 has no instances — send its functions to the class, "
        'as in Base64.b64encode(b"hi")'
    ) in _refusal("Base64()")


def test_base64_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Base64 = 1")


@pytest.mark.parametrize(
    ("name", "value"), [("MAXLINESIZE", "76"), ("MAXBINSIZE", "57")]
)
def test_a_constant_is_an_int_attribute(
    name: str, value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Base64.{name}.print()\nBase64.{name}.class_name().print()"
    assert _printed(source, capsys) == f"{value}\nint\n"


@pytest.mark.parametrize(
    ("source", "out"),
    [
        ('Base64.b64encode(b"hi")', "b'aGk='"),
        ('Base64.b64encode(bytearray(b"hi"))', "b'aGk='"),
        ('Base64.b64encode(memoryview(b"hi"))', "b'aGk='"),
        ('Base64.b64encode(b"\\xfb\\xff", b"-_")', "b'-_8='"),
        ('Base64.b64encode(b"hi", padded=False)', "b'aGk'"),
        ('Base64.b64encode(b"hello world", wrapcol=8)', "b'aGVsbG8g\\nd29ybGQ='"),
        ('Base64.b64decode("aGk=")', "b'hi'"),
        ('Base64.b64decode(b"aGk=")', "b'hi'"),
        ('Base64.b64decode(b"-_8=", b"-_")', "b'\\xfb\\xff'"),
        ('Base64.b64decode(b"aGk", padded=False)', "b'hi'"),
        ('Base64.b64decode(b"a Gk=", ignorechars=b" ")', "b'hi'"),
        ('Base64.standard_b64encode(b"hi")', "b'aGk='"),
        ('Base64.standard_b64decode(b"aGk=")', "b'hi'"),
        ('Base64.urlsafe_b64encode(b"\\xfb\\xff")', "b'-_8='"),
        ('Base64.urlsafe_b64encode(b"\\xfb\\xff", padded=False)', "b'-_8'"),
        ('Base64.urlsafe_b64decode(b"-_8")', "b'\\xfb\\xff'"),
        ('Base64.b32encode(b"hi")', "b'NBUQ===='"),
        ('Base64.b32decode(b"nbuq====", True)', "b'hi'"),
        ('Base64.b32decode(b"NBUQ====", map01=b"L")', "b'hi'"),
        ('Base64.b32hexencode(b"hi")', "b'D1KG===='"),
        ('Base64.b32hexdecode(b"d1kg====", True)', "b'hi'"),
        ('Base64.b16encode(b"hi")', "b'6869'"),
        ('Base64.b16decode(b"6869")', "b'hi'"),
        ('Base64.b16decode(b"6a6b", casefold=True)', "b'jk'"),
        ('Base64.b85encode(b"hi")', "b'XlV'"),
        ('Base64.b85decode(b"XlV")', "b'hi'"),
        ('Base64.a85encode(b"hi", adobe=True)', "b'<~BP@~>'"),
        ('Base64.a85decode(b"<~BP@~>", adobe=True)', "b'hi'"),
        ('Base64.z85encode(b"hiya")', "b'xLz:2'"),
        ('Base64.z85decode(b"xLz:2")', "b'hiya'"),
        ('Base64.encodebytes(b"hi")', "b'aGk=\\n'"),
        ('Base64.decodebytes(b"aGk=\\n")', "b'hi'"),
    ],
)
def test_a_function_answers_what_base64_answers(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.repr().print()", capsys) == f"{out}\n"


def test_what_comes_out_is_a_bytes(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Base64.b64encode(b"hi").decode().upper().print()'
    assert _printed(source, capsys) == "AGK=\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            'Base64.b64encode("hi")',
            "TypeError: #b64encode's s must be a bytes-like object, got a str",
        ),
        (
            "Base64.b64decode(5)",
            "TypeError: #b64decode's s must be a str or a bytes-like object, "
            "got an int",
        ),
        (
            'Base64.encodebytes("hi")',
            "TypeError: #encodebytes's s must be a bytes-like object, got a str",
        ),
        (
            'Base64.b64encode(b"hi", "-_")',
            "TypeError: #b64encode's altchars must be a bytes-like object, got a str",
        ),
        (
            'Base64.b64encode(b"hi", padded="yes")',
            "TypeError: #b64encode's padded must be a bool, got a str",
        ),
        (
            'Base64.b64decode(b"aGk=", validate="yes")',
            "TypeError: #b64decode's validate must be a bool, got a str",
        ),
        (
            'Base64.b16encode(b"hi", wrapcol="8")',
            "TypeError: #b16encode's wrapcol must be an int, got a str",
        ),
        (
            'Base64.b32decode(b"A", map01=1)',
            "TypeError: #b32decode's map01 must be a str or a bytes-like object, "
            "got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ('Base64.b64decode("abc")', "Error: Incorrect padding"),
        ('Base64.b16decode(b"zz")', "Error: Non-hexadecimal digit found"),
        (
            'Base64.b64decode("é")',
            "ValueError: string argument should contain only ASCII characters",
        ),
        ('Base64.b64encode(b"x", b"abc")', "ValueError: invalid altchars: b'abc'"),
        (
            'Base64.b64encode(b"x", wrapcol=-1)',
            "ValueError: Cannot convert negative int",
        ),
    ],
)
def test_a_wrong_value_raises_base64_s_sentence(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_a_malformed_encoding_is_a_value_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: Base64.b64decode("abc"))'
        ".except_(ValueError, lambda e: e.kind().name() + ': ' + e.message())"
        ".run().print()"
    )
    assert _printed(source, capsys) == "Error: Incorrect padding\n"


def test_a_block_s_own_error_passes_through() -> None:
    # Not a `base64` failure: a POOP one raised before the call, kept as is.
    assert "ZeroDivisionError" in _refusal("Base64.b64encode(1 / 0)")


def test_encode_and_decode_read_one_file_and_write_another(
    tmp_path: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = str(tmp_path).replace("\\", "/")
    source = (
        f'src = Path("{folder}/in.bin")\n'
        f'mid = Path("{folder}/mid.txt")\n'
        f'out = Path("{folder}/out.bin")\n'
        'src.write_bytes(b"poop" * 30)\n'
        'With(lambda: src.open("rb")).do(lambda i: With(lambda: mid.open("wb"))'
        ".do(lambda o: Base64.encode(i, o).print()))\n"
        'With(lambda: mid.open("rb")).do(lambda i: With(lambda: out.open("wb"))'
        ".do(lambda o: Base64.decode(i, o)))\n"
        "mid.read_bytes().slice(0, 8).print()\n"
        '(out.read_bytes() == b"poop" * 30).print()\n'
    )
    assert _printed(source, capsys) == "None\nb'cG9vcHBv'\nTrue\n"


@pytest.mark.parametrize(
    ("send", "data"),
    [("encode", b"hi"), ("decode", b"aGk=\n")],
    ids=["encode", "decode"],
)
def test_an_output_opened_for_reading_is_refused_as_an_os_error(
    send: str,
    data: bytes,
    tmp_path: pytest.TempPathFactory,
    capsys: pytest.CaptureFixture[str],
) -> None:
    folder = str(tmp_path).replace("\\", "/")
    source = (
        f'src = Path("{folder}/in.bin")\n'
        f'out = Path("{folder}/out.bin")\n'
        f"src.write_bytes({data!r})\n"
        'out.write_bytes(b"")\n'
        'With(lambda: src.open("rb")).do(lambda i: With(lambda: out.open("rb"))'
        f".do(lambda o: Try(lambda: Base64.{send}(i, o))"
        ".except_(OSError, lambda e: e.print()).run()))\n"
    )
    assert _printed(source, capsys) == "UnsupportedOperation: write\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            'Base64.encode("a", Io.BytesIO())',
            "#encode's input must be a file opened as bytes, got a str",
        ),
        (
            "Base64.decode(Io.BytesIO(), Io.StringIO())",
            "#decode's output must be a file opened as bytes, got a StringIO",
        ),
    ],
)
def test_encode_and_decode_take_files_opened_as_bytes(
    source: str, refusal: str
) -> None:
    assert refusal in _refusal(source)


def test_decode_refuses_a_malformed_file_as_base64_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: Base64.decode(Io.BytesIO(b"abc"), Io.BytesIO()))'
        ".except_(ValueError, lambda e: e.message()).run().print()"
    )
    assert _printed(source, capsys) == "Incorrect padding\n"
