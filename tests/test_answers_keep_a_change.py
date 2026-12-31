"""A list or a dict an object answers is the one it holds (ADR 338).

`args.files.append("c")` changes the arguments, in Python and in POOP. Each
object here is made by both languages, and every collection Python answers as
one and the same has to be one and the same in POOP too, and to keep a change.
"""

from typing import TYPE_CHECKING, Any

import pytest

from poop.interpreter import Interpreter
from tests._twins import in_poop, in_python
from tests.test_overrides_reach import _files

if TYPE_CHECKING:
    from collections.abc import Iterator

__all__ = ["_files"]

_MADE = [
    'Argparse.ArgumentParser(prog="p")',
    'Argparse.ArgumentParser(prog="p").add_argument("-a", choices=["x"], default=["d"])',
    'Argparse.Namespace(files=["a"], seen={"a": 1})',
    'Configparser.ConfigParser(defaults={"a": "1"})',
    'Csv.DictReader(["a,b", "1,2"], fieldnames=["a", "b"])',
    'Csv.DictWriter(Io.StringIO(), ["a"])',
    'Difflib.SequenceMatcher(None, "ab", "ab")',
    "ElementTree.fromstring(\"<a x='1'><b/></a>\")",
    'Email.message_from_string("Content-Type: text/plain")',
    'ExceptionGroup("g", [ValueError(1)])',
    'Filecmp.dircmp(".", ".")',
    "Functools.partial(dict, a=1)",
    'Http.cookies.SimpleCookie("a=1")',
    'Logging.LogRecord("a", 1, "b", 2, "m", ({"k": 1},), None)',
    'Logging.LoggerAdapter(Logging.getLogger("kept"), {"a": 1})',
    'Logging.getLogger("kept")',
    "Logging.StreamHandler()",
    "Logging.handlers.BufferingHandler(2)",
    'Logging.handlers.SMTPHandler("localhost", "a@x.org", ["b@x.org"], "hi")',
    "Mailbox.MaildirMessage()",
    'Netrc.netrc("netrc")',
    'Subprocess.CalledProcessError(1, ["a"])',
    'Subprocess.CompletedProcess(["a"], 0)',
    'Subprocess.TimeoutExpired(["a"], 1)',
    'Tarfile.TarFile("a.tar", "w")',
    'Tarfile.TarInfo("a")',
    'Threading.Thread(target=lambda: 1, args=[1], kwargs={"a": 1})',
    'Urllib.request.Request("http://a", headers={"A": "b"})',
    "Smtplib.SMTP()",
    "Sys",
]


_CHANGE = {"list": "append('zz')", "dict": "at_put('zz', 1)", "set": "add('zz')"}

# What a collection takes where it does not take a `str`.
_ADDED = {
    "buffer": "append(Logging.makeLogRecord({}))",
    "filters": "append(Logging.Filter('zz'))",
    "handlers": "append(Logging.NullHandler())",
}


def _kept(made: object) -> Iterator[str]:
    """The attributes of `made` that Python answers one and the same collection for."""
    for name in dir(made):
        if name.startswith("_"):
            continue
        try:
            first, again = getattr(made, name), getattr(made, name)
        except Exception:  # noqa: BLE001, S112 — one that is not set yet
            continue
        if first is again and isinstance(first, (list, dict, set)):
            yield name


def _keeps(making: str, name: str) -> tuple[bool, bool] | None:
    """Whether POOP's answer is the same object twice, and keeps what is added.

    `None` where the mirror has no such attribute.
    """
    namespace = in_poop(f"made = {making}")
    run = Interpreter().run_source_repl
    try:
        run(f"first = made.{name}\nagain = made.{name}", namespace)
    except Exception:  # noqa: BLE001 — a name POOP does not mirror
        return None
    first: Any = namespace["first"]
    change = _ADDED.get(name) or _CHANGE[type(first).__name__]
    run(f"had = first.len()\nfirst.{change}\nhas = made.{name}.len()", namespace)
    return first is namespace["again"], bool(namespace["has"] > namespace["had"])


@pytest.mark.usefixtures("_files")
def test_a_collection_an_object_answers_keeps_a_change(tmp_path: Any) -> None:
    (tmp_path / "netrc").write_text(
        "machine h login l password p\nmacdef m\necho hi\n\n", encoding="utf-8"
    )
    (tmp_path / "netrc").chmod(0o600)
    found = {
        (making, name): kept
        for making in _MADE
        for name in _kept(in_python(f"made = {making}")["made"])
        if (kept := _keeps(making, name)) is not None
    }
    assert {at: kept for at, kept in found.items() if kept != (True, True)} == {}
    # So a change to how an object is made does not empty the sweep unseen.
    assert len(found) > 30


# A message, not an attribute, that answers a collection the object holds.
_SENT = [
    ('m = Email.message_from_string("Content-Type: multipart/mixed; boundary=X'
     '\\n\\n--X\\n\\nhi\\n--X--\\n")', "m.get_payload()", 'append("zz")'),
    ("m = Configparser.ConfigParser()", "m.defaults()", 'setdefault("zz", "1")'),
    ("m = Gettext.NullTranslations()", "m.info()", 'setdefault("zz", "1")'),
]  # fmt: skip


@pytest.mark.parametrize(("making", "answer", "change"), _SENT)
def test_a_collection_a_message_answers_keeps_a_change(
    making: str, answer: str, change: str
) -> None:
    source = f"{making}\n{answer}.{change}\nheld = {answer}"
    expected, held = in_python(source)["held"], in_poop(source)["held"]
    assert list(map(str, held))[-1:] == list(map(str, expected))[-1:] == ["zz"]
