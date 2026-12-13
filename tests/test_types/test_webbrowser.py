import webbrowser

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.exceptions import PoopExcMeta
from poop.types.webbrowser_ import Webbrowser


class _Fake(webbrowser.BaseBrowser):
    """A browser that keeps what it was asked to open, and opens nothing."""

    def __init__(self, name: str = "fake") -> None:
        super().__init__(name)
        self.opened: list[tuple[str, int, bool]] = []

    def open(self, url: str, new: int = 0, autoraise: bool = True) -> bool:
        self.opened.append((url, new, autoraise))
        return True


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> _Fake:
    """No test reaches a real browser: every lookup answers the fake."""
    browser = _Fake()
    monkeypatch.setattr(webbrowser, "_browsers", {"fake": [None, browser]})
    monkeypatch.setattr(webbrowser, "_tryorder", ["fake"])
    monkeypatch.setattr(webbrowser, "_os_preferred_browser", None)
    return browser


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_webbrowser_mirrors_every_name_of_webbrowser_s_all() -> None:
    mirrored = {name for name in vars(Webbrowser) if is_message(name)}
    assert mirrored == set(webbrowser.__all__)


def test_webbrowser_is_named_webbrowser(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Webbrowser.name().print()", capsys) == "Webbrowser\n"


def test_webbrowser_has_no_instances() -> None:
    assert (
        "TypeError: Webbrowser has no instances — send its functions to the "
        'class, as in Webbrowser.open("https://python.org")'
    ) in _refusal("Webbrowser()")


def test_webbrowser_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Webbrowser = 1")


def test_the_module_s_functions_open_in_the_browser(
    fake: _Fake, capsys: pytest.CaptureFixture[str]
) -> None:
    source = """
Webbrowser.open("https://a.example").print()
Webbrowser.open("https://b.example", 1, False).print()
Webbrowser.open_new("https://c.example").print()
Webbrowser.open_new_tab("https://d.example").print()
"""
    assert _printed(source, capsys) == "True\nTrue\nTrue\nTrue\n"
    assert fake.opened == [
        ("https://a.example", 0, True),
        ("https://b.example", 1, False),
        ("https://c.example", 1, True),
        ("https://d.example", 2, True),
    ]


def test_get_answers_a_browser(fake: _Fake, capsys: pytest.CaptureFixture[str]) -> None:
    source = """
b = Webbrowser.get()
b.class_name().print()
b.name.print()
b.open("https://a.example", 2).print()
b.open_new("https://b.example").print()
b.open_new_tab("https://c.example").print()
Webbrowser.get("fake").name.print()
"""
    assert _printed(source, capsys) == "BaseBrowser\nfake\nTrue\nTrue\nTrue\nfake\n"
    assert [url for url, _, _ in fake.opened] == [
        "https://a.example",
        "https://b.example",
        "https://c.example",
    ]


@pytest.mark.usefixtures("fake")
def test_a_browser_that_is_not_there_raises_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Webbrowser.get("no-such-browser")).except_(
    Webbrowser.Error, lambda e: e.print()
).run()
"""
    assert _printed(source, capsys) == "Error: could not locate runnable browser\n"


@pytest.mark.usefixtures("fake")
def test_register_names_a_browser_get_answered(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    other = _Fake("other")
    monkeypatch.setitem(webbrowser._browsers, "other", [None, other])
    source = """
Webbrowser.register("mine", None, Webbrowser.get("other"), preferred=True).print()
Webbrowser.get("mine").name.print()
Webbrowser.open("https://a.example")
"""
    assert _printed(source, capsys) == "None\nother\n"
    assert other.opened == [("https://a.example", 0, True)]


@pytest.mark.usefixtures("fake")
def test_a_browser_has_no_constructor() -> None:
    assert (
        "TypeError: BaseBrowser has no constructor — Webbrowser.get answers one"
    ) in _refusal("Webbrowser.get().class_()()")


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Webbrowser.open(5)", "TypeError: #open's url must be a str, got an int"),
        (
            'Webbrowser.open("u", "1")',
            "TypeError: #open's new must be an int, got a str",
        ),
        (
            'Webbrowser.open("u", 0, "yes")',
            "TypeError: #open's autoraise must be a bool, got a str",
        ),
        ("Webbrowser.open_new(None)", "TypeError: #open_new's url must be a str"),
        ("Webbrowser.get(5)", "TypeError: #get's using must be a str, got an int"),
        (
            'Webbrowser.register("x", 5)',
            "TypeError: #register's klass must be none — "
            "the browser to register is the instance, one #get answered",
        ),
        (
            'Webbrowser.register("x", None, 5)',
            "TypeError: #register's instance must be a browser Webbrowser.get "
            "answered, got an int",
        ),
    ],
)
def test_wrong_kinds_are_refused_in_poop_s_words(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


class _Refusing(webbrowser.BaseBrowser):
    """A browser that refuses as Python's do: a dash-led URL, a `new` it lacks."""

    def open(self, url: str, new: int = 0, autoraise: bool = True) -> bool:
        self._check_url(url)
        if new not in {0, 1, 2}:
            raise webbrowser.Error(
                f"Bad 'new' parameter to open(); expected 0, 1, or 2, got {new}"
            )
        return True


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        (
            'Webbrowser.open("-x")',
            "ValueError: Invalid URL (leading dash disallowed): '-x'",
        ),
        (
            'Webbrowser.get().open("-x")',
            "ValueError: Invalid URL (leading dash disallowed): '-x'",
        ),
        ('Webbrowser.get().open_new("-x")', "ValueError: Invalid URL"),
        ('Webbrowser.get().open_new_tab("-x")', "ValueError: Invalid URL"),
        ('Webbrowser.get().open("https://a.example", 5)', "Error: Bad 'new' parameter"),
    ],
)
def test_a_browser_s_refusal_is_raised_as_its_mirror(
    monkeypatch: pytest.MonkeyPatch, source: str, sentence: str
) -> None:
    monkeypatch.setattr(
        webbrowser, "_browsers", {"refusing": [None, _Refusing("refusing")]}
    )
    monkeypatch.setattr(webbrowser, "_tryorder", ["refusing"])
    monkeypatch.setattr(webbrowser, "_os_preferred_browser", None)
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    assert sentence in str(exc_info.value)
    assert isinstance(type(exc_info.value.__cause__), PoopExcMeta)


@pytest.mark.usefixtures("fake")
def test_register_with_preferred_none_is_not_preferred(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    other = _Fake("other")
    monkeypatch.setitem(webbrowser._browsers, "other", [None, other])
    source = """
Webbrowser.register("mine", None, Webbrowser.get("other"), preferred=None).print()
Webbrowser.get().name.print()
Webbrowser.get("mine").name.print()
"""
    assert _printed(source, capsys) == "None\nfake\nother\n"
