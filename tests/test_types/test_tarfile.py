import tarfile
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.tarfile_ import Tarfile

if TYPE_CHECKING:
    import pathlib


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "site" / "css").mkdir(parents=True)
    (tmp_path / "site" / "css" / "a.css").write_text("body {}", encoding="utf-8")
    (tmp_path / "site" / "index.html").write_text("<p>hi</p>", encoding="utf-8")
    (tmp_path / "h.txt").write_bytes(b"hello")
    with tarfile.open(tmp_path / "site.tar.gz", "w:gz") as t:
        t.add(tmp_path / "site", "site")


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


def test_tarfile_mirrors_every_name_of_tarfile_s_all() -> None:
    mirrored = {name for name in vars(Tarfile) if is_message(name)}
    # Documented with `TarInfo.type`, and not in `__all__`, unlike the types of
    # the headers `tarfile` reads itself.
    types = {n for n in vars(tarfile) if n.endswith("TYPE") and "X" not in n[-7:]}
    assert mirrored == {
        *tarfile.__all__,
        *types,
        "GNUTYPE_LONGNAME",
        "GNUTYPE_LONGLINK",
        "GNUTYPE_SPARSE",
    }


def test_tarfile_is_named_tarfile(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Tarfile.name().print()", capsys) == "Tarfile\n"


def test_tarfile_has_no_instances() -> None:
    assert (
        "TypeError: Tarfile has no instances — send its functions to the "
        'class, as in Tarfile.open("a.tar.gz")'
    ) in _refusal("Tarfile()")


def test_tarfile_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Tarfile = 1")


@pytest.mark.parametrize(
    "name", ["ENCODING", "USTAR_FORMAT", "GNU_FORMAT", "PAX_FORMAT", "DEFAULT_FORMAT"]
)
def test_a_constant_is_what_tarfile_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Tarfile.{name}.print()", capsys) == f"{getattr(tarfile, name)}\n"


def test_an_archive_is_read(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Tarfile.is_tarfile("site.tar.gz").print()
Tarfile.is_tarfile(Path("h.txt")).print()
t = Tarfile.open(Path("site.tar.gz"))
t.getnames().sorted().repr().print()
t.getmembers().len().print()
m = t.getmember("site/index.html")
m.size.print()
[m.isfile(), m.isreg(), m.isdir(), m.issym(), m.islnk(), m.ischr(), m.isblk(), m.isfifo(), m.isdev(), m.issparse()].repr().print()
m.type.print()
m.path.print()
m.mode.class_name().print()
With(lambda: t.extractfile("site/index.html")).do(lambda f: f.read().print())
t.extractfile("site/css").print()
t.name.endswith("site.tar.gz").print()
t.close().print()
"""
    assert _printed(source, capsys) == (
        "True\nFalse\n['site', 'site/css', 'site/css/a.css', 'site/index.html']\n4\n9\n"
        "[True, True, False, False, False, False, False, False, False, False]\n"
        "b'0'\nsite/index.html\nint\nb'<p>hi</p>'\nNone\nTrue\nNone\n"
    )


def test_members_are_walked_one_by_one(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
t = Tarfile.TarFile.open("site.tar.gz")
t.next().name.print()
t.list(False)
"""
    printed = _printed(source, capsys)
    assert printed.startswith("site\n")
    assert "site/index.html" in printed


def test_an_archive_is_extracted(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
t = Tarfile.open("site.tar.gz")
t.extractall("out", filter="data").print()
Path("out/site/index.html").read_text().print()
t.extract("site/css/a.css", Path("one"), filter=Tarfile.data_filter).print()
Path("one/site/css/a.css").exists().print()
t.extractall(Path("some"), members=[t.getmember("site/index.html")], filter="tar")
Glob.glob("some/**/*", recursive=True).repr().print()
t.extractall("renamed", filter=lambda m, path: m.name.endswith(".css").if_true_if_false(lambda: None, lambda: m.replace(name=m.name.replace("site", "www"))))
Glob.glob("renamed/**/*", recursive=True).sorted().repr().print()
"""
    assert _printed(source, capsys) == (
        "None\n<p>hi</p>\nNone\nTrue\n['some/site', 'some/site/index.html']\n"
        "['renamed/www', 'renamed/www/css', 'renamed/www/index.html']\n"
    )


def test_an_archive_is_written(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
With(lambda: Tarfile.open("new.tar.xz", "w:xz", preset=1)).do(lambda t: t.add("site", "www", filter=lambda info: info.name.endswith(".css").if_true_if_false(lambda: None, lambda: info)))
Tarfile.open("new.tar.xz").getnames().sorted().repr().print()
info = Tarfile.TarInfo("hello.txt")
info.size = 5
info.mtime = 0
info.uname = "poop"
With(lambda: Tarfile.TarFile("plain.tar", "w", format=Tarfile.PAX_FORMAT)).do(lambda w: [
    With(lambda: Path("h.txt").open("rb")).do(lambda f: w.addfile(info, f)),
    With(lambda: Path("h.txt").open("rb")).do(lambda f: w.addfile(w.gettarinfo("h.txt", "again.txt"), f)),
])
got = Tarfile.open("plain.tar").getmember("hello.txt")
got.size.print()
got.uname.print()
got.mtime.print()
Tarfile.open("plain.tar").getnames().repr().print()
"""
    assert _printed(source, capsys) == (
        "['www', 'www/css', 'www/index.html']\n5\npoop\n0\n['hello.txt', 'again.txt']\n"
    )


def test_a_member_is_read_and_extracted_by_its_tar_info(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
t = Tarfile.open("site.tar.gz")
m = t.getmember("site/index.html")
With(lambda: t.extractfile(m)).do(lambda f: f.read().print())
t.extract(m, "out", filter="data").print()
Path("out/site/index.html").read_text().print()
"""
    assert _printed(source, capsys) == "b'<p>hi</p>'\nNone\n<p>hi</p>\n"


def test_gettarinfo_describes_an_open_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
With(lambda: Tarfile.open("f.tar", "w")).do(lambda w: With(lambda: Path("h.txt").open("rb")).do(lambda f: w.addfile(w.gettarinfo(arcname="from_file.txt", fileobj=f), f)))
t = Tarfile.open("f.tar")
t.getmember("from_file.txt").size.print()
With(lambda: t.extractfile("from_file.txt")).do(lambda f: f.read().print())
"""
    assert _printed(source, capsys) == "5\nb'hello'\n"


def test_a_record_is_built_and_changed(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
info = Tarfile.TarInfo("a.txt")
info.print()
info.replace(name="b.txt", mode=0o600).name.print()
info.name.print()
info.get_info().at("name").print()
info.tobuf().len().print()
info.pax_headers.print()
[info.uid, info.gid, info.chksum, info.devmajor, info.devminor, info.offset, info.offset_data].map(lambda n: n.class_name()).sorted().at(0).print()
[info.linkname, info.linkpath, info.gname].map(lambda s: s.class_name()).sorted().at(0).print()
Tarfile.TarInfo().name.print()
"""
    assert _printed(source, capsys) == (
        "<TarInfo 'a.txt'>\nb.txt\na.txt\na.txt\n512\n{}\nint\nstr\n\n"
    )


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Tarfile.fully_trusted_filter(Tarfile.TarInfo("/abs"), ".").name', "/abs"),
        ('Tarfile.tar_filter(Tarfile.TarInfo("/abs"), ".").name', "abs"),
        ('Tarfile.data_filter(Tarfile.TarInfo("/abs"), Path(".")).name', "abs"),
    ],
)
def test_a_filter_answers_what_tarfile_s_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        (
            "FileNotFoundError",
            'Tarfile.open("nope.tar")',
            "No such file or directory: 'nope.tar'",
        ),
        (
            "KeyError",
            'Tarfile.open("site.tar.gz").getmember("nope")',
            "filename 'nope' not found",
        ),
        (
            "Tarfile.CompressionError",
            'Tarfile.open("x.tar", "w:nope")',
            "unknown compression type 'nope'",
        ),
        (
            "Tarfile.TarError",
            'Tarfile.open("x.tar", "w:nope")',
            "unknown compression type 'nope'",
        ),
        (
            "Tarfile.OutsideDestinationError",
            'Tarfile.data_filter(Tarfile.TarInfo("../up"), "/tmp/x")',
            "'../up' would be extracted to '/tmp/up', which is outside the destination",
        ),
        ("ValueError", 'Tarfile.open("x.tar", "q")', "undiscernible mode"),
        (
            "ValueError",
            'Tarfile.TarFile("x.tar", "w:gz")',
            "#TarFile's mode must be 'r', 'a', 'w' or 'x' — a compressed archive "
            "is opened by Tarfile.open, got 'w:gz'",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_a_file_that_is_not_an_archive_is_a_read_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught("Tarfile.ReadError", 'Tarfile.open("h.txt")', capsys).startswith(
        "file could not be opened successfully"
    )


def test_the_exceptions_descend_as_in_python(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
[Tarfile.ReadError, Tarfile.CompressionError, Tarfile.StreamError, Tarfile.ExtractError,
 Tarfile.HeaderError, Tarfile.FilterError].map(lambda c: c.is_subclass(Tarfile.TarError)).set().print()
[Tarfile.AbsoluteLinkError, Tarfile.OutsideDestinationError, Tarfile.SpecialFileError,
 Tarfile.AbsolutePathError, Tarfile.LinkOutsideDestinationError, Tarfile.LinkFallbackError
].map(lambda c: c.is_subclass(Tarfile.FilterError)).set().print()
"""
    assert (
        _printed(source.replace(".set()", ".sorted().at(0)"), capsys) == "True\nTrue\n"
    )


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ("Tarfile.open()", "#open expects a name or a fileobj, got neither"),
        ("Tarfile.open(5)", "#open's name must be a str or a path, got an int"),
        ('Tarfile.open("a", 5)', "#open's mode must be a str, got an int"),
        (
            'Tarfile.open("a", "r", 5)',
            "#open expects a str, a path or a file, got an int",
        ),
        ('Tarfile.open("a", encoding=5)', "#open's encoding must be a str, got an int"),
        (
            'Tarfile.open("a", dereference="yes")',
            "#open's dereference must be a bool, got a str",
        ),
        (
            'Tarfile.open("a", "w:gz", compresslevel="9")',
            "#open's compresslevel must be an int, got a str",
        ),
        (
            "Tarfile.is_tarfile(None)",
            "#is_tarfile expects a str, a path or a file, got a NoneType",
        ),
        (
            'Tarfile.open("site.tar.gz").getmember(5)',
            "#getmember's name must be a str, got an int",
        ),
        (
            'Tarfile.open("site.tar.gz").extractfile(5)',
            "#extractfile expects a member's name or a TarInfo, got an int",
        ),
        (
            'Tarfile.open("site.tar.gz").extractall(members=["x"])',
            "#extractall's members must be a TarInfo, got a str",
        ),
        (
            'Tarfile.open("site.tar.gz").extractall("o", filter=5)',
            "#extractall expects a filter's name or a block over a TarInfo and a path, got an int",
        ),
        (
            'Tarfile.open("site.tar.gz").extract("x", 5)',
            "#extract's path must be a str or a path, got an int",
        ),
        (
            'Tarfile.open("site.tar.gz").list("yes")',
            "#list's verbose must be a bool, got a str",
        ),
        (
            'Tarfile.open("n.tar", "w").add(5)',
            "#add's name must be a str or a path, got an int",
        ),
        (
            'Tarfile.open("n.tar", "w").add("h.txt", filter=5)',
            "#add expects a block over a TarInfo, got an int",
        ),
        (
            'Tarfile.open("n.tar", "w").add("h.txt", filter=lambda i: 5)',
            "#add's filter must be a TarInfo, got an int",
        ),
        (
            'Tarfile.open("n.tar", "w").addfile("x")',
            "#addfile's tarinfo must be a TarInfo, got a str",
        ),
        (
            'Tarfile.open("n.tar", "w").addfile(Tarfile.TarInfo("a"), "x")',
            "#addfile's fileobj must be a file, got a str",
        ),
        (
            'Tarfile.open("n.tar", "w").gettarinfo(fileobj=5)',
            "#gettarinfo's fileobj must be a file, got an int",
        ),
        ("Tarfile.TarInfo(5)", "#TarInfo's name must be a str, got an int"),
        (
            'Tarfile.TarInfo("a").replace(nope=1)',
            "#replace has no field 'nope' to change on a TarInfo",
        ),
        (
            'Tarfile.TarInfo("a").tobuf("1")',
            "#tobuf's format must be an int, got a str",
        ),
        (
            'Tarfile.data_filter("a", ".")',
            "#data_filter's member must be a TarInfo, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ('i.size = "5"', "#TarInfo's size must be an int, got a str"),
        ("i.name = 5", "#TarInfo's name must be a str, got an int"),
        ('i.type = "0"', "#TarInfo's type expects bytes, got a str"),
        ('i.mtime = "now"', "#TarInfo's mtime expects a real number, got a str"),
    ],
)
def test_a_field_of_the_wrong_kind_is_refused(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(f'i = Tarfile.TarInfo("a")\n{send}')


def _archive(tmp_path: pathlib.Path) -> str:
    (tmp_path / "a.txt").write_text("a")
    return f"""
t = Tarfile.open({str(tmp_path / "a.tar")!r}, "w")
t.add({str(tmp_path / "a.txt")!r}, "a.txt")
t.close()
out = Path({str(tmp_path / "out")!r})
"""


def test_an_archive_s_own_filter_and_headers_are_read_and_assigned(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = """
t = Tarfile.open(t.name)
t.pax_headers = {"comment": "hey"}
t.pax_headers.print()
t.extraction_filter.print()
renamed = lambda info, path: info.replace(name="b.txt")
t.extraction_filter = renamed
t.extraction_filter.is_identical(renamed).print()
t.extractall(out)
out.joinpath("b.txt").exists().print()
"""
    printed = _printed(_archive(tmp_path) + source, capsys)
    assert printed == "{'comment': 'hey'}\nNone\nTrue\nTrue\n"


def test_a_program_s_class_writes_the_filter_and_computes_a_setting(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = """
class Careful(Tarfile.TarFile):
    @property
    def errorlevel(self):
        return 2

    def extraction_filter(self, info, path):
        (info.name, self.errorlevel).print()
        return info


t = Careful.open(t.name)
t.extractall(out)
out.joinpath("a.txt").exists().print()
"""
    assert _printed(_archive(tmp_path) + source, capsys) == "a.txt 2\nTrue\n"


def test_a_filter_error_holds_the_member_it_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'info = Tarfile.TarInfo("../a")\n'
        'Try(lambda: Tarfile.data_filter(info, "/tmp")).except_(\n'
        "    Tarfile.FilterError, lambda e: e.tarinfo.name.print()\n"
        ").run()\n"
        'Tarfile.FilterError("a").tarinfo.print()\n'
    )
    assert _printed(source, capsys) == "../a\nNone\n"
