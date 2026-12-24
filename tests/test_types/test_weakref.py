import weakref

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types.int import Int
from poop.types.weakref_ import ReferenceType, Weakref, WeakSet

# Python's own aliases and the key-ref machinery its dictionaries use inside.
_LEFT_OUT = {"KeyedRef"}

_POINT = """
class Point:
    def __init__(self, x):
        self.x = x
    def double(self):
        return self.x * 2
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_POINT + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_POINT + source)
    return str(exc_info.value)


def test_weakref_mirrors_every_name_of_python_s_module() -> None:
    public = set(weakref.__all__) - _LEFT_OUT
    assert {name for name in public if not hasattr(Weakref, name)} == set()
    assert {name for name in _LEFT_OUT if hasattr(Weakref, name)} == set()


def test_a_reference_answers_its_object_until_it_is_gone(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
p = Point(3)
seen = []
r = Weakref.ref(p, lambda ref: seen.append(ref.is_identical(r)))
r().x.print()
(r == Weakref.ref(p)).print()
(r == 5).print()
(r.hash() == p.hash()).print()
r.repr().split(";").at(0).split(" at").at(0).print()
Weakref.ReferenceType.name().print()
p = None
r().print()
seen.repr().print()
"""
    assert _printed(source, capsys) == (
        "3\nTrue\nFalse\nTrue\n<weakref\nReferenceType\nNone\n[True]\n"
    )


def test_a_reference_the_program_dropped_sends_no_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
p = Point(1)
r = Weakref.ref(p, lambda ref: "told".print())
r = None
p = None
"done".print()
"""
    assert _printed(source, capsys) == "done\n"


def test_a_reference_hashed_after_its_object_is_gone_is_refused() -> None:
    source = "r = Weakref.ref(Point(1))\nr.hash()\n"
    assert "a reference whose object is gone has no hash" in _refusal(source)


def test_a_value_no_weak_reference_reaches_is_refused_as_in_python(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Try(lambda: Weakref.ref(5)).except_(TypeError, lambda e: e.message().print()).run()
Try(lambda: Weakref.proxy("a")).except_(TypeError, lambda e: e.message().print()).run()
Try(lambda: Weakref.ref(Point(1), 5)).except_(
    TypeError, lambda e: e.message().print()
).run()
"""
    assert _printed(source, capsys) == (
        "cannot create weak reference to 'int' object\n"
        "cannot create weak reference to 'str' object\n"
        "#ref's callback is a block, got an int\n"
    )


def test_a_subclass_of_ref_keeps_its_own_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Tagged(Weakref.ref):
    def __init__(self, obj, callback=None, tag=""):
        self.tag = tag
p = Point(2)
t = Tagged(p, None, "mine")
t.tag.print()
t().x.print()
"""
    assert _printed(source, capsys) == "mine\n2\n"


def test_a_proxy_forwards_every_message_until_its_object_is_gone(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
p = Point(4)
seen = []
px = Weakref.proxy(p, lambda ref: seen.append("gone"))
px.x.print()
px.double().print()
(px.x + 1).print()
Weakref.proxy(p).x.print()
Weakref.getweakrefcount(p).print()
p = None
seen.repr().print()
Try(lambda: px.x).except_(ReferenceError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == (
        "4\n8\n5\n4\n1\n['gone']\nweakly-referenced object no longer exists\n"
    )


def test_a_weak_method_lives_as_long_as_its_receiver(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
p = Point(5)
m = Weakref.WeakMethod(p.double)
m()().print()
p = None
m().print()
"""
    assert _printed(source, capsys) == "10\nNone\n"


def test_a_weak_key_dictionary_drops_an_entry_with_its_key(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
a = Point(1)
b = Point(2)
d = Weakref.WeakKeyDictionary({a: "a"})
d.at_put(b, "b")
d.len().print()
d.at(b).print()
d.includes(a).print()
d.get(Point(9), "none").print()
d.keyrefs().len().print()
d.setdefault(a, "x").print()
c = Point(3)
d.setdefault(c, "c").print()
d.pop(c).print()
d.pop(c, "gone").print()
d.update([[c, "c"]])
(d | Weakref.WeakKeyDictionary({a: "z"})).at(a).print()
d |= {a: "y"}
d.at(a).print()
d.copy().len().print()
Weakref.WeakKeyDictionary.fromkeys([a], 0).at(a).print()
d.repr().startswith("<WeakKeyDictionary at 0x").print()
b = None
c = None
d.len().print()
d.popitem().at(1).print()
d.clear()
d.len().print()
"""
    assert _printed(source, capsys) == (
        "2\nb\nTrue\nnone\n2\na\nc\nc\ngone\nz\ny\n3\n0\nTrue\n1\ny\n0\n"
    )


def test_a_weak_dictionary_refuses_what_a_dict_would_and_more(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
d = Weakref.WeakKeyDictionary()
Try(lambda: d.at_put(5, "five")).except_(TypeError, lambda e: e.message().print()).run()
Try(lambda: d.pop(Point(1))).except_(KeyError, lambda e: "no key".print()).run()
Try(lambda: d.popitem()).except_(KeyError, lambda e: e.message().print()).run()
Try(lambda: d.update(a=1)).except_(TypeError, lambda e: e.message().print()).run()
Try(lambda: d.update(5)).except_(TypeError, lambda e: e.message().print()).run()
Try(lambda: d.update([5])).except_(TypeError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == (
        "cannot create weak reference to 'int' object\n"
        "no key\n"
        "WeakKeyDictionary#popitem: the mapping is empty\n"
        "WeakKeyDictionary#update takes no keywords: a weak mapping's keys are "
        "objects, not names\n"
        "WeakKeyDictionary#update is built from a collection, got an int\n"
        "WeakKeyDictionary#update takes pairs of a key and a value, got an int\n"
    )


def test_a_weak_value_dictionary_drops_an_entry_with_its_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
p = Point(1)
d = Weakref.WeakValueDictionary()
d.at_put("p", p)
d.keys().repr().print()
d.valuerefs().at(0)().x.print()
p = None
d.len().print()
"""
    assert _printed(source, capsys) == "dict_keys(['p'])\n1\n0\n"


def test_a_weak_set_drops_an_element_with_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
a = Point(1)
b = Point(2)
c = Point(3)
s = Weakref.WeakSet([a, b])
s.add(c)
s.len().print()
s.includes(a).print()
s.includes(5).print()
other = Weakref.WeakSet([b, c])
s.union(other).len().print()
(s & other).len().print()
(s - other).len().print()
(s ^ other).len().print()
(s | [a]).len().print()
s.issubset([a, b, c]).print()
(other <= s).print()
(other < s).print()
(s >= other).print()
(s > other).print()
s.issuperset(other).print()
s.isdisjoint(Weakref.WeakSet([Point(9)])).print()
(s == s.copy()).print()
(s == 5).print()
list(s.map(lambda p: p.x)).sorted().repr().print()
list(s).len().print()
s.repr().startswith("<WeakSet at 0x").print()
s.discard(c)
s.remove(b)
s.len().print()
c = None
s.pop().x.print()
s.clear()
s.len().print()
"""
    assert _printed(source, capsys) == (
        "3\nTrue\nFalse\n3\n2\n1\n1\n3\nTrue\nTrue\nTrue\nTrue\nTrue\nTrue\n"
        "True\nTrue\nFalse\n[1, 2, 3]\n3\nTrue\n1\n1\n0\n"
    )


def test_a_weak_set_refuses_as_python_s_does(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
s = Weakref.WeakSet()
Try(lambda: s.add(5)).except_(TypeError, lambda e: e.message().print()).run()
Try(lambda: s.remove(Point(1))).except_(KeyError, lambda e: "no element".print()).run()
Try(lambda: s.pop()).except_(KeyError, lambda e: e.message().print()).run()
Try(lambda: s.union(5)).except_(TypeError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == (
        "cannot create weak reference to 'int' object\n"
        "no element\n"
        "WeakSet#pop: the set is empty\n"
        "a WeakSet is built from a collection, got an int\n"
    )


def test_a_finalizer_runs_once(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = Point(1)
f = Weakref.finalize(p, lambda tag, end="": ("done " + tag + end).print(), "a", end="!")
f.alive.print()
f.atexit.print()
f.atexit = False
f.atexit.print()
f.peek().at(2).repr().print()
f.repr().startswith("<finalize object at").print()
f().print()
f.alive.print()
f().print()
f.peek().print()
q = Point(2)
g = Weakref.finalize(q, lambda: "never".print())
g.detach().at(3).repr().print()
g.detach().print()
q = None
r = Point(3)
h = Weakref.finalize(r, lambda: "collected".print())
r = None
h.alive.print()
"""
    assert _printed(source, capsys) == (
        "True\nTrue\nFalse\n('a',)\nTrue\ndone a!\nNone\nFalse\nNone\nNone\n"
        "{}\nNone\ncollected\nFalse\n"
    )


def test_a_finalizer_takes_a_block() -> None:
    assert "#finalize's callback is a block, got None" in _refusal(
        "Weakref.finalize(Point(1), None)"
    )


def test_getweakrefs_answers_the_program_s_references(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
p = Point(1)
r = Weakref.ref(p)
px = Weakref.proxy(p)
refs = Weakref.getweakrefs(p)
refs.len().print()
refs.includes(r).print()
refs.at(0).is_identical(r).print()
"""
    assert _printed(source, capsys) == "2\nTrue\nTrue\n"


def test_a_reference_made_inside_python_comes_back_as_a_program_reference() -> None:
    kept = WeakSet()
    native = weakref.ref(kept)
    first = ReferenceType._of(native)
    assert ReferenceType._of(native) is first
    assert first() is kept
    assert len(kept) == 0
    assert kept.len() == Int(0)


def test_weakref_has_no_instances() -> None:
    assert "Weakref has no instances" in _refusal("Weakref()")


def test_proxy_types_are_python_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = Point(1)
Weakref.ProxyTypes.len().print()
Weakref.proxy(p).is_instance(Point).print()
"""
    assert _printed(source, capsys) == "2\nTrue\n"
