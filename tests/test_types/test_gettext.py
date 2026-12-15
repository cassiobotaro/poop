import gettext
import struct
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.gettext_ import Gettext

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterator

# `install` binds `_` into Python's builtins (ADR 166).
_LEFT_OUT = {"install"}

_HEADER = (
    "Content-Type: text/plain; charset=UTF-8\n"
    "Plural-Forms: nplurals=2; plural=(n != 1);\n"
)
_MESSAGES = {
    "": _HEADER,
    "Hello": "Olá",
    "file\x00files": "arquivo\x00arquivos",
    "menu\x04Open": "Abrir",
    "menu\x04item\x00items": "item do menu\x00itens do menu",
}


def _mo(messages: dict[str, str]) -> bytes:
    """A `.mo` catalog, in the layout GNU `msgfmt` writes."""
    keys = sorted(messages)
    ids = [k.encode() for k in keys]
    strs = [messages[k].encode() for k in keys]
    start = 28 + 16 * len(keys)
    table: list[int] = []
    at = start
    for data in ids:
        table += [len(data), at]
        at += len(data) + 1
    for data in strs:
        table += [len(data), at]
        at += len(data) + 1
    header = struct.pack("<7I", 0x950412DE, 0, len(keys), 28, 28 + 8 * len(keys), 0, 0)
    body = b"".join(data + b"\0" for data in ids + strs)
    return header + struct.pack(f"<{len(table)}I", *table) + body


@pytest.fixture(autouse=True)
def _in(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "locale" / "pt_BR" / "LC_MESSAGES"
    folder.mkdir(parents=True)
    (folder / "app.mo").write_bytes(_mo(_MESSAGES))
    (tmp_path / "bad.mo").write_bytes(b"not a catalog at all")
    domain = gettext.textdomain()
    yield
    gettext.textdomain(domain)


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


def test_gettext_mirrors_every_name_of_gettext_s_all_but_install() -> None:
    mirrored = {name for name in vars(Gettext) if is_message(name)}
    assert mirrored == set(gettext.__all__) - _LEFT_OUT


def test_gettext_is_named_gettext(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Gettext.name().print()", capsys) == "Gettext\n"


def test_gettext_has_no_instances() -> None:
    assert (
        "TypeError: Gettext has no instances — send its functions to the "
        'class, as in Gettext.translation("app", "locale")'
    ) in _refusal("Gettext()")


def test_gettext_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Gettext = 1")


def test_a_catalog_translates(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
t = Gettext.translation("app", "locale", ["pt_BR"])
t.class_name().print()
t.gettext("Hello").print()
t.gettext("Missing").print()
t.ngettext("file", "files", 1).print()
t.ngettext("file", "files", 2).print()
t.pgettext("menu", "Open").print()
t.npgettext("menu", "item", "items", 3).print()
t.charset().print()
t.info().at("plural-forms").print()
t.print()
Gettext.Catalog("app", Path("locale"), ("pt_BR",)).gettext("Hello").print()
"""
    assert _printed(source, capsys) == (
        "GNUTranslations\nOlá\nMissing\narquivo\narquivos\nAbrir\n"
        "itens do menu\nUTF-8\nnplurals=2; plural=(n != 1);\n<GNUTranslations>\n"
        "Olá\n"
    )


def test_a_catalog_is_read_from_a_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
t = With(lambda: Path("locale/pt_BR/LC_MESSAGES/app.mo").open("rb")).do(lambda f: Gettext.GNUTranslations(f))
t.gettext("Hello").print()
n = Gettext.NullTranslations()
n.gettext("Hello").print()
n.ngettext("file", "files", 2).print()
n.pgettext("menu", "Open").print()
n.npgettext("menu", "item", "items", 1).print()
n.charset().print()
n.info().len().print()
n.add_fallback(t).print()
n.gettext("Hello").print()
Gettext.NullTranslations(Io.BytesIO(b"")).class_name().print()
"""
    assert _printed(source, capsys) == (
        "Olá\nHello\nfiles\nOpen\nitem\nNone\n0\nNone\nOlá\nNullTranslations\n"
    )


def test_a_missing_catalog_falls_back_or_fails(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Gettext.translation("app", "locale", ["fr"], True).class_name().print()
Gettext.find("app", "locale", ["pt_BR"]).endswith("app.mo").print()
Gettext.find("app", "locale", ["fr"]).print()
Gettext.find("app", "locale", ["pt_BR", "fr"], True).len().print()
"""
    assert _printed(source, capsys) == "NullTranslations\nTrue\nNone\n1\n"
    assert _caught(
        "FileNotFoundError", 'Gettext.translation("app", "locale", ["fr"])', capsys
    ) == ("No translation file found for domain: 'app'\n")
    assert _caught(
        "OSError",
        'With(lambda: Path("bad.mo").open("rb")).do(lambda f: Gettext.GNUTranslations(f))',
        capsys,
    ) == ("Bad magic number: 'bad.mo'\n")


def test_the_global_domain_translates(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LANGUAGE", "pt_BR")
    source = """
Gettext.bindtextdomain("app", "locale").endswith("locale").print()
Gettext.textdomain("app").print()
Gettext.textdomain().print()
Gettext.gettext("Hello").print()
Gettext.dgettext("app", "Hello").print()
Gettext.ngettext("file", "files", 2).print()
Gettext.dngettext("app", "file", "files", 1).print()
Gettext.pgettext("menu", "Open").print()
Gettext.dpgettext("app", "menu", "Open").print()
Gettext.npgettext("menu", "item", "items", 2).print()
Gettext.dnpgettext("app", "menu", "item", "items", 1).print()
Gettext.bindtextdomain("app").endswith("locale").print()
"""
    assert _printed(source, capsys) == (
        "True\napp\napp\nOlá\nOlá\narquivos\narquivo\nAbrir\nAbrir\n"
        "itens do menu\nitem do menu\nTrue\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Gettext.translation(5)", "#translation's domain must be a str, got an int"),
        (
            'Gettext.translation("a", 5)',
            "#translation expects a str or a path, got an int",
        ),
        (
            'Gettext.translation("a", None, 5)',
            "#translation expects a collection, got an int",
        ),
        (
            'Gettext.translation("a", None, [5])',
            "#translation's languages must be a str, got an int",
        ),
        (
            'Gettext.translation("a", None, None, "yes")',
            "#translation's fallback must be a bool, got a str",
        ),
        ("Gettext.Catalog(5)", "#Catalog's domain must be a str, got an int"),
        (
            'Gettext.find("a", None, None, "yes")',
            "#find's all must be a bool, got a str",
        ),
        ("Gettext.textdomain(5)", "#textdomain's domain must be a str, got an int"),
        (
            "Gettext.bindtextdomain(5)",
            "#bindtextdomain's domain must be a str, got an int",
        ),
        ("Gettext.gettext(5)", "#gettext's message must be a str, got an int"),
        ('Gettext.ngettext("a", "b", "c")', "#ngettext's n must be an int, got a str"),
        (
            "Gettext.NullTranslations(5)",
            "#NullTranslations expects a file opened as bytes, got an int",
        ),
        (
            "Gettext.GNUTranslations()",
            "#GNUTranslations expects a file opened as bytes, got nothing",
        ),
        (
            "Gettext.NullTranslations().add_fallback(5)",
            "#add_fallback expects translations, got an int",
        ),
        (
            "Gettext.NullTranslations().pgettext(5, 'a')",
            "#pgettext's context must be a str, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)
