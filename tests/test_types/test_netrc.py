import netrc
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types.netrc_ import Netrc

if TYPE_CHECKING:
    import pathlib

_CREDS = (
    "machine example.com\n"
    "\tlogin ana\n"
    "\taccount ops\n"
    "\tpassword s3cret\n"
    "default login anonymous password me@\n"
    "macdef init\n"
    "cd /pub\n"
    "binary\n"
    "\n"
)


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "creds").write_text(_CREDS, encoding="utf-8")
    (tmp_path / "bad").write_text("machine a\n  login b\n  oops c\n", encoding="utf-8")


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_netrc_mirrors_every_name_of_netrc_s_all() -> None:
    mirrored = {name for name in vars(Netrc) if not name.startswith("_")}
    assert mirrored == set(netrc.__all__)


def test_netrc_is_named_netrc(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Netrc.name().print()", capsys) == "Netrc\n"


def test_netrc_has_no_instances() -> None:
    assert (
        "TypeError: Netrc has no instances — send its functions to the class, "
        'as in Netrc.netrc().authenticators("example.com")'
    ) in _refusal("Netrc()")


def test_netrc_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Netrc = 1")


def test_a_file_is_read_as_python_reads_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
n = Netrc.netrc("creds")
n.class_name().print()
login, account, password = n.authenticators("example.com")
[login, account, password].print()
n.authenticators("elsewhere").print()
n.hosts.print()
n.macros.print()
Netrc.netrc(Path("creds")).hosts.len().print()
"""
    assert _printed(source, capsys) == (
        "netrc\n"
        "ana ops s3cret\n"
        "anonymous  me@\n"
        "{'example.com': ('ana', 'ops', 's3cret'), "
        "'default': ('anonymous', '', 'me@')}\n"
        "{'init': ['cd /pub\\n', 'binary\\n']}\n"
        "2\n"
    )


def test_it_prints_as_a_netrc_file(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed('Netrc.netrc("creds").print()', capsys) == (
        repr(netrc.netrc("creds")) + "\n"
    )


def test_authenticators_reads_hosts_as_it_stands(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
n = Netrc.netrc("creds")
n.hosts.at_put("x.org", ("u", "", "p"))
n.authenticators("x.org").at(2).print()
n.hosts.pop("default")
n.authenticators("elsewhere").print()
n.hosts = {}
n.authenticators("example.com").print()
n.macros = {"m": ["a\\n"]}
n.print()
"""
    assert _printed(source, capsys) == "p\nNone\nNone\nmacdef m\na\n\n\n"


def test_the_default_file_is_the_home_s_netrc(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    (home / ".netrc").write_text(_CREDS, encoding="utf-8")
    (home / ".netrc").chmod(0o600)
    monkeypatch.setenv("HOME", str(home))
    source = 'Netrc.netrc().authenticators("example.com").at(0).print()'
    assert _printed(source, capsys) == "ana\n"


def test_a_parse_error_is_caught_with_its_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Netrc.netrc("bad")).except_(
    Netrc.NetrcParseError,
    lambda e: [
        e.message().print(),
        e.msg.print(),
        e.filename.print(),
        e.lineno.print(),
        e.kind().print(),
    ],
).run()
Try(lambda: Netrc.netrc("bad")).except_(Exception, lambda e: "caught".print()).run()
"""
    assert _printed(source, capsys) == (
        "bad follower token 'oops' (bad, line 3)\n"
        "bad follower token 'oops'\n"
        "bad\n"
        "3\n"
        "NetrcParseError\n"
        "caught\n"
    )


def test_a_missing_file_is_file_not_found() -> None:
    assert "FileNotFoundError: No such file or directory: 'nope'" in _refusal(
        'Netrc.netrc("nope")'
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Netrc.netrc(5)", "#netrc expects a str or a path, got an int"),
        (
            'Netrc.netrc("creds").authenticators(5)',
            "#authenticators's host must be a str, got an int",
        ),
        (
            'n = Netrc.netrc("creds")\nn.hosts = 5',
            "netrc's hosts must be a dict, got an int",
        ),
        (
            'n = Netrc.netrc("creds")\nn.macros = []',
            "netrc's macros must be a dict, got a list",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)
