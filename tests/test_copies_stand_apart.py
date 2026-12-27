"""A copy holds a storage of its own (ADR 335).

A POOP object keeps its state in a native one, so a copy made slot by slot
would hand both the same: an `append` to a copied list changed the list it was
copied from. Each mirror a program can make is copied here, and whatever the
copy still shares has to be something that cannot change.

`_CHANGED` asks the same of the program's side: the copy is changed, and what
it was copied from reads as before.
"""

import _csv
import copy
import weakref
from typing import TYPE_CHECKING, Any

import pytest

from poop.interpreter import Interpreter
from poop.types._copying import _held
from poop.types.elementtree_ import _ELEMENTS
from poop.types.object import Object
from tests.test_overrides_reach import _MADE, _files, _mirrors

if TYPE_CHECKING:
    from collections.abc import Iterator

__all__ = ["_files"]

# How a program makes one that `C()` does not. What needs a server, a process
# or a terminal is no value to copy, and Python refuses it.
_ARGUMENTS = {
    "Array": 'Array("i", [1])',
    "Contextlib.nullcontext": "Contextlib.nullcontext([1])",
    "Date": "Date(2026, 1, 1)",
    "Decimal": 'Decimal("1.5")',
    "Email.message.Message": 'Email.message_from_string("a: b")',
    "ElementTree.Element": 'ElementTree.fromstring("<a><b/></a>")',
    "Fraction": "Fraction(1, 2)",
    "Functools.partial": "Functools.partial([].append, 1)",
    "Io.BytesIO": 'Io.BytesIO(b"a")',
    "Io.StringIO": 'Io.StringIO("a")',
    "Ipaddress.IPv4Address": 'Ipaddress.IPv4Address("192.0.2.1")',
    "Ipaddress.IPv4Interface": 'Ipaddress.IPv4Interface("192.0.2.1/24")',
    "Ipaddress.IPv4Network": 'Ipaddress.IPv4Network("192.0.2.0/24")',
    "Logging.Logger": 'Logging.getLogger("copied")',
    "Plistlib.UID": "Plistlib.UID(1)",
    "String.Template": 'String.Template("$a")',
    "Struct": 'Struct("i")',
    "Tarfile.TarInfo": 'Tarfile.TarInfo("a")',
    "Time": "Time(1, 2)",
    "Urllib.request.Request": 'Urllib.request.Request("http://localhost/")',
    "Uuid.UUID": "Uuid.UUID(int=0)",
    "Weakref.ref": "Weakref.ref(Object())",
    "Zipfile.ZipInfo": 'Zipfile.ZipInfo("a")',
}

# What a copy shares in Python too, by the slot that holds it.
_SHARED = {
    # The values of a `Netrc` are its attributes, which a copy shares.
    "_hosts",
    "_macros",
    # A process or a thread not started yet, and what it runs with.
    "_kwargs",
    # What a `Repr` is shortening, empty between two messages.
    "_seen",
}

_NOT_MADE = ("Async.", "Socketserver.", "Http.server.", "Xmlrpc.server.", "Subprocess.")


def _makings() -> Iterator[tuple[str, str]]:
    for path, _ in _mirrors():
        if path.startswith(_NOT_MADE) or "{port}" in (making := _MADE.get(path, "")):
            continue
        yield (
            path,
            _ARGUMENTS.get(path) or making.replace("C(", f"{path}(") or (f"{path}()"),
        )


def _ran(source: str) -> dict[str, Any]:
    poop = Interpreter()
    namespace = poop.new_namespace()
    poop.run_source_repl(source, namespace)
    return namespace


def _changes(native: object) -> bool:
    """Whether `native` is a value Python's own `copy` makes another of."""
    try:
        return copy.copy(native) is not native
    except Exception:  # noqa: BLE001 — a native object refuses as its class likes
        return True


def _shared_by_a_copy(making: str) -> set[str] | None:
    """The slots a copy of `making` shares that can change, or `None`: no copy."""
    try:
        namespace = _ran(f"made = {making}")
        made = namespace["made"]
        twin = _ran_copy(namespace)
    except BaseException:  # noqa: BLE001 — no value of its own, or one Python refuses too
        return None
    if not isinstance(made, Object) or twin is made:
        return None
    held = _held(made)
    return {
        name
        for name, native in _held(twin).items()
        if native is held.get(name)
        and native is not None
        and name not in _SHARED
        and not isinstance(native, (Object, type))
        and not isinstance(native, _csv.Dialect)
        and _changes(native)
    }


@pytest.mark.usefixtures("_files")
def test_what_a_copy_shares_cannot_change() -> None:
    found = {
        path: shared
        for path, making in _makings()
        if (shared := _shared_by_a_copy(making)) is not None
    }
    assert {path: shared for path, shared in found.items() if shared} == {}
    # So a change to how a mirror is made does not empty the sweep unseen.
    assert len(found) > 60


def _ran_copy(namespace: dict[str, Any]) -> Any:
    Interpreter().run_source_repl("twin = Copy.copy(made)", namespace)
    return namespace["twin"]


# What makes a value, what changes its copy, and what reads either.
_CHANGED = [
    ("[1]", "c.append(2)", "x"),
    ("{1: 1}", "c.at_put(2, 2)", "x"),
    ("{1}", "c.add(2)", "x"),
    ('bytearray(b"a")', "c.append(98)", "x"),
    ('Array("i", [1])', "c.append(2)", "x"),
    ("deque([1])", "c.append(2)", "x"),
    ('Counter("a")', 'c.at_put("b", 2)', "x"),
    ("OrderedDict(a=1)", 'c.at_put("b", 2)', "x"),
    ("defaultdict(list)", 'c.at("b")', "x"),
    ("ChainMap({1: 1})", "c.at_put(2, 2)", "x"),
    ("[1, 2].iter()", "c.next()", "list(Copy.copy(x))"),
    ('"ab".iter()', "c.next()", "list(Copy.copy(x))"),
    ("range(2).iter()", "c.next()", "list(Copy.copy(x))"),
    ("{1: 2}.items().iter()", "c.next()", "list(Copy.copy(x))"),
    ('ElementTree.fromstring("<a/>")', 'c.set("k", "v")', "ElementTree.tostring(x)"),
    ('Io.StringIO("a")', 'c.write("bc")', "x.getvalue()"),
    ('Io.BytesIO(b"a")', 'c.write(b"bc")', "x.getvalue()"),
    ('Tarfile.TarInfo("a")', "c.set_attr('size', 5)", "x.size"),
    ('Zipfile.ZipInfo("a")', "c.set_attr('comment', b'x')", "x.comment"),
    ("Textwrap.TextWrapper()", "c.set_attr('width', 5)", "x.width"),
    ("Decimal.Context()", "c.set_attr('prec', 5)", "x.prec"),
    ('Http.cookies.SimpleCookie("a=1")', 'c.at_put("b", "2")', "x.output()"),
    ('Urllib.request.Request("http://a/")', 'c.set_attr("data", b"x")', "x.data"),
    ("Reprlib.Repr()", "c.set_attr('maxlist', 1)", "x.maxlist"),
    ("Calendar.TextCalendar()", "c.setfirstweekday(3)", "x.firstweekday"),
    ("Random.Random(1)", "c.random()", "x.getstate().hash()"),
    ("Argparse.Namespace(a=1)", "c.set_attr('a', 2)", "x"),
]


@pytest.mark.parametrize(("making", "change", "read"), _CHANGED)
@pytest.mark.parametrize("copied", ["Copy.copy", "Copy.deepcopy"])
def test_a_changed_copy_leaves_what_it_was_copied_from(
    copied: str, making: str, change: str, read: str
) -> None:
    namespace = _ran(
        f"x = {making}\nbefore = ({read}).repr()\nc = {copied}(x)\n{change}\n"
        f"after = ({read}).repr()\nx = c\nchanged = ({read}).repr()"
    )
    assert str(namespace["after"]) == str(namespace["before"])
    assert str(namespace["changed"]) != str(namespace["before"])


def test_a_program_s_collection_is_copied_with_its_items_and_its_attributes() -> None:
    namespace = _ran(
        """
class Pile(list):
    def __init__(self, items):
        super().__init__(items)
        self.tags = ["a"]

pile = Pile([1])
shallow = Copy.copy(pile)
shallow.append(2)
shallow.tags.append("b")
deep = Copy.deepcopy(pile)
deep.append(3)
deep.tags.append("c")
"""
    )
    shown = {
        name: (str(namespace[name].repr()), str(namespace[name].tags.repr()))
        for name in ("pile", "shallow", "deep")
    }
    assert shown == {
        "pile": ("[1]", "['a', 'b']"),
        "shallow": ("[1, 2]", "['a', 'b']"),
        "deep": ("[1, 3]", "['a', 'b', 'c']"),
    }


def test_a_copy_asks_its_own_overrides() -> None:
    namespace = _ran(
        """
class Tagged(Textwrap.TextWrapper):
    def wrap(self, text):
        return [self.tag]

first = Tagged()
first.tag = "first"
shallow = Copy.copy(first)
shallow.tag = "shallow"
deep = Copy.deepcopy(shallow)
deep.tag = "deep"
filled = [first.fill("x"), shallow.fill("x"), deep.fill("x")]
"""
    )
    assert [str(text) for text in namespace["filled"]] == ["first", "shallow", "deep"]


@pytest.mark.parametrize("copied", ["Copy.copy", "Copy.deepcopy"])
@pytest.mark.parametrize(
    "making",
    [
        "lambda: 1",
        "(1, 2)",
        '"a"',
        "range(3)",
        "Decimal(1)",
        "None",
        "True",
        'Re.compile("a")',
        'Re.match("a", "a")',
        'Logging.getLogger("one")',
    ],
)
def test_what_cannot_change_is_its_own_copy(copied: str, making: str) -> None:
    namespace = _ran(f"x = {making}\nsame = {copied}(x).is_identical(x)")
    assert bool(namespace["same"])
    nested = _ran(f"x = {making}\nsame = {copied}([x]).at(0).is_identical(x)")
    assert bool(nested["same"])


def test_a_frozen_set_is_its_own_shallow_copy() -> None:
    namespace = _ran("x = frozenset([1])\nsame = Copy.copy(x).is_identical(x)")
    assert bool(namespace["same"])


@pytest.mark.parametrize("copied", ["Copy.copy", "Copy.deepcopy"])
def test_a_dialect_is_copied_with_its_settings(copied: str) -> None:
    namespace = _ran(
        "class Semi(Csv.excel):\n"
        '    delimiter = ";"\n\n'
        "x = Semi()\n"
        'x.note = "n"\n'
        f"c = {copied}(x)\n"
        "read = (c.delimiter, c.note, c.is_identical(x))\n"
        f'plain = {copied}(Csv.excel(delimiter="|")).delimiter'
    )
    assert str(namespace["read"].repr()) == "(';', 'n', False)"
    assert str(namespace["plain"]) == "|"


def test_a_program_s_collection_is_copied_through_the_slots_it_writes() -> None:
    namespace = _ran(
        """
class Stated(list):
    def __getstate__(self):
        return {"seen": "given"}

    def __setstate__(self, state):
        self.seen = state.at("seen") + "!"

class Reduced(list):
    def __reduce__(self):
        return (Reduced, ([9],))

class Bare(list):
    pass

read = []
[Copy.copy, Copy.deepcopy].do(lambda copied: read.append((
    copied(Stated([1])),
    copied(Stated([1])).seen,
    copied(Reduced([1])),
    copied(Bare([1])),
)))
"""
    )
    each = "([1], 'given!', [9], [1])"
    assert str(namespace["read"].repr()) == f"[{each}, {each}]"


def test_a_copied_element_is_the_one_its_tree_answers() -> None:
    namespace = _ran(
        """
root = ElementTree.fromstring("<a><b/></a>")
twin = Copy.copy(root.at(0))
root.append(twin)
same = root.at(1).is_identical(twin)
"""
    )
    assert bool(namespace["same"])


def test_a_dict_item_iterator_is_copied_with_what_is_left() -> None:
    namespace = _ran(
        """
walk = {"a": [1], "b": [2]}.items().iter()
walk.next()
deep = Copy.deepcopy(walk)
left = (list(deep), list(walk))
"""
    )
    assert str(namespace["left"].repr()) == "([('b', [2])], [('b', [2])])"


class _Unwalked(weakref.WeakValueDictionary[int, Any]):
    def values(self) -> Any:
        raise AssertionError("a copy walks every element the program holds")


def test_a_copy_does_not_walk_what_else_the_program_holds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_ELEMENTS, "_held", _Unwalked())
    namespace = _ran(
        'root = ElementTree.fromstring("<a><b/></a>")\n'
        "root.append(twin := Copy.copy(root.at(0)))\n"
        "same = root.at(1).is_identical(twin)"
    )
    assert bool(namespace["same"])
