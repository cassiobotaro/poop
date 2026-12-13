import binascii

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.binascii_ import Binascii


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


def test_binascii_mirrors_every_name_of_the_binascii_module() -> None:
    mirrored = {name for name in vars(Binascii) if is_message(name)}
    assert mirrored == {name for name in dir(binascii) if is_message(name)}


def test_binascii_is_named_binascii(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Binascii.name().print()", capsys) == "Binascii\n"


def test_binascii_has_no_instances() -> None:
    assert (
        "TypeError: Binascii has no instances — send its functions to the "
        'class, as in Binascii.hexlify(b"hi")'
    ) in _refusal("Binascii()")


def test_binascii_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Binascii = 1")


@pytest.mark.parametrize("name", [n for n in dir(binascii) if n.endswith("_ALPHABET")])
def test_an_alphabet_is_what_binascii_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Binascii.{name}.repr().print()", capsys) == (
        f"{getattr(binascii, name)!r}\n"
    )


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Binascii.hexlify(b"hi")', "b'6869'"),
        ('Binascii.b2a_hex(bytearray(b"hi"))', "b'6869'"),
        ('Binascii.hexlify(b"\\x01\\x02\\x03", "-")', "b'01-02-03'"),
        ('Binascii.b2a_hex(b"\\x01\\x02\\x03", b":", 2)', "b'01:0203'"),
        ('Binascii.unhexlify("6869")', "b'hi'"),
        ('Binascii.a2b_hex(b"68 69", ignorechars=b" ")', "b'hi'"),
        ('Binascii.b2a_base64(b"hi")', "b'aGk=\\n'"),
        ('Binascii.b2a_base64(b"hi", newline=False)', "b'aGk='"),
        ('Binascii.b2a_base64(b"hi", padded=False, wrapcol=0)', "b'aGk\\n'"),
        ('Binascii.a2b_base64("aGk=")', "b'hi'"),
        ('Binascii.a2b_base64("aGk", padded=False)', "b'hi'"),
        ('Binascii.a2b_base64("aGk=", strict_mode=True)', "b'hi'"),
        ('Binascii.b2a_base32(b"hi")', "b'NBUQ===='"),
        ('Binascii.a2b_base32("NBUQ====")', "b'hi'"),
        (
            'Binascii.a2b_base85(Binascii.b2a_base85(b"hi", pad=True))',
            "b'hi\\x00\\x00'",
        ),
        ('Binascii.a2b_base85(Binascii.b2a_base85(b"hi"))', "b'hi'"),
        (
            'Binascii.a2b_ascii85(Binascii.b2a_ascii85(b"hi", adobe=True), adobe=True)',
            "b'hi'",
        ),
        (
            'Binascii.a2b_ascii85(Binascii.b2a_ascii85(b"    ", foldspaces=True), foldspaces=True)',
            "b'    '",
        ),
        ('Binascii.a2b_uu(Binascii.b2a_uu(b"hi", backtick=True))', "b'hi'"),
        ('Binascii.b2a_qp(b"caf\\xe9")', "b'caf=E9'"),
        ('Binascii.b2a_qp(b"a b", False, True, True)', "b'a_b'"),
        ('Binascii.a2b_qp("caf=E9")', "b'caf\\xe9'"),
        ('Binascii.a2b_qp("a_b", header=True)', "b'a b'"),
        ('Binascii.crc32(b"hello")', str(binascii.crc32(b"hello"))),
        (
            'Binascii.crc32(b"lo", Binascii.crc32(b"hel"))',
            str(binascii.crc32(b"hello")),
        ),
        ('Binascii.crc_hqx(b"hello", 0)', str(binascii.crc_hqx(b"hello", 0))),
        ('Binascii.crc32(b"").class_name()', "int"),
    ],
)
def test_a_function_answers_what_binascii_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_malformed_encoding_is_binascii_s_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught("Binascii.Error", 'Binascii.unhexlify("zz")', capsys) == (
        "Non-hexadecimal digit found\n"
    )
    assert _caught("ValueError", 'Binascii.a2b_base64("a")', capsys) != ""


def test_incomplete_is_an_exception(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Try(lambda: Binascii.Incomplete("short").raise_())'
        ".except_(Exception, lambda e: e.kind().print()).run()"
    )
    assert _printed(source, capsys) == "Incomplete\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            "Binascii.hexlify(5)",
            "#hexlify's data must be a bytes-like object, got an int",
        ),
        (
            'Binascii.b2a_hex("hi")',
            "#b2a_hex's data must be a bytes-like object, got a str",
        ),
        (
            'Binascii.hexlify(b"ab", 5)',
            "#hexlify's sep must be a str or a bytes-like object, got an int",
        ),
        (
            'Binascii.hexlify(b"ab", "-", "x")',
            "#hexlify's bytes_per_sep must be an int, got a str",
        ),
        (
            "Binascii.unhexlify(5)",
            "#unhexlify's hexstr must be a str or a bytes-like object, got an int",
        ),
        (
            'Binascii.b2a_base64(b"x", padded="yes")',
            "#b2a_base64's padded must be a bool, got a str",
        ),
        (
            'Binascii.b2a_base64(b"x", alphabet="abc")',
            "#b2a_base64's alphabet must be a bytes-like object, got a str",
        ),
        (
            'Binascii.a2b_base32(b"x", canonical=None)',
            "#a2b_base32's canonical must be a bool, got a NoneType",
        ),
        (
            'Binascii.b2a_base85(b"x", wrapcol="w")',
            "#b2a_base85's wrapcol must be an int, got a str",
        ),
        (
            "Binascii.a2b_base85(None)",
            "#a2b_base85's data must be a str or a bytes-like object, got a NoneType",
        ),
        (
            'Binascii.b2a_ascii85(b"x", adobe="yes")',
            "#b2a_ascii85's adobe must be a bool, got a str",
        ),
        (
            'Binascii.a2b_ascii85(b"x", foldspaces="yes")',
            "#a2b_ascii85's foldspaces must be a bool, got a str",
        ),
        (
            'Binascii.b2a_uu(b"x", backtick="yes")',
            "#b2a_uu's backtick must be a bool, got a str",
        ),
        (
            "Binascii.a2b_uu(1)",
            "#a2b_uu's data must be a str or a bytes-like object, got an int",
        ),
        (
            'Binascii.b2a_qp(b"x", "yes")',
            "#b2a_qp's quotetabs must be a bool, got a str",
        ),
        ('Binascii.a2b_qp(b"x", "yes")', "#a2b_qp's header must be a bool, got a str"),
        ('Binascii.crc32("x")', "#crc32's data must be a bytes-like object, got a str"),
        ('Binascii.crc_hqx(b"x", "0")', "#crc_hqx's crc must be an int, got a str"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)


def test_a_value_binascii_refuses_keeps_its_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught("ValueError", 'Binascii.a2b_hex("é")', capsys) == (
        "string argument should contain only ASCII characters\n"
    )
    assert _caught("ValueError", 'Binascii.hexlify(b"ab", "--")', capsys) == (
        "sep must be length 1.\n"
    )
