import zipfile
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.zipfile_ import Zipfile

if TYPE_CHECKING:
    import pathlib

# `PyZipFile` compiles Python modules (ADR 155).
_LEFT_OUT = {"PyZipFile"}


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    with zipfile.ZipFile(tmp_path / "a.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tmp_path / "a.txt", "a.txt")
        z.writestr("b/c.txt", "inner")
        z.mkdir("d")
        z.comment = b"note"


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


def test_zipfile_mirrors_every_name_of_zipfile_s_all() -> None:
    mirrored = {name for name in vars(Zipfile) if is_message(name)}
    assert mirrored == set(zipfile.__all__) - _LEFT_OUT


def test_zipfile_is_named_zipfile(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Zipfile.name().print()", capsys) == "Zipfile\n"


def test_zipfile_has_no_instances() -> None:
    assert (
        "TypeError: Zipfile has no instances — send its functions to the "
        'class, as in Zipfile.ZipFile("a.zip")'
    ) in _refusal("Zipfile()")


def test_zipfile_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Zipfile = 1")


@pytest.mark.parametrize(
    "name", ["ZIP_STORED", "ZIP_DEFLATED", "ZIP_BZIP2", "ZIP_LZMA", "ZIP_ZSTANDARD"]
)
def test_a_constant_is_what_zipfile_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Zipfile.{name}.print()", capsys) == f"{getattr(zipfile, name)}\n"


def test_an_archive_is_read(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Zipfile.is_zipfile("a.zip").print()
Zipfile.is_zipfile(Path("a.txt")).print()
z = Zipfile.ZipFile(Path("a.zip"))
z.namelist().repr().print()
z.read("b/c.txt").print()
z.read(z.getinfo("a.txt")).print()
z.infolist().map(lambda i: i.filename).sorted().repr().print()
With(lambda: z.open("a.txt")).do(lambda f: f.read().print())
z.testzip().print()
z.comment.print()
z.filename.print()
z.close().print()
"""
    assert _printed(source, capsys) == (
        "True\nFalse\n['a.txt', 'b/c.txt', 'd/']\nb'inner'\nb'hello'\n"
        "['a.txt', 'b/c.txt', 'd/']\nb'hello'\nNone\nb'note'\na.zip\nNone\n"
    )


def test_an_archive_open_as_a_file_is_read(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
raw = Path("a.zip").open("rb")
With(lambda: Zipfile.ZipFile(raw)).do(lambda z: z.namelist().len().print())
Zipfile.is_zipfile(raw).print()
raw.close()
"""
    assert _printed(source, capsys) == "3\nTrue\n"


def test_a_member_s_info_is_read(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
i = Zipfile.ZipFile("a.zip").getinfo("a.txt")
i.file_size.print()
(i.compress_type == Zipfile.ZIP_DEFLATED).print()
i.date_time.len().print()
i.is_dir().print()
i.orig_filename.print()
i.CRC.class_name().print()
i.compress_size.class_name().print()
i.comment.print()
i.extra.print()
i.compress_level.print()
[i.create_system, i.create_version, i.extract_version, i.flag_bits, i.volume,
 i.internal_attr, i.external_attr, i.header_offset].map(lambda n: n.class_name()).sorted().at(0).print()
Zipfile.ZipFile("a.zip").getinfo("d/").is_dir().print()
"""
    assert _printed(source, capsys) == (
        "5\nTrue\n6\nFalse\na.txt\nint\nint\nb''\nb''\nNone\nint\nTrue\n"
    )


def test_an_archive_is_written(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
info = Zipfile.ZipInfo("x.txt", (2026, 12, 8, 10, 0, 0))
With(lambda: Zipfile.ZipFile("new.zip", "w", Zipfile.ZIP_DEFLATED, True, 9)).do(lambda z: [
    z.write(Path("a.txt"), "renamed.txt", Zipfile.ZIP_STORED),
    z.writestr(info, b"bytes"),
    z.writestr("s.txt", "text", Zipfile.ZIP_LZMA, None),
    z.mkdir("dir", 0o755),
])
z = Zipfile.ZipFile("new.zip")
z.namelist().repr().print()
z.getinfo("x.txt").date_time.repr().print()
z.read("s.txt").print()
Zipfile.ZipInfo.from_file("a.txt", arcname=Path("b.txt")).filename.print()
Zipfile.ZipInfo().filename.print()
Zipfile.ZipInfo().CRC.print()
With(lambda: Zipfile.ZipFile("new.zip", "a")).do(lambda w: With(lambda: w.open("w.txt", "w")).do(lambda f: f.write(b"streamed")))
Zipfile.ZipFile("new.zip").read("w.txt").print()
"""
    assert _printed(source, capsys) == (
        "['renamed.txt', 'x.txt', 's.txt', 'dir/']\n(2026, 12, 8, 10, 0, 0)\n"
        "b'text'\nb.txt\nNoName\nNone\nb'streamed'\n"
    )


def test_an_archive_is_extracted(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
z = Zipfile.ZipFile("a.zip")
z.extract("a.txt", "out").print()
z.extract(z.getinfo("b/c.txt"), Path("out")).print()
z.extractall(Path("all"), members=["b/c.txt"]).print()
Path("all/b/c.txt").read_text().print()
z.extractall("every")
Glob.glob("every/**/*", recursive=True).sorted().repr().print()
"""
    assert _printed(source, capsys) == (
        "out/a.txt\nout/b/c.txt\nNone\ninner\n"
        "['every/a.txt', 'every/b', 'every/b/c.txt', 'every/d']\n"
    )


def test_a_password_is_bytes(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
z = Zipfile.ZipFile("a.zip")
z.setpassword(b"secret").print()
z.read("a.txt", b"secret").print()
"""
    assert _printed(source, capsys) == "None\nb'hello'\n"


def test_printdir_prints_the_table(capsys: pytest.CaptureFixture[str]) -> None:
    printed = _printed('Zipfile.ZipFile("a.zip").printdir()', capsys)
    assert printed.startswith("File Name")
    assert "b/c.txt" in printed


def test_printdir_writes_to_the_file_it_is_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
out = Io.StringIO()
z = Zipfile.ZipFile("a.zip")
z.printdir(out)
z.printdir(file=out)
out.getvalue().count("b/c.txt").print()
Try(lambda: z.printdir(5)).except_(TypeError, lambda e: e.print()).run()
"""
    assert _printed(source, capsys) == (
        "2\nTypeError: #printdir's file must be a file opened as text or none, "
        "got an int\n"
    )


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        ("Zipfile.BadZipFile", 'Zipfile.ZipFile("a.txt")', "File is not a zip file"),
        ("Zipfile.error", 'Zipfile.ZipFile("a.txt")', "File is not a zip file"),
        (
            "KeyError",
            'Zipfile.ZipFile("a.zip").read("nope")',
            "There is no item named 'nope' in the archive",
        ),
        (
            "FileNotFoundError",
            'Zipfile.ZipFile("nope.zip")',
            "No such file or directory: 'nope.zip'",
        ),
        (
            "ValueError",
            'Zipfile.ZipFile("a.zip", "q")',
            "ZipFile requires mode 'r', 'w', 'x', or 'a'",
        ),
        (
            "ValueError",
            'Zipfile.ZipFile("a.zip").open("a.txt", "a")',
            '#open\'s mode must be "r" or "w", got \'a\'',
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_the_exceptions_are_named(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Zipfile.BadZipfile.name().print()
Zipfile.LargeZipFile.is_subclass(Exception).print()
"""
    assert _printed(source, capsys) == "BadZipFile\nTrue\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Zipfile.ZipFile(5)", "#ZipFile expects a str, a path or a file, got an int"),
        ('Zipfile.ZipFile("a.zip", 5)', "#ZipFile's mode must be a str, got an int"),
        (
            'Zipfile.ZipFile("a.zip", "r", "8")',
            "#ZipFile's compression must be an int, got a str",
        ),
        (
            'Zipfile.ZipFile("a.zip", "r", 0, "yes")',
            "#ZipFile's allowZip64 must be a bool, got a str",
        ),
        (
            "Zipfile.is_zipfile(None)",
            "#is_zipfile expects a str, a path or a file, got a NoneType",
        ),
        (
            'Zipfile.ZipFile("a.zip").read(5)',
            "#read expects a member's name or a ZipInfo, got an int",
        ),
        (
            'Zipfile.ZipFile("a.zip").read("a.txt", "pw")',
            "#read expects bytes, got a str",
        ),
        (
            'Zipfile.ZipFile("a.zip").getinfo(5)',
            "#getinfo's name must be a str, got an int",
        ),
        (
            'Zipfile.ZipFile("a.zip").extract("a.txt", 5)',
            "#extract's path must be a str or a path, got an int",
        ),
        (
            'Zipfile.ZipFile("a.zip").extractall(members=5)',
            "#extractall expects a collection, got an int",
        ),
        (
            'Zipfile.ZipFile("n.zip", "w").write(5)',
            "#write's filename must be a str or a path, got an int",
        ),
        (
            'Zipfile.ZipFile("n.zip", "w").writestr("a", 5)',
            "#writestr's data must be a str or bytes, got an int",
        ),
        (
            'Zipfile.ZipFile("n.zip", "w").mkdir("d", "7")',
            "#mkdir's mode must be an int, got a str",
        ),
        ("Zipfile.ZipInfo(5)", "#ZipInfo's filename must be a str, got an int"),
        (
            'Zipfile.ZipInfo("a", ["x"])',
            "#ZipInfo's date_time must be an int, got a str",
        ),
        (
            "Zipfile.ZipInfo.from_file(5)",
            "#from_file's filename must be a str or a path, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)


def test_a_record_s_fields_are_assigned(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
info = Zipfile.ZipInfo("x.txt")
info.date_time = (2026, 12, 8, 10, 0, 0)
info.compress_type = Zipfile.ZIP_DEFLATED
info.comment = b"about x"
info.external_attr = 0o644 << 16
With(lambda: Zipfile.ZipFile("n.zip", "w")).do(lambda z: [z.writestr(info, "data"), z.setpassword(b"x")])
z = Zipfile.ZipFile("n.zip", "a")
z.comment = b"archive note"
z.close()
got = Zipfile.ZipFile("n.zip").getinfo("x.txt")
got.date_time.repr().print()
(got.compress_type == Zipfile.ZIP_DEFLATED).print()
got.comment.print()
Zipfile.ZipFile("n.zip").comment.print()
"""
    assert _printed(source, capsys) == (
        "(2026, 12, 8, 10, 0, 0)\nTrue\nb'about x'\nb'archive note'\n"
    )


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ('i.compress_type = "8"', "#ZipInfo's compress_type must be an int, got a str"),
        ("i.filename = 5", "#ZipInfo's filename must be a str, got an int"),
        ('i.comment = "c"', "#ZipInfo's comment expects bytes, got a str"),
        ('i.date_time = ["x"]', "#ZipInfo's date_time must be an int, got a str"),
    ],
)
def test_a_field_of_the_wrong_kind_is_refused(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(f'i = Zipfile.ZipInfo("a")\n{send}')


# --- the paths of an archive ---


@pytest.mark.parametrize(
    "send", ["name", "stem", "suffix", "suffixes", "filename", "parent"]
)
def test_the_root_of_an_archive_with_no_name_has_none(send: str) -> None:
    root = 'Zipfile.Path(Zipfile.ZipFile(Io.BytesIO(), "w"))'
    assert _refusal(f"{root}.{send}").startswith(
        "TypeError: an archive opened from a file with no name has no path of its own"
    )


def test_a_path_in_an_archive_with_no_name_is_still_written(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
z = Zipfile.ZipFile(Io.BytesIO(), "w")
z.writestr("d/a.txt", "x")
root = Zipfile.Path(z)
root.print()
(root / "d" / "a.txt").print()
(root / "d" / "a.txt").relative_to(root / "d/").print()
"""
    assert _printed(source, capsys) == ":zipfile:\n:zipfile:/d/a.txt\na.txt\n"


def test_a_path_writes_to_the_archive_it_was_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
z = Zipfile.ZipFile("n.zip", "w")
p = Zipfile.Path(z) / "x.txt"
With(lambda: p.open("w", encoding="utf-8")).do(lambda f: f.write("é\\n"))
With(lambda: (p.parent / "y").open("bw")).do(lambda f: f.write(b"1"))
p.root.is_identical(z).print()
z.close()
q = Zipfile.Path("n.zip", at="x.txt")
q.read_text("utf-8", newline="").repr().print()
q.root.namelist().print()
q.exists().print()
"""
    assert _printed(source, capsys) == "True\n'é\\n'\nx.txt y\nTrue\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Zipfile.Path(5)", "#Path expects a str, a path or a file, got an int"),
        ('Zipfile.Path("a.zip") / 5', "#joinpath's other must be a str or a path"),
        ('Zipfile.Path("a.zip").glob(5)', "#glob's pattern must be a str, got an int"),
        (
            'Zipfile.Path("a.zip").relative_to("a")',
            "#relative_to's other must be a Zipfile.Path, got a str",
        ),
        ('Zipfile.Path("a.zip", "a.txt").open("x")', "#open's mode must be"),
    ],
)
def test_a_path_refuses_a_wrong_argument(send: str, message: str) -> None:
    assert message in _refusal(send)
