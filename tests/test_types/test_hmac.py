import hashlib
import hmac
from types import ModuleType

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.bytes import Bytes
from poop.types.hmac_ import HMAC, Hmac
from poop.types.string import Str


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_hmac_mirrors_every_public_name_of_hmac() -> None:
    # `hmac` has no `__all__`: its public names are those its module defines,
    # the modules it imports aside. A later Python's new name fails here.
    expected = {
        name
        for name, value in vars(hmac).items()
        if is_message(name) and not isinstance(value, ModuleType)
    }
    assert {name for name in vars(Hmac) if is_message(name)} == expected


def test_an_hmac_answers_every_name_of_its_python_twin() -> None:
    poop = Hmac.new(Bytes(b"k"), Bytes(b"m"), Str("sha256"))
    native = hmac.new(b"k", b"m", "sha256")
    expected = {name for name in dir(native) if is_message(name)}
    assert {name for name in expected if not hasattr(poop, name)} == set()


def test_the_hmac_class_is_python_s() -> None:
    assert HMAC.__name__ == hmac.HMAC.__name__


def test_hmac_is_named_hmac(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Hmac.name().print()", capsys) == "Hmac\n"


def test_hmac_has_no_instances() -> None:
    assert (
        "TypeError: Hmac has no instances — send its functions to the class, "
        'as in Hmac.new(b"key", b"msg", "sha256")'
    ) in _refusal("Hmac()")


def test_hmac_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Hmac = 1")


@pytest.mark.parametrize(
    "digestmod",
    ['"sha256"', "Hashlib.sha256", '"sha3_512"', "Hashlib.md5", "Hashlib.blake2b"],
)
def test_new_answers_python_s_hexdigest(
    digestmod: str, capsys: pytest.CaptureFixture[str]
) -> None:
    name = digestmod.strip('"').removeprefix("Hashlib.")
    expected = hmac.new(b"key", b"msg", name).hexdigest()
    source = f'Hmac.new(b"key", b"msg", {digestmod}).hexdigest().print()'
    assert _printed(source, capsys) == expected + "\n"


def test_hmac_builds_as_new_does(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'a = Hmac.HMAC(b"key", b"msg", digestmod="sha1")\n'
        'b = Hmac.new(b"key", b"msg", "sha1")\n'
        "(a.digest() == b.digest()).print()\n"
        "a.name.print()\n"
        "a.digest_size.print()\n"
        "a.block_size.print()\n"
        "a.blocksize.print()"
    )
    assert _printed(source, capsys) == "True\nhmac-sha1\n20\n64\n64\n"


def test_digest_answers_python_s_bytes(capsys: pytest.CaptureFixture[str]) -> None:
    expected = hmac.digest(b"key", bytearray(b"msg"), "md5").hex()
    source = 'Hmac.digest(b"key", bytearray(b"msg"), "md5").hex().print()'
    assert _printed(source, capsys) == expected + "\n"


def test_update_feeds_the_hmac_and_answers_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'h = Hmac.new(b"key", digestmod=Hashlib.sha256)\n'
        'h.update(b"ms").print()\n'
        'h.update(memoryview(b"g"))\n'
        "h.hexdigest().print()"
    )
    expected = hmac.new(b"key", b"msg", hashlib.sha256).hexdigest()
    assert _printed(source, capsys) == f"None\n{expected}\n"


def test_copy_is_independent(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'h = Hmac.new(b"key", b"msg", "sha256")\n'
        "c = h.copy()\n"
        'c.update(b"!")\n'
        "(c.digest() == h.digest()).print()\n"
        "c.class_name().print()"
    )
    assert _printed(source, capsys) == "False\nHMAC\n"


def test_an_hmac_prints_as_its_class(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed('Hmac.new(b"k", b"m", "md5").print()', capsys) == "<HMAC>\n"


@pytest.mark.parametrize(
    ("source", "answer"),
    [
        ('Hmac.compare_digest("abc", "abc")', "True"),
        ('Hmac.compare_digest(b"abc", bytearray(b"abd"))', "False"),
        ('Hmac.compare_digest(b"abc", memoryview(b"abc"))', "True"),
    ],
)
def test_compare_digest_answers_a_boolean(
    source: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == answer + "\n"


def test_the_constants_are_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "(Hmac.trans_36.len()).print()\n"
        "Hmac.trans_5C.at(0).print()\n"
        "Hmac.digest_size.print()"
    )
    assert _printed(source, capsys) == f"256\n{hmac.trans_5C[0]}\nNone\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            'Hmac.new("key", b"msg", "sha256")',
            "TypeError: #new's key must be a bytes or a bytearray, got a str",
        ),
        (
            'Hmac.new(memoryview(b"key"), b"msg", "sha256")',
            "TypeError: #new's key must be a bytes or a bytearray, got a memoryview",
        ),
        (
            'Hmac.new(b"key", "msg", "sha256")',
            "TypeError: #new's msg must be a bytes-like object, got a str",
        ),
        (
            'Hmac.new(b"key", b"msg")',
            "TypeError: #new's digestmod is required — "
            'as in Hmac.new(b"key", b"msg", "sha256")',
        ),
        (
            'Hmac.HMAC(b"key", b"msg", lambda: Hashlib.sha256())',
            "TypeError: #HMAC's digestmod must be a str or one of Hashlib's "
            "constructors, got a block",
        ),
        (
            'Hmac.digest(b"key", b"msg", 1)',
            "TypeError: #digest's digest must be a str or one of Hashlib's "
            "constructors, got an int",
        ),
        (
            'Hmac.new(b"key", b"msg", "md5").update("x")',
            "TypeError: #update's msg must be a bytes-like object, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            'Hmac.new(b"key", b"msg", "nope")',
            "ValueError: unsupported hash algorithm nope",
        ),
        (
            'Hmac.digest(b"key", b"msg", Hashlib.shake_128)',
            "ValueError: unsupported hash algorithm shake_128",
        ),
        (
            'Hmac.compare_digest("é", "é")',
            "TypeError: comparing strings with non-ASCII characters is not supported",
        ),
        (
            'Hmac.compare_digest("a", b"a")',
            "TypeError: a bytes-like object is required, not 'str'",
        ),
    ],
)
def test_a_wrong_value_raises_hmac_s_sentence(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_an_attribute_is_read_only() -> None:
    assert "AttributeError: HMAC computes #name — it cannot be assigned" in _refusal(
        'h = Hmac.new(b"k", b"m", "md5")\nh.name = "x"'
    )
