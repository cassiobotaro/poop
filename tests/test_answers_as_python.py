"""Small answers a mirror gave differently from the Python it stands for.

Each case is one a comparison with Python found, by what the program sends and
what Python prints for the same.
"""

from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

if TYPE_CHECKING:
    import pathlib

_CLASSES = """
class Named:
    def __fspath__(self):
        return "/"

class Wrong:
    def __fspath__(self):
        return 5

class Held:
    pass

class InPlace:
    def add(self, a, b):
        a += b
        return a

    def sub(self, a, b):
        a -= b
        return a

    def both(self, a, b):
        a &= b
        return a

    def either(self, a, b):
        a |= b
        return a

    def one(self, a, b):
        a ^= b
        return a

    async def enter(self, manager):
        return AsyncWith(manager).do(lambda value: self.echo(value)).await_()

    async def echo(self, value):
        return value

in_place = InPlace()
held = Held()
other = Held()
"""


def _answer(source: str) -> str:
    poop = Interpreter()
    namespace = poop.new_namespace()
    poop.run_source_repl(_CLASSES, namespace)
    *steps, last = source.split("\n")
    poop.run_source_repl("\n".join([*steps, f"answer = ({last}).repr()"]), namespace)
    return str(namespace["answer"])


@pytest.mark.parametrize(
    ("source", "shown"),
    [
        # What names a file.
        ("Os.path.exists(Named())", "True"),
        ("Path(Named())", "Path('/')"),
        ("Path('/') / Named()", "Path('/')"),
        ("Os.fspath(Named())", "'/'"),
        (
            "d = Tempfile.mkdtemp()\n"
            "p = Path(d + '/a').write_text('ab')\n"
            "e = Os.scandir(d).next()\n"
            "(Os.path.getsize(e), Path(e).read_text(), Os.path.basename(e))",
            "(2, 'ab', 'a')",
        ),
        # Lines, from any collection.
        ("s = Io.StringIO()\ns.writelines(('a', 'b'))\ns.getvalue()", "'ab'"),
        (
            "s = Io.StringIO()\n"
            "s.writelines(['a', 'b'].map(lambda x: x.upper()))\n"
            "s.getvalue()",
            "'AB'",
        ),
        ("s = Io.StringIO()\ns.writelines('ab')\ns.getvalue()", "'ab'"),
        # Both kinds of manager.
        (
            "Async.run(in_place.enter(lambda: Contextlib.nullcontext(5)))",
            "5",
        ),
        # A `dict` made of pairs.
        ("dict(['ab', 'cd'])", "{'a': 'b', 'c': 'd'}"),
        ("dict([[1, 2].iter()])", "{1: 2}"),
        # Settings a parser stores with no value.
        (
            "p = Configparser.ConfigParser(allow_no_value=True)\n"
            "p.read_string('[a]')\n"
            "p.at('a').setdefault('k')",
            "None",
        ),
        # Jars, morsels and the other mappings.
        ("Http.cookies.SimpleCookie('a=1')", "<SimpleCookie: a='1'>"),
        ("str(Http.cookies.SimpleCookie('a=1'))", "'Set-Cookie: a=1'"),
        (
            "Http.cookies.SimpleCookie('a=1') == Http.cookies.SimpleCookie('a=1')",
            "True",
        ),
        ("Http.cookies.SimpleCookie('a=1') == 5", "False"),
        ("bool(Http.cookies.SimpleCookie())", "False"),
        ("list(Http.cookies.SimpleCookie('b=1; a=2'))", "['b', 'a']"),
        ("list(Http.cookies.SimpleCookie('b=1; a=2').reversed())", "['a', 'b']"),
        ("(Http.cookies.SimpleCookie('a=1') | {'b': 1}).keys().len()", "2"),
        ("({'b': 1} | Http.cookies.SimpleCookie('a=1')).keys().len()", "2"),
        (
            "in_place.either(Http.cookies.SimpleCookie('a=1'), {'b': '2'}).len()",
            "2",
        ),
        ("Http.cookies.SimpleCookie().is_instance(dict)", "True"),
        ("Http.cookies.Morsel.is_subclass(dict)", "True"),
        (
            "s = Shelve.open(Tempfile.mkdtemp() + '/s')\n"
            "empty = bool(s)\n"
            "s.at_put('a', 1)\n"
            "(empty, bool(s), s == {'a': 1}, {'a': 1} == s, s == {}, list(s))",
            "(False, True, True, True, False, ['a'])",
        ),
        ("bool(Email.message.EmailMessage())", "False"),
        ("Contextvars.copy_context() == Contextvars.copy_context()", "True"),
        ("Contextvars.copy_context() == 5", "False"),
        (
            "Unittest.TestCase('setUp') == Unittest.TestCase('setUp')",
            "True",
        ),
        (
            "set([Unittest.TestCase('setUp'), Unittest.TestCase('setUp')]).len()",
            "1",
        ),
        ("Unittest.TestCase('setUp') == 5", "False"),
        ("[1, 2].at(Plistlib.UID(1))", "2"),
        # Numbers.
        ("in_place.add(Counter('aab'), {'a': 1})", "Counter({'a': 3, 'b': 1})"),
        ("in_place.sub(Counter('aab'), {'a': 1})", "Counter({'a': 1, 'b': 1})"),
        ("in_place.either(Counter('ab'), {'b': 3})", "Counter({'b': 3, 'a': 1})"),
        ("in_place.both(Counter('aab'), {'a': 1, 'b': 0})", "Counter({'a': 1})"),
        ("in_place.one(Counter('ab'), Counter('b'))", "Counter({'a': 1})"),
        ("Decimal('1.5') ** Fraction(4, 1)", "Decimal('5.0625')"),
        ("Decimal(2) ** Fraction(-2)", "Decimal('0.25')"),
        (
            "Array('d', [Fraction(1, 2), Decimal('1.5'), 1])",
            "array('d', [0.5, 1.5, 1.0])",
        ),
        ("b'a' + Array('b', [98])", "b'ab'"),
        ("bytearray(b'a') + Array('b', [98])", "bytearray(b'ab')"),
        ("in_place.add(bytearray(b'a'), Array('b', [98]))", "bytearray(b'ab')"),
        # Names.
        ("('posix', 'nt').includes(Os.name)", "True"),
        ("('POSIX', 'NT').includes(Os.name.upper())", "True"),
        ("Os.name()", "'Os'"),
        (
            "f = Tempfile.SpooledTemporaryFile()\nf.write(b'ab')\nf.rollover()\nf.tell()",
            "2",
        ),
        (
            "w = Weakref.WeakSet([held, other])\nw.difference_update([held])\nw.len()",
            "1",
        ),
        (
            "w = Weakref.WeakSet([held, other])\nw.intersection_update([held])\nw.len()",
            "1",
        ),
        (
            "w = Weakref.WeakSet([held])\nw.symmetric_difference_update([held, other])\n"
            "(w.len(), w.includes(other))",
            "(1, True)",
        ),
        *(
            (
                f"w = Weakref.WeakSet([held])\n"
                f"same = in_place.{name}(w, Weakref.WeakSet([other]))\n"
                f"(same.is_identical(w), w.len())",
                f"(True, {count})",
            )
            for name, count in (("either", 2), ("both", 0), ("sub", 1), ("one", 2))
        ),
        # Classes.
        ("Ipaddress.IPv4Interface.is_subclass(Ipaddress.IPv4Address)", "True"),
        ("Ipaddress.IPv4Address.is_subclass(Ipaddress.IPv4Interface)", "False"),
        ("Socketserver.UDPServer.is_subclass(Socketserver.TCPServer)", "True"),
        (
            "Socketserver.ThreadingUnixStreamServer.is_subclass("
            "Socketserver.UnixStreamServer)",
            "True",
        ),
        ("Csv.excel_tab.is_subclass(Csv.excel)", "True"),
        (
            "Argparse.RawTextHelpFormatter.is_subclass("
            "Argparse.RawDescriptionHelpFormatter)",
            "True",
        ),
        ("Argparse.BooleanOptionalAction.is_subclass(Argparse.Action)", "True"),
        (
            "Unittest.TestCase().assertIsInstance(Http.cookies.SimpleCookie(), dict)",
            "None",
        ),
        (
            "Unittest.TestCase().assertIsSubclass(Http.cookies.Morsel, (dict, int))",
            "None",
        ),
        (
            "Zstd.train_dict([b'abcdefgh' * 9, b'abcdxfgh' * 9] * 40, 256).len() > 0",
            "True",
        ),
    ],
)
def test_it_answers_what_python_does(source: str, shown: str) -> None:
    assert _answer(source) == shown


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        ("Path(Wrong())", "TypeError: a Wrong names a file by a str or a bytes"),
        ("dict([(1, 2, 3)])", "ValueError: dict entry must have exactly 2 elements"),
        ("dict([1])", "TypeError: cannot use int as dict entry"),
        ("Io.StringIO().writelines(5)", "TypeError: #writelines expects a collection"),
        ("in_place.both(Counter('a'), {})", "KeyError: dict has no key 'a'"),
        ("in_place.add(Counter('a'), 5)", "TypeError: Counter does not understand #+="),
        ("Decimal(2) ** Fraction(1, 2)", "TypeError: Decimal does not understand"),
        ("Array('i', [Fraction(1)])", "TypeError: #Array expects an int"),
        ("1 + Ipaddress.ip_address('192.0.2.1')", "TypeError: int does not understand"),
        (
            "Shutil.unpack_archive(ARCHIVE, '/tmp', 'zip')",
            "ReadError: ",
        ),
    ],
)
def test_it_refuses_what_python_does(
    source: str, refusal: str, tmp_path: pathlib.Path
) -> None:
    archive = tmp_path / "a.zip"
    archive.write_text("no")
    source = source.replace("ARCHIVE", repr(str(archive)))
    with pytest.raises(ExecutionError) as caught:
        _answer(source)
    assert refusal in str(caught.value)
