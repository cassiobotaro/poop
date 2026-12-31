"""An argument takes every kind of value Python takes for it (ADR 340).

Each call is written once with a hole, runs in both languages, and is sent the
same value as each kind Python may read in its place: `b"ab"` as a `bytearray`,
a `memoryview` or an `Array`, a list as a `deque` or an iterator, a `float` as
a `Fraction`. Wherever Python answers, POOP answers the same.
"""

from typing import Any

import pytest

from poop.types._bridge import to_python
from tests._twins import in_poop, in_python
from tests.test_overrides_reach import _files

__all__ = ["_files"]

_IN_PYTHON = """
from collections import ChainMap, OrderedDict, deque
from decimal import Decimal
from fractions import Fraction

def walk(values):
    return iter(values)

def shown(value):
    return repr(value)

class Index:
    def __index__(self):
        return 1

class Real:
    def __float__(self):
        return 0.5

class Walked:
    def __init__(self, values):
        self.values = values

    def __iter__(self):
        return iter(self.values)
"""

_IN_POOP = """
walk = lambda values: values.iter()
shown = lambda value: value.repr()

class Index:
    def __index__(self):
        return 1

class Real:
    def __float__(self):
        return 0.5

class Walked:
    def __init__(self, values):
        self.values = values

    def __iter__(self):
        return self.values.iter()
"""

_KINDS = {
    "bytes": ["bytearray({})", "memoryview({})", "Array('B', {})", "Array('b', {})"],
    "walk": ["tuple({})", "deque({})", "walk({})", "Walked({})",
             "dict.fromkeys({}).keys()"],
    "sequence": ["tuple({})", "deque({})", "OrderedDict.fromkeys({}).keys()"],
    "mapping": ["frozendict({})", "ChainMap({})", "OrderedDict({})"],
    "real": ["Fraction({})", "Decimal({})", "Real()", "Index()", "Fraction(1, 4)"],
    "index": ["Index()"],
}  # fmt: skip

_BYTES = [
    "Base64.b64encode({})",
    "Base64.urlsafe_b64encode({})",
    "Base64.b16encode({})",
    "Base64.b64decode({})",
    "Binascii.hexlify({})",
    "Binascii.crc32({})",
    "Bz2.compress({})",
    "Zlib.compress({})",
    "Zlib.crc32({})",
    "Zlib.adler32({})",
    "Lzma.compress({})",
    "Gzip.decompress(Gzip.compress({}))",
    "Hashlib.sha256({}).hexdigest()",
    "Hashlib.pbkdf2_hmac('md5', {}, b'salt', 1)",
    "Hmac.new(b'k', {}, 'md5').hexdigest()",
    "Hmac.compare_digest(b'abcd', {})",
    "Codecs.decode({}, 'hex')",
    "Codecs.decode({}, 'utf-8')",
    "Struct('<HH').unpack({})",
    "Re.match(b'a', {}).group()",
    "Re.sub(b'z', {}, b'azb')",
    "Re.escape({})",
    "bytes({})",
    "bytearray({})",
    "bytearray(b'x') + {}",
    "b'x' + {}",
    "b'-'.join([{}])",
    "b'abcdef'.replace({}, b'x')",
    "b'abcdef'.find({})",
    "b'abcdef'.removeprefix({})",
    "b'abcdef'.split({})",
    "Quopri.encodestring({})",
    "Urllib.parse.quote_from_bytes({})",
    "Io.BytesIO({}).getvalue()",
    "Io.BytesIO().write({})",
    "int.from_bytes({}, 'big')",
    "Zipfile.ZipFile('a.zip', 'w').writestr('a', {})",
    "Path('w').write_bytes({})",
]

_REST = [
    ("walk", "['b', 'a']", "', '.join({})"),
    ("walk", "['b', 'a']", "Shlex.join({})"),
    ("walk", "['b', 'a']", "Configparser.ConfigParser().read({})"),
    ("walk", "['[s]', 'a = 1']", "Configparser.ConfigParser().read_file({})"),
    ("walk", "['true']", "Subprocess.run({}).returncode"),
    ("walk", "['ab', 'xy']", "Difflib.get_close_matches('abc', {})"),
    ("walk", "['- a', '+ b']", "list(Difflib.restore({}, 1))"),
    ("walk", "['a', 'b']", "Heapq.nlargest(1, {})"),
    ("walk", "['a', 'b']", "Dataclasses.make_dataclass('D', {})(1, 2)"),
    ("walk", "['a', 'b']", "list(Csv.reader({}))"),
    ("walk", "[3, 1, 2]", "Statistics.mean({})"),
    ("walk", "[3, 1, 2]", "Math.fsum({})"),
    ("walk", "[3, 1, 2]", "Statistics.NormalDist.from_samples({})"),
    ("walk", "[97, 98]", "bytes({})"),
    ("walk", "['h', 'l']", "Http.cookies.SimpleCookie('a=1').output({})"),
    ("sequence", "['h', 'l', 'm']", "Random.Random(1).choice({})"),
    ("sequence", "['h', 'l', 'm']", "Random.Random(1).choices({}, k=2)"),
    ("sequence", "['h', 'l', 'm']", "Random.Random(1).sample({}, 2)"),
    ("sequence", "['http', 'h', '/p', '', '']", "Urllib.parse.urlunsplit({})"),
    ("sequence", "['http', 'h', '/p', '', 'q', '']", "Urllib.parse.urlunparse({})"),
    ("sequence", "['a', 'b']", "Bisect.bisect({}, 'a')"),
    ("sequence", "['a', 'b']", "list(Difflib.ndiff({}, ['a']))"),
    ("sequence", "['a', 'b']", "Difflib.SequenceMatcher(None, {}, ['a']).ratio()"),
    ("sequence", "[1, 2]",
     "Sqlite3.connect(':memory:').execute('select ?, ?', {}).fetchone()"),
    ("mapping", "{'a': '1'}", "Http.cookies.SimpleCookie({}).output()"),
    ("mapping", "{'a': '1'}", "Urllib.parse.urlencode({})"),
    ("mapping", "{'a': '1'}", "String.Template('$a').substitute({})"),
    ("mapping", "{'a': '1'}", "'{a}'.format_map({})"),
    ("mapping", "{'a': '1'}",
     "Sqlite3.connect(':memory:').execute('select :a', {}).fetchone()"),
    ("mapping", "{'s': {'a': '1'}}",
     "Configparser.ConfigParser().read_dict({})"),
    ("mapping", "{'a': 'u'}", "ElementTree.fromstring('<r/>').find('a:b', {})"),
    ("mapping", "{'a': 'b'}", "list(Graphlib.TopologicalSorter({}).static_order())"),
    ("mapping", "{'a': '1'}", "Subprocess.run(['true'], env={}).returncode"),
    ("mapping", "{'A': '1'}", "Urllib.request.Request('http://a', None, {}).headers"),
    ("mapping", "{'a': 1}", "dict({})"),
    ("real", "0.5", "Random.Random(1).uniform({}, 2)"),
    ("real", "0.5", "Random.Random(1).gauss(0, {})"),
    ("real", "0.5", "Random.Random(1).expovariate({})"),
    ("real", "0.5", "Random.Random(1).choices('ab', weights=[{}, 2])"),
    ("real", "0.5", "Statistics.NormalDist({}, 1)"),
    ("real", "0.5", "Statistics.NormalDist(1, {})"),
    ("real", "0.5", "Statistics.NormalDist().cdf({})"),
    ("real", "0.5", "Statistics.NormalDist().inv_cdf({})"),
    ("real", "0.5", "Statistics.median_grouped([1, 2, 3], {})"),
    ("real", "0.5", "Statistics.fmean([1, 2], [{}, 1])"),
    ("real", "0.5", "Math.sqrt({})"),
    ("real", "0.5", "Math.floor({})"),
    ("real", "0.5", "Colorsys.rgb_to_hsv({}, 1, 1)"),
    ("real", "0.5", "DateTime.fromtimestamp({}, TimeZone.utc).isoformat()"),
    ("real", "0.5", "Date.fromtimestamp({}).isoformat()"),
    ("real", "0.5", "Difflib.get_close_matches('ab', ['abc'], 1, {})"),
    ("real", "0.5", "Email.utils.formatdate({})"),
    ("real", "0.01", "Threading.Event().wait({})"),
    ("real", "0.01", "Threading.Lock().acquire(timeout={})"),
    ("real", "0.01", "Subprocess.run(['true'], timeout={}).returncode"),
    ("real", "0.01", "Signal.sigtimedwait([Signal.SIGUSR1], {})"),
    ("real", "0.01", "Async.run(Async.sleep({}))"),
    ("index", "1", "Date(2026, {}, 1).isoformat()"),
    ("index", "1", "Date(2026, 2, 1).replace(month={}).isoformat()"),
    ("index", "1", "Date.fromordinal({}).isoformat()"),
    ("index", "1", "DateTime(2026, 1, 1, {}).isoformat()"),
    ("index", "1", "Operator.index({})"),
    ("index", "1", "Json.dumps([1], indent={})"),
    ("index", "1", "Math.factorial({})"),
    ("index", "1", "Zlib.compress(b'a', {})"),
    ("index", "1", "'a,b,c'.split(',', {})"),
    ("index", "1", "Random.Random(1).randrange({}, 9)"),
    ("index", "1", "Struct('b').unpack_from(b'abc', {})"),
    ("index", "1", "Struct('b').pack_into(bytearray(3), {}, 5)"),
]  # fmt: skip

_HOLES = [("bytes", "b'abcd'", call) for call in _BYTES] + _REST


def _answer(run: Any, prelude: str, source: str) -> tuple[str, Exception | None]:
    try:
        answer = run(f"{prelude}\nanswer = shown({source})")["answer"]
    except Exception as exc:  # noqa: BLE001 — what refuses is compared too
        return "", exc
    return str(to_python(answer)), None


@pytest.mark.usefixtures("_files")
@pytest.mark.parametrize(("kind", "value", "call"), _HOLES)
def test_poop_answers_wherever_python_does(kind: str, value: str, call: str) -> None:
    compared = 0
    for given in (value, *(k.format(value) for k in _KINDS[kind])):
        source = call.replace("{}", given)
        expected, refused = _answer(in_python, _IN_PYTHON, source)
        if refused is None:
            answered, wrong = _answer(in_poop, _IN_POOP, source)
            assert (given, answered, wrong) == (given, expected, None)
            compared += 1
    # The value as it is, and one other kind at least.
    assert compared > 1
