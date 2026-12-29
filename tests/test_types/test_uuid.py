import uuid

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.string import Str
from poop.types.uuid_ import UUID, Uuid

_PYTHON_ORG = uuid.uuid5(uuid.NAMESPACE_DNS, "python.org")


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


# `uuid`'s names that `Uuid` leaves out: the command line's `main`, and the
# modules and aliases `uuid` holds for itself.
_UNMIRRORED = {
    "main",
    "Enum",
    "bytes_",
    "int_",
    "os",
    "sys",
    "time",
}


def test_uuid_mirrors_every_name_of_the_uuid_module() -> None:
    expected = {name for name in dir(uuid) if is_message(name)} - _UNMIRRORED
    assert {name for name in vars(Uuid) if is_message(name)} == expected


def test_uuid_s_type_answers_every_attribute_of_python_s_but_is_safe() -> None:
    expected = {name for name in dir(uuid.UUID) if is_message(name)} - {"is_safe"}
    sample = UUID(Str("12345678-1234-5678-1234-567812345678"))
    assert {name for name in expected if not hasattr(sample, name)} == set()


def test_uuid_is_named_uuid(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Uuid.name().print()", capsys) == "Uuid\n"


def test_uuid_has_no_instances() -> None:
    assert (
        "TypeError: Uuid has no instances — send its functions to the class, "
        "as in Uuid.uuid4()"
    ) in _refusal("Uuid()")


def test_uuid_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Uuid = 1")


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("NAMESPACE_DNS", uuid.NAMESPACE_DNS),
        ("NAMESPACE_URL", uuid.NAMESPACE_URL),
        ("NAMESPACE_OID", uuid.NAMESPACE_OID),
        ("NAMESPACE_X500", uuid.NAMESPACE_X500),
        ("NIL", uuid.NIL),
        ("MAX", uuid.MAX),
    ],
)
def test_a_uuid_constant_is_a_uuid_attribute(
    name: str, value: uuid.UUID, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Uuid.{name}.print()\nUuid.{name}.class_name().print()"
    assert _printed(source, capsys) == f"{value}\nUUID\n"


@pytest.mark.parametrize(
    "name", ["RESERVED_NCS", "RFC_4122", "RESERVED_MICROSOFT", "RESERVED_FUTURE"]
)
def test_a_variant_constant_is_a_str_attribute(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Uuid.{name}.print()\nUuid.{name}.class_name().print()"
    assert _printed(source, capsys) == f"{getattr(uuid, name)}\nstr\n"


@pytest.mark.parametrize(
    ("source", "out"),
    [
        ('Uuid.uuid5(Uuid.NAMESPACE_DNS, "python.org")', str(_PYTHON_ORG)),
        ('Uuid.uuid5(Uuid.NAMESPACE_DNS, b"python.org")', str(_PYTHON_ORG)),
        (
            'Uuid.uuid3(Uuid.NAMESPACE_URL, "https://poop")',
            str(uuid.uuid3(uuid.NAMESPACE_URL, "https://poop")),
        ),
        ("Uuid.uuid4().version", "4"),
        ("Uuid.uuid4().variant", uuid.RFC_4122),
        ("Uuid.uuid7().version", "7"),
        ("Uuid.uuid8(1, 2, 3)", str(uuid.uuid8(1, 2, 3))),
        ("Uuid.uuid8().version", "8"),
        (f'Uuid.UUID("{_PYTHON_ORG}")', str(_PYTHON_ORG)),
        (f'Uuid.UUID("{{{_PYTHON_ORG.hex.upper()}}}")', str(_PYTHON_ORG)),
        (f"Uuid.UUID(bytes={_PYTHON_ORG.bytes!r})", str(_PYTHON_ORG)),
        (f"Uuid.UUID(bytes=bytearray({_PYTHON_ORG.bytes!r}))", str(_PYTHON_ORG)),
        (f"Uuid.UUID(bytes_le={_PYTHON_ORG.bytes_le!r})", str(_PYTHON_ORG)),
        (f"Uuid.UUID(fields={_PYTHON_ORG.fields!r})", str(_PYTHON_ORG)),
        (f"Uuid.UUID(int={_PYTHON_ORG.int})", str(_PYTHON_ORG)),
        ("Uuid.UUID(int=0, version=4)", str(uuid.UUID(int=0, version=4))),
    ],
)
def test_uuid_answers_what_python_answers(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == f"{out}\n"


@pytest.mark.parametrize(
    "attribute",
    [
        "bytes",
        "bytes_le",
        "fields",
        "hex",
        "int",
        "urn",
        "version",
        "variant",
        "time_low",
        "time_mid",
        "time_hi_version",
        "clock_seq_hi_variant",
        "clock_seq_low",
        "node",
        "time",
        "clock_seq",
    ],
)
def test_an_attribute_of_python_s_uuid_is_an_attribute(
    attribute: str, capsys: pytest.CaptureFixture[str]
) -> None:
    native = getattr(_PYTHON_ORG, attribute)
    source = f'Uuid.UUID("{_PYTHON_ORG}").{attribute}.repr().print()'
    assert _printed(source, capsys) == f"{native!r}\n"


def test_a_uuid_without_a_version_answers_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("Uuid.NIL.version.print()", capsys) == "None\n"


@pytest.mark.parametrize(
    ("source", "out"),
    [
        (f'Uuid.UUID("{_PYTHON_ORG}").repr()', repr(_PYTHON_ORG)),
        (f'str(Uuid.UUID("{_PYTHON_ORG}")).upper()', str(_PYTHON_ORG).upper()),
        (f'int(Uuid.UUID("{_PYTHON_ORG}"))', str(_PYTHON_ORG.int)),
        (
            f'Uuid.UUID("{_PYTHON_ORG}") == Uuid.uuid5(Uuid.NAMESPACE_DNS, "python.org")',
            "True",
        ),
        ('Uuid.NIL == "00000000-0000-0000-0000-000000000000"', "False"),
        ("Uuid.NIL < Uuid.MAX", "True"),
        ("Uuid.MAX >= Uuid.NIL", "True"),
        ("[Uuid.MAX, Uuid.NIL].sorted().at(0) == Uuid.NIL", "True"),
        ("{Uuid.NIL: 1}.at(Uuid.UUID(int=0))", "1"),
        ("Uuid.uuid4() == Uuid.uuid4()", "False"),
        ("Uuid.uuid7() < Uuid.uuid7()", "True"),
    ],
)
def test_a_uuid_converts_compares_and_hashes_as_python_s(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{out}\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("Uuid.UUID(5)", "TypeError: #UUID's hex must be a str, got an int"),
        (
            'Uuid.UUID(bytes="x")',
            "TypeError: #UUID's bytes must be a bytes-like object, got a str",
        ),
        (
            "Uuid.UUID(fields=5)",
            "TypeError: #UUID's fields must be a sequence of six ints, got an int",
        ),
        ('Uuid.UUID(int="1")', "TypeError: #UUID's int must be an int, got a str"),
        (
            'Uuid.uuid5("ns", "x")',
            "TypeError: #uuid5's namespace must be a UUID, got a str",
        ),
        (
            "Uuid.uuid3(Uuid.NIL, 5)",
            "TypeError: #uuid3's name must be a str or a bytes, got an int",
        ),
        ('Uuid.uuid8("a")', "TypeError: #uuid8's a must be an int, got a str"),
        ("Uuid.NIL < 1", "TypeError"),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ('Uuid.UUID("nope")', "ValueError: badly formed hexadecimal UUID string"),
        ('Uuid.UUID(bytes=b"x")', "ValueError: bytes is not a 16-char string"),
        ("Uuid.UUID(int=-1)", "ValueError: int is out of range (need a 128-bit value)"),
        ("Uuid.UUID(int=0, version=9)", "ValueError: illegal version number"),
        (
            "Uuid.UUID()",
            "TypeError: one of the hex, bytes, bytes_le, fields, or int arguments must be given",
        ),
    ],
)
def test_a_wrong_value_raises_uuid_s_sentence(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_uuid1_and_uuid6_take_a_node_and_a_clock_sequence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "a = Uuid.uuid1(node=1, clock_seq=2)\n"
        "(a.version, a.node, a.clock_seq).print()\n"
        "b = Uuid.uuid6(node=5, clock_seq=3)\n"
        "(b.version, b.node, b.clock_seq).print()\n"
        "Uuid.uuid1().version.print()\n"
        "Uuid.getnode().class_name().print()\n"
    )
    assert _printed(source, capsys) == "1 1 2\n6 5 3\n1\nint\n"


def test_is_safe_answers_a_safe_uuid_member(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Uuid.uuid4().is_safe.print()\n"
        "Uuid.SafeUUID.safe.value.print()\n"
        "Uuid.SafeUUID.unsafe.value.print()\n"
        "Uuid.uuid1().is_safe.class_name().print()\n"
    )
    assert _printed(source, capsys) == "SafeUUID.unknown\n0\n-1\nSafeUUID\n"


def test_uuid1_refuses_a_node_of_another_kind() -> None:
    assert "#uuid1's node must be an int, got a str" in _refusal('Uuid.uuid1(node="x")')


def test_an_attribute_is_read_only() -> None:
    assert "AttributeError: UUID computes #hex — it cannot be assigned" in _refusal(
        'u = Uuid.NIL\nu.hex = "x"'
    )
