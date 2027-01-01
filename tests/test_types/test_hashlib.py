# ruff: noqa: S324 — md5 and sha1 are mirrored, so the tests call them
import hashlib
import hmac

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.hashlib_ import HASH, HASHXOF, Hashlib, blake2b, blake2s


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_hashlib_mirrors_every_name_of_hashlib_all() -> None:
    # A later Python's new name fails here.
    expected = set(hashlib.__all__)
    assert {name for name in vars(Hashlib) if is_message(name)} == expected


@pytest.mark.parametrize(
    ("poop", "native"),
    [
        (Hashlib.sha256(), hashlib.sha256()),
        (Hashlib.shake_128(), hashlib.shake_128()),
        (blake2b(), hashlib.blake2b()),
        (blake2s(), hashlib.blake2s()),
    ],
)
def test_a_hash_answers_every_name_of_its_python_twin(
    poop: object, native: object
) -> None:
    expected = {name for name in dir(native) if is_message(name)}
    assert {name for name in expected if not hasattr(poop, name)} == set()


def test_the_hash_classes_are_python_s() -> None:
    assert [c.__name__ for c in (HASH, HASHXOF, blake2b, blake2s)] == [
        type(hashlib.sha256()).__name__,
        type(hashlib.shake_128()).__name__,
        "blake2b",
        "blake2s",
    ]


def test_hashlib_is_named_hashlib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Hashlib.name().print()", capsys) == "Hashlib\n"


def test_hashlib_has_no_instances() -> None:
    assert (
        "TypeError: Hashlib has no instances — send its functions to the class, "
        'as in Hashlib.sha256(b"poop")'
    ) in _refusal("Hashlib()")


def test_hashlib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Hashlib = 1")


@pytest.mark.parametrize(
    "algorithm",
    [
        "md5",
        "sha1",
        "sha224",
        "sha256",
        "sha384",
        "sha512",
        "sha3_224",
        "sha3_256",
        "sha3_384",
        "sha3_512",
        "blake2b",
        "blake2s",
    ],
)
def test_a_constructor_answers_python_s_digest(
    algorithm: str, capsys: pytest.CaptureFixture[str]
) -> None:
    native = getattr(hashlib, algorithm)(b"poop")
    source = (
        f'h = Hashlib.{algorithm}(b"poop")\n'
        "h.hexdigest().print()\n"
        "h.digest().repr().print()\n"
        "h.name.print()\n"
        "h.digest_size.print()\n"
        "h.block_size.print()"
    )
    assert _printed(source, capsys) == (
        f"{native.hexdigest()}\n{native.digest()!r}\n{native.name}\n"
        f"{native.digest_size}\n{native.block_size}\n"
    )


@pytest.mark.parametrize("algorithm", ["shake_128", "shake_256"])
def test_a_shake_digest_takes_its_length(
    algorithm: str, capsys: pytest.CaptureFixture[str]
) -> None:
    native = getattr(hashlib, algorithm)(b"poop")
    source = (
        f'h = Hashlib.{algorithm}(b"poop")\n'
        "h.hexdigest(5).print()\n"
        "h.digest(3).repr().print()\n"
        "h.class_name().print()"
    )
    assert _printed(source, capsys) == (
        f"{native.hexdigest(5)}\n{native.digest(3)!r}\nHASHXOF\n"
    )


@pytest.mark.parametrize(
    ("source", "out"),
    [
        ("Hashlib.sha256().class_name()", "HASH"),
        ('Hashlib.blake2b(b"").class_name()', "blake2b"),
        (
            'Hashlib.sha256(bytearray(b"poop")).hexdigest()',
            hashlib.sha256(b"poop").hexdigest(),
        ),
        (
            'Hashlib.sha256(memoryview(b"poop")).hexdigest()',
            hashlib.sha256(b"poop").hexdigest(),
        ),
        (
            'Hashlib.md5(b"poop", usedforsecurity=False).hexdigest()',
            hashlib.md5(b"poop").hexdigest(),
        ),
        ('Hashlib.new("sha1", b"poop").hexdigest()', hashlib.sha1(b"poop").hexdigest()),
        ('Hashlib.new("sha512_256").name', "sha512_256"),
        ('Hashlib.new("shake_256").class_name()', "HASHXOF"),
        (
            'Hashlib.new("blake2b", b"poop", digest_size=8).hexdigest()',
            hashlib.blake2b(b"poop", digest_size=8).hexdigest(),
        ),
        (
            'Hashlib.blake2b(b"poop", digest_size=8, key=b"k", salt=b"s", person=b"p").hexdigest()',
            hashlib.blake2b(
                b"poop", digest_size=8, key=b"k", salt=b"s", person=b"p"
            ).hexdigest(),
        ),
        (
            'Hashlib.blake2s(b"poop", fanout=2, depth=3, leaf_size=4, node_offset=5, node_depth=6, inner_size=7, last_node=True).hexdigest()',
            hashlib.blake2s(
                b"poop",
                fanout=2,
                depth=3,
                leaf_size=4,
                node_offset=5,
                node_depth=6,
                inner_size=7,
                last_node=True,
            ).hexdigest(),
        ),
        ("Hashlib.blake2b.SALT_SIZE", "16"),
        ("Hashlib.blake2b.PERSON_SIZE", "16"),
        ("Hashlib.blake2b.MAX_KEY_SIZE", "64"),
        ("Hashlib.blake2s.MAX_DIGEST_SIZE", "32"),
        (
            'Hashlib.pbkdf2_hmac("sha256", b"pw", b"salt", 2, 8).hex()',
            hashlib.pbkdf2_hmac("sha256", b"pw", b"salt", 2, 8).hex(),
        ),
        (
            'Hashlib.pbkdf2_hmac("sha256", b"pw", b"salt", 2).hex()',
            hashlib.pbkdf2_hmac("sha256", b"pw", b"salt", 2).hex(),
        ),
        (
            'Hashlib.scrypt(b"pw", salt=b"s", n=2, r=1, p=1, dklen=8).hex()',
            hashlib.scrypt(b"pw", salt=b"s", n=2, r=1, p=1, dklen=8).hex(),
        ),
        ('Hashlib.algorithms_guaranteed.includes("sha256")', "True"),
        ('Hashlib.algorithms_available.includes("sha256")', "True"),
        ("Hashlib.algorithms_guaranteed.class_name()", "frozenset"),
        (
            "Hashlib.algorithms_guaranteed.len()",
            str(len(hashlib.algorithms_guaranteed)),
        ),
    ],
)
def test_hashlib_answers_what_python_answers(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == f"{out}\n"


def test_update_feeds_the_hash_and_answers_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'h = Hashlib.sha256(b"po")\nh.update(b"op").print()\nh.hexdigest().print()'
    assert _printed(source, capsys) == (
        f"None\n{hashlib.sha256(b'poop').hexdigest()}\n"
    )


@pytest.mark.parametrize(
    "make", ['Hashlib.sha256(b"a")', 'Hashlib.blake2s(b"a")', 'Hashlib.shake_128(b"a")']
)
def test_copy_is_independent_and_of_the_same_class(
    make: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"h = {make}\n"
        "c = h.copy()\n"
        'c.update(b"b")\n'
        "(c.class_name() == h.class_name()).print()\n"
        "(c.name == h.name).print()\n"
        "c.is_identical(h).print()"
    )
    assert _printed(source, capsys) == "True\nTrue\nFalse\n"


def test_a_hash_prints_as_python_s_repr(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed('Hashlib.sha256(b"").print()', capsys).startswith(
        "<sha256 _hashlib.HASH object @ 0x"
    )


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            'Hashlib.sha256("poop")',
            "TypeError: #sha256's data must be a bytes-like object, got a str",
        ),
        (
            'Hashlib.sha256().update("poop")',
            "TypeError: #update's data must be a bytes-like object, got a str",
        ),
        (
            'Hashlib.sha256(usedforsecurity="no")',
            "TypeError: #sha256's usedforsecurity must be a bool, got a str",
        ),
        (
            'Hashlib.shake_128().digest("4")',
            "TypeError: #digest's length must be an int, got a str",
        ),
        (
            "Hashlib.new(5)",
            "TypeError: #new's name must be a str, got an int",
        ),
        (
            'Hashlib.new("sha256", digest_size=8)',
            "TypeError: #new's digest_size is not a parameter of sha256",
        ),
        (
            'Hashlib.blake2b(key="k")',
            "TypeError: #blake2b's key must be a bytes-like object, got a str",
        ),
        (
            'Hashlib.blake2s(fanout="2")',
            "TypeError: #blake2s's fanout must be an int, got a str",
        ),
        (
            'Hashlib.pbkdf2_hmac(b"sha256", b"pw", b"s", 1)',
            "TypeError: #pbkdf2_hmac's hash_name must be a str, got a bytes",
        ),
        (
            "HASH()",
            "NameError",
        ),
        (
            "Hashlib.sha256().class_()()",
            "TypeError: HASH has no constructor — Hashlib.sha256 and its siblings answer one",
        ),
        (
            "Hashlib.shake_128().class_()()",
            "TypeError: HASHXOF has no constructor — Hashlib.shake_128 and "
            "Hashlib.shake_256 answer one",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ('Hashlib.new("nope")', "ValueError: unsupported hash algorithm nope"),
        ("Hashlib.shake_128().digest(-1)", "ValueError: length cannot be negative"),
        (
            "Hashlib.blake2b(digest_size=100)",
            "ValueError: digest_size for blake2b must be between 1 and 64 bytes, got 100",
        ),
        (
            'Hashlib.pbkdf2_hmac("sha256", b"p", b"s", 0)',
            "ValueError: iteration value must be greater than 0.",
        ),
        (
            'Hashlib.scrypt(b"p", salt=b"s", n=3, r=1, p=1)',
            "ValueError: n must be a power of 2",
        ),
    ],
)
def test_a_wrong_value_raises_hashlib_s_sentence(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_a_poop_error_raised_on_the_way_in_passes_through() -> None:
    assert "ZeroDivisionError" in _refusal("Hashlib.sha256(1 / 0)")


def test_an_attribute_is_read_only() -> None:
    assert "AttributeError: HASH computes #name — it cannot be assigned" in _refusal(
        'h = Hashlib.md5()\nh.name = "x"'
    )


@pytest.mark.parametrize(
    ("digest", "name"),
    [
        ('"sha256"', "sha256"),
        ("Hashlib.sha256", "sha256"),
        ("Hashlib.blake2b", "blake2b"),
    ],
)
def test_file_digest_reads_a_file_opened_as_bytes(
    digest: str, name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f'h = Hashlib.file_digest(Io.BytesIO(b"poop" * 30), {digest})\n'
        "h.name.print()\n"
        "h.hexdigest().print()\n"
    )
    expected = hashlib.new(name, b"poop" * 30).hexdigest()
    assert _printed(source, capsys) == f"{name}\n{expected}\n"


def test_file_digest_feeds_the_hash_a_block_answers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'mac = Hmac.HMAC(b"key", digestmod=Hashlib.sha512)\n'
        'h = Hashlib.file_digest(Io.BytesIO(b"somedata"), lambda: mac)\n'
        "h.is_identical(mac).print()\n"
        "h.hexdigest().print()\n"
    )
    expected = hmac.new(b"key", b"somedata", "sha512").hexdigest()
    assert _printed(source, capsys) == f"True\n{expected}\n"


def test_file_digest_hashes_the_whole_of_a_bytes_io(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'f = Io.BytesIO(b"abcdef")\n'
        "f.read(3)\n"
        'Hashlib.file_digest(f, "sha256").hexdigest().print()\n'
        "f.tell().print()\n"
    )
    expected = hashlib.sha256(b"abcdef").hexdigest()
    assert _printed(source, capsys) == f"{expected}\n3\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            'Hashlib.file_digest("a", "md5")',
            "#file_digest's fileobj must be a file opened as bytes, got a str",
        ),
        (
            'Hashlib.file_digest(Io.BytesIO(b"a"), 5)',
            "#file_digest's digest must be a str, one of Hashlib's constructors or "
            "a block that answers a hash, got an int",
        ),
        (
            'Hashlib.file_digest(Io.BytesIO(b"a"), "nope")',
            "ValueError: unsupported hash algorithm nope",
        ),
    ],
)
def test_file_digest_refusals(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)
