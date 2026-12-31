"""What Python's builtins do with a class read by index or by key
(`doc/adr/0304-a-class-read-by-index-is-walked-and-one-with-keys-is-a-mapping.md`)."""

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

_CLASSES = """
class Seq(Object):
    def __init__(self):
        self.held = [10, 20, 30]

    def __getitem__(self, i):
        return self.held.at(i)

class Sized(Seq):
    def __len__(self):
        return self.held.len()

    def __delitem__(self, i):
        self.held.pop(i)

class Sliced(Object):
    def __getitem__(self, i):
        return i

class Walked(Object):
    def __iter__(self):
        return [1, 2].iter()

class Own(Sized):
    def includes(self, x):
        return "own"

    def __iter__(self):
        return ["own"].iter()

class Dropped(Object):
    def __delitem__(self, key):
        ("dropped", key).print()

class Keyed(Object):
    def keys(self):
        return ["a", "b"]

    def __getitem__(self, key):
        return key * 2

class Named(Object):
    def take(self, a=0, b=0):
        return (a, b)
"""


@pytest.mark.parametrize(
    ("expression", "answer"),
    [
        ("list(Seq())", "[10, 20, 30]"),
        ("[*Seq()]", "[10, 20, 30]"),
        ("tuple(Seq().iter().map(lambda x: x + 1))", "(11, 21, 31)"),
        ("Seq().includes(20)", "True"),
        ("Seq().includes(5)", "False"),
        ("Walked().includes(2)", "True"),
        ("Own().includes(2)", "'own'"),
        ("list(Own())", "['own']"),
        ("list(Sized().reversed())", "[30, 20, 10]"),
        ("Sliced().slice(0, 2)", "slice(0, 2, None)"),
        ("Sliced().slice(1, None, 2)", "slice(1, None, 2)"),
        ("Sliced().slice(slice(3))", "slice(None, 3, None)"),
        ("Sized().pop(0)", "10"),
        ("Dropped().pop(0)", "None"),
        ("dict(Keyed())", "{'a': 'aa', 'b': 'bb'}"),
        ("dict(Keyed(), a=1)", "{'a': 1, 'b': 'bb'}"),
        ("frozendict(Keyed())", "frozendict({'a': 'aa', 'b': 'bb'})"),
        ('{"z": 1, **Keyed()}', "{'z': 1, 'a': 'aa', 'b': 'bb'}"),
        ("Named().take(**Keyed())", "('aa', 'bb')"),
        ("OrderedDict(Keyed())", "OrderedDict({'a': 'aa', 'b': 'bb'})"),
        # The entries are the new dict's own, whichever mapping held them.
        ('dict(ChainMap({"a": 1}, {"b": 2})).pop("b")', "2"),
    ],
)
def test_a_builtin_falls_back_to_the_slot_a_class_wrote(
    expression: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"{_CLASSES}\n({expression}).repr().print()")
    assert capsys.readouterr().out.splitlines()[-1] == answer


def test_a_row_is_a_mapping_to_dict(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source("""
c = Sqlite3.connect(":memory:")
c.row_factory = Sqlite3.Row
dict(c.execute("select 1 as a, 2 as b").fetchone()).repr().print()
""")
    assert capsys.readouterr().out == "{'a': 1, 'b': 2}\n"


def test_delitem_sends_what_removes_the_entry(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(f"""{_CLASSES}
s = Sized()
Operator.delitem(s, 0)
s.held.repr().print()
Operator.delitem(Dropped(), "k")
d = deque([1, 2, 3])
Operator.delitem(d, 1)
d.repr().print()
xs = [1, 2]
Operator.delitem(xs, 0)
xs.repr().print()
""")
    assert capsys.readouterr().out == "[20, 30]\ndropped k\ndeque([1, 3])\n[2]\n"


@pytest.mark.parametrize(
    ("expression", "sentence"),
    [
        ("Seq().reversed()", "Seq does not understand #reversed"),
        ("Operator.delitem(deque([1]), 5)", "deque has no element at 5"),
        ("{**5}", "a dict literal can only spread a mapping, got an int"),
        ("dict(5)", "cannot convert int to dict"),
    ],
)
def test_what_still_has_no_answer(expression: str, sentence: str) -> None:
    with pytest.raises(Exception, match=sentence):
        Interpreter().run_source(f"{_CLASSES}\n{expression}")


def test_pop_with_no_key_needs_a_builtin_that_has_one() -> None:
    source = (
        "class Slots:\n"
        "    def __delitem__(self, key):\n"
        "        key.print()\n"
        "Slots().pop()\n"
    )
    with pytest.raises(ExecutionError, match="#pop expects the key to remove, got 0"):
        Interpreter().run_source(source)
