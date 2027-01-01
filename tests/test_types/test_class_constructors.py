"""A constructor sent to a program's class builds it through its `__init__`, as
Python's calls the class: `Key.fromhex("6162")`, `Root.cwd()`."""

from pathlib import Path

import pytest

from poop.interpreter import Interpreter


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


@pytest.mark.parametrize(
    ("base", "send", "handed"),
    [
        ("bytes", 'fromhex("6162")', "b'ab'"),
        ("float", 'fromhex("0x1p1")', "2.0"),
        ("float", "from_number(3)", "3.0"),
        ("int", 'from_bytes(b"a", "big")', "97"),
        ("complex", "from_number(3)", "(3+0j)"),
        ("Decimal", "from_float(0.5)", "Decimal('0.5')"),
        ("Decimal", "from_number(2)", "Decimal('2')"),
    ],
)
def test_a_builtins_constructor_runs_the_init_of_a_subclass(
    base: str, send: str, handed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
class Own({base}):
    def __init__(self, value):
        self.handed = value.repr()

made = Own.{send}
(made.class_().name(), made.handed).repr().print()
made.repr().print()
"""
    name, _shown = _printed(source, capsys).splitlines()
    assert name == repr(("Own", handed))


def test_a_bytearray_made_from_hex_runs_its_own_init(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Buffer(bytearray):
    def __init__(self, data):
        super().__init__(data)
        self.size = data.len()

made = Buffer.fromhex("6162")
(made.size, made.len()).repr().print()
"""
    assert _printed(source, capsys) == "(2, 2)\n"


def test_a_fraction_made_from_a_number_runs_no_init(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Ratio(Fraction):
    def __init__(self, top, bottom, unit):
        self.unit = unit

made = Ratio.from_float(0.5)
(made.class_().name(), made + 1, Ratio.from_number(2) + 1).repr().print()
(Ratio.from_decimal(Decimal("1.5")) + 1).print()
"""
    assert _printed(source, capsys) == (
        "('Ratio', Fraction(3, 2), Fraction(3, 1))\n5/2\n"
    )


def test_a_path_the_class_answers_runs_its_own_init(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Root(Path):
    def __init__(self, *parts):
        super().__init__(*parts)
        self.given = parts.len()

(Root.cwd().given, Root.home().given, Root.from_uri("file:///a").given).repr().print()
Root.cwd().print()
"""
    assert _printed(source, capsys) == f"(1, 1, 1)\n{Path.cwd()}\n"


def test_a_zip_member_read_from_a_file_runs_its_own_init(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    (tmp_path / "a.txt").write_text("hello")
    source = f"""
class Member(Zipfile.ZipInfo):
    def __init__(self, filename, date_time):
        super().__init__(filename, date_time)
        self.note = filename

class Bare(Zipfile.ZipInfo):
    def __init__(self, *args):
        self.count = args.len()

made = Member.from_file("{tmp_path}/a.txt", "b.txt")
(made.note, made.file_size, made.external_attr > 0, made.date_time.len()).repr().print()
folder = Member.from_file("{tmp_path}", "d")
(folder.note, folder.is_dir()).repr().print()
bare = Bare.from_file("{tmp_path}/a.txt", "b.txt")
(bare.count, bare.file_size).repr().print()
"""
    assert _printed(source, capsys) == "('b.txt', 5, True, 6)\n('d/', True)\n(2, 5)\n"


def test_a_tar_member_read_from_a_header_runs_its_own_init(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Member(Tarfile.TarInfo):
    def __init__(self, name=""):
        super().__init__(name)
        self.note = "n"

class Bare(Tarfile.TarInfo):
    def __init__(self):
        self.note = "b"

plain = Tarfile.TarInfo("q")
plain.size = 5
plain.uname = "ana"
made = Member.frombuf(plain.tobuf(), "utf-8", "strict")
(made.note, made.name, made.size, made.uname).repr().print()
bare = Bare.frombuf(plain.tobuf(), "utf-8", "strict")
(bare.note, bare.name).repr().print()
"""
    assert _printed(source, capsys) == "('n', 'q', 5, 'ana')\n('b', 'q')\n"


def test_a_day_alone_hands_a_moments_init_three_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Moment(DateTime):
    def __init__(self, year, month, day):
        self.note = (year, month, day)

Moment.fromordinal(5).note.repr().print()
Moment.fromisocalendar(2020, 1, 1).note.repr().print()
"""
    assert _printed(source, capsys) == "(1, 1, 5)\n(2019, 12, 30)\n"
