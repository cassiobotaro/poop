import csv
lazy import pathlib

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types.csv_ import Csv
from poop.types.csv_dialect import SETTINGS

# A class a program writes, so a writer has something that answers `write`
# before a file is opened.
_SINK = """
class Sink(Object):
    def __init__(self):
        self.parts = []

    def write(self, line):
        self.parts.append(line)
        return line.len()

    def text(self):
        return "".join(self.parts)

"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_csv_mirrors_every_name_of_the_csv_module() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    assert set(csv.__all__) <= set(vars(Csv))


def test_a_dialect_answers_every_setting_of_python_s() -> None:
    native = csv.get_dialect("excel")
    assert {n for n in dir(native) if not n.startswith("_")} == set(SETTINGS)
    assert set(SETTINGS) <= set(vars(Csv.Dialect))


def test_csv_is_named_csv(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Csv.name().print()", capsys) == "Csv\n"


def test_csv_has_no_instances() -> None:
    assert (
        "TypeError: Csv has no instances — send its functions to the class, "
        'as in Csv.reader(["a,b", "1,2"])'
    ) in _refusal("Csv()")


def test_csv_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Csv = 1")


@pytest.mark.parametrize(
    "name",
    [
        "QUOTE_MINIMAL",
        "QUOTE_ALL",
        "QUOTE_NONNUMERIC",
        "QUOTE_NONE",
        "QUOTE_STRINGS",
        "QUOTE_NOTNULL",
    ],
)
def test_the_quoting_constants_are_attributes(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Csv.{name}.print()", capsys) == f"{getattr(csv, name)}\n"


# --- reader ---


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        ('Csv.reader(["a,b", \'"c,d",e\'])', [["a", "b"], ["c,d", "e"]]),
        ('Csv.reader(["a;b"], delimiter=";")', [["a", "b"]]),
        ('Csv.reader(["a\\tb"], dialect="excel-tab")', [["a", "b"]]),
        ('Csv.reader(["a\\tb"], dialect=Csv.excel_tab)', [["a", "b"]]),
        ('Csv.reader(["a|b"], Csv.excel(delimiter="|"))', [["a", "b"]]),
        ("Csv.reader(['1,\"a\"'], quoting=Csv.QUOTE_NONNUMERIC)", [[1.0, "a"]]),
        ("Csv.reader(['\"a\",'], quoting=Csv.QUOTE_NOTNULL)", [["a", None]]),
        ('Csv.reader(["a, b"], skipinitialspace=True)', [["a", "b"]]),
        ("Csv.reader([])", []),
    ],
)
def test_reader_reads_rows_as_python_s_does(
    send: str, expected: list[list[object]], capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"list({send}).repr().print()", capsys) == f"{expected!r}\n"


def test_a_reader_is_an_iterator(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'r = Csv.reader(["a,b", "c,d", "e,f"])\n'
        "r.next().repr().print()\n"
        "r.line_num.print()\n"
        "list(r.map(lambda row: row.at(0))).repr().print()\n"
        "r.line_num.print()\n"
    )
    assert _printed(source, capsys) == "['a', 'b']\n1\n['c', 'e']\n3\n"


def test_a_reader_answers_its_dialect(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Csv.reader([], delimiter=";").dialect.delimiter.repr().print()'
    assert _printed(source, capsys) == "';'\n"


def test_a_reader_reads_a_string_as_lines_of_one_character(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # As Python's does: a `str` is an iterable of one-character strings.
    assert _printed('list(Csv.reader("ab")).repr().print()', capsys) == (
        "[['a'], ['b']]\n"
    )


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        (
            "Csv.reader(5)",
            "TypeError: #reader reads a collection of str lines, got an int",
        ),
        ("Csv.reader([1]).next()", "TypeError: #reader reads lines of str, got an int"),
        (
            'Csv.reader([b"a"]).next()',
            "TypeError: #reader reads lines of str, got a bytes — "
            "open the file in text mode",
        ),
        (
            'Csv.reader([], delimit=",")',
            "TypeError: #reader has no setting named delimit",
        ),
        (
            "Csv.reader([], delimiter=1)",
            "TypeError: #reader's delimiter must be a str, got an int",
        ),
        (
            'Csv.reader([], strict="yes")',
            "TypeError: #reader's strict must be a bool, got a str",
        ),
        (
            'Csv.reader([], quoting="all")',
            "TypeError: #reader's quoting must be an int, got a str",
        ),
        (
            "Csv.reader([], dialect=1)",
            "TypeError: #reader's dialect must be a Dialect or its name, got an int",
        ),
        ('Csv.reader([], dialect="nope")', "Error: unknown dialect"),
        ("Csv.reader([], quoting=9)", 'TypeError: bad "quoting" value'),
        (
            "Csv.reader(['a,\"b'], strict=True).next()",
            "Error: unexpected end of data",
        ),
    ],
)
def test_reader_refusals(send: str, expected: str) -> None:
    assert expected in _refusal(send)


def test_a_csv_error_is_caught_as_csv_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Try(lambda: Csv.get_dialect("nope"))'
        ".except_(Csv.Error, lambda e: e.kind().print()).run()"
    )
    assert _printed(source, capsys) == "Error\n"


# --- writer ---


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        ('w.writerow(["a", 1, 2.5, None, True])', "a,1,2.5,,True\r\n"),
        ("w.writerow(['x\"y', 'c,d'])", '"x""y","c,d"\r\n'),
        ("w.writerows([[1, 2], (3, 4)])", "1,2\r\n3,4\r\n"),
        ("w.writerow([])", "\r\n"),
    ],
)
def test_writer_writes_rows_as_python_s_does(
    send: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"{_SINK}s = Sink()\nw = Csv.writer(s)\n{send}\ns.text().repr().print()\n"
    assert _printed(source, capsys) == f"{expected!r}\n"


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ("quoting=Csv.QUOTE_ALL", '"a","1"\r\n'),
        ("quoting=Csv.QUOTE_NONNUMERIC", '"a",1\r\n'),
        ('delimiter=";", lineterminator="\\n"', "a;1\n"),
        ("dialect=Csv.unix_dialect", '"a","1"\n'),
        ('dialect="unix"', '"a","1"\n'),
    ],
)
def test_writer_takes_python_s_settings(
    options: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"{_SINK}s = Sink()\nCsv.writer(s, {options}).writerow(['a', 1])\n"
        "s.text().repr().print()\n"
    )
    assert _printed(source, capsys) == f"{expected!r}\n"


def test_writerow_answers_what_write_answers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"{_SINK}Csv.writer(Sink()).writerow(['ab', 'c']).print()\n"
    assert _printed(source, capsys) == "6\n"


def test_writerows_answers_none(capsys: pytest.CaptureFixture[str]) -> None:
    source = f"{_SINK}Csv.writer(Sink()).writerows([[1]]).print()\n"
    assert _printed(source, capsys) == "None\n"


def test_a_writer_answers_its_dialect(capsys: pytest.CaptureFixture[str]) -> None:
    source = f"{_SINK}Csv.writer(Sink(), dialect='unix').dialect.quoting.print()\n"
    assert _printed(source, capsys) == "1\n"


def test_a_writer_prints_as_writer(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed(f"{_SINK}Csv.writer(Sink()).print()\n", capsys) == "<writer>\n"


def test_written_rows_read_back(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        f"{_SINK}s = Sink()\n"
        "Csv.writer(s).writerows([['a', 'b,c'], ['d\"e', '']])\n"
        "list(Csv.reader(s.text().splitlines())).repr().print()\n"
    )
    assert _printed(source, capsys) == "[['a', 'b,c'], ['d\"e', '']]\n"


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        (
            "Csv.writer(5)",
            "TypeError: #writer writes to an object that answers write, got an int",
        ),
        (
            "Csv.writer(Sink()).writerow(5)",
            "TypeError: #writerow expects a row of fields, got an int",
        ),
        (
            "Csv.writer(Sink()).writerows(5)",
            "TypeError: #writerows expects a collection of rows, got an int",
        ),
        (
            "Csv.writer(Sink(), quoting=Csv.QUOTE_NONE).writerow(['a,b'])",
            "Error: need to escape, but no escapechar set",
        ),
    ],
)
def test_writer_refusals(send: str, expected: str) -> None:
    assert expected in _refusal(f"{_SINK}{send}")


# --- DictReader and DictWriter ---


def test_dict_reader_keys_rows_by_the_header(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'r = Csv.DictReader(["name,age", "Ana,3", "Bo,4,x", "Cy"])\n'
        "r.do(lambda row: row.repr().print())\n"
        "r.fieldnames.repr().print()\n"
        "r.line_num.print()\n"
    )
    assert _printed(source, capsys) == (
        "{'name': 'Ana', 'age': '3'}\n"
        "{'name': 'Bo', 'age': '4', None: ['x']}\n"
        "{'name': 'Cy', 'age': None}\n"
        "['name', 'age']\n"
        "4\n"
    )


def test_dict_reader_takes_python_s_parameters(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'r = Csv.DictReader(["1;2;3", "4"], fieldnames=["a", "b"], restkey="rest", '
        'restval="-", delimiter=";")\n'
        "list(r).repr().print()\n"
        "r.restkey.print()\n"
        "r.restval.print()\n"
        "r.dialect.delimiter.print()\n"
    )
    assert _printed(source, capsys) == (
        "[{'a': '1', 'b': '2', 'rest': ['3']}, {'a': '4', 'b': '-'}]\nrest\n-\n;\n"
    )


def test_dict_reader_answers_none_for_an_empty_input(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("Csv.DictReader([]).fieldnames.print()", capsys) == "None\n"


def test_dict_reader_defaults(capsys: pytest.CaptureFixture[str]) -> None:
    source = "r = Csv.DictReader([])\nr.restkey.print()\nr.restval.print()\n"
    assert _printed(source, capsys) == "None\nNone\n"


def test_dict_reader_refuses_a_string_of_fieldnames() -> None:
    assert "TypeError: #DictReader's fieldnames must be a list, got a str" in _refusal(
        'Csv.DictReader([], fieldnames="ab")'
    )


def test_dict_writer_writes_dicts(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        f"{_SINK}s = Sink()\n"
        'w = Csv.DictWriter(s, ["name", "age"], restval="?")\n'
        "w.writeheader()\n"
        'w.writerow({"name": "Ana", "age": 3})\n'
        'w.writerows([{"name": "Bo"}])\n'
        "s.text().repr().print()\n"
        "w.fieldnames.repr().print()\n"
        "w.restval.print()\n"
        "w.extrasaction.print()\n"
        "w.print()\n"
    )
    assert _printed(source, capsys) == (
        "'name,age\\r\\nAna,3\\r\\nBo,?\\r\\n'\n"
        "['name', 'age']\n?\nraise\n"
        "<DictWriter fieldnames=['name', 'age']>\n"
    )


def test_dict_writer_ignores_extras_when_told(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f"{_SINK}s = Sink()\n"
        'Csv.DictWriter(s, ["a"], extrasaction="ignore", '
        'dialect="unix").writerow({"a": 1, "b": 2})\n'
        "s.text().repr().print()\n"
    )
    assert _printed(source, capsys) == "'\"1\"\\n'\n"


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        (
            'Csv.DictWriter(Sink(), ["a"]).writerow({"b": 1})',
            "ValueError: dict contains fields not in fieldnames: 'b'",
        ),
        (
            'Csv.DictWriter(Sink(), ["a"]).writerow([1])',
            "TypeError: #writerow expects a dict, got a list",
        ),
        (
            'Csv.DictWriter(Sink(), ["a"], extrasaction="drop")',
            "ValueError: extrasaction (drop) must be 'raise' or 'ignore'",
        ),
        (
            "Csv.DictWriter(Sink(), None)",
            "TypeError: #DictWriter's fieldnames must be a list, got None",
        ),
        (
            'Csv.DictWriter(Sink(), "ab")',
            "TypeError: #DictWriter's fieldnames must be a list, got a str",
        ),
    ],
)
def test_dict_writer_refusals(send: str, expected: str) -> None:
    assert expected in _refusal(f"{_SINK}{send}")


# --- dialects ---


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        ("Csv.excel()", "excel()"),
        ('Csv.excel(delimiter=";")', "excel(delimiter=';')"),
        ("Csv.excel_tab()", "excel_tab()"),
        ("Csv.unix_dialect(quoting=Csv.QUOTE_MINIMAL)", "unix_dialect(quoting=0)"),
        (
            'Csv.Dialect(delimiter=",", quotechar=None, lineterminator="\\n", '
            "quoting=Csv.QUOTE_NONE)",
            "Dialect(delimiter=',', quotechar=None, escapechar=None, "
            "doublequote=False, skipinitialspace=False, lineterminator='\\n', "
            "quoting=3, strict=False)",
        ),
    ],
)
def test_a_dialect_prints_its_settings(
    send: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{expected}\n"


@pytest.mark.parametrize(
    ("setting", "expected"),
    [
        ("delimiter", "'\\t'"),
        ("quotechar", "'\"'"),
        ("escapechar", "None"),
        ("doublequote", "True"),
        ("skipinitialspace", "False"),
        ("lineterminator", "'\\r\\n'"),
        ("quoting", "0"),
        ("strict", "False"),
    ],
)
def test_a_dialect_s_settings_are_attributes(
    setting: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Csv.excel_tab().{setting}.repr().print()", capsys) == (
        f"{expected}\n"
    )


def test_a_dialect_s_settings_are_fixed() -> None:
    assert "AttributeError" in _refusal('Csv.excel().delimiter = ";"')


def test_a_reader_s_line_num_is_read_only() -> None:
    assert "AttributeError" in _refusal("Csv.reader([]).line_num = 3")


def test_dict_reader_s_attributes_are_assigned(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'r = Csv.DictReader(["1,2,3"])\n'
        'r.fieldnames = ["a", "b"]\n'
        'r.restkey = "more"\n'
        'r.restval = "-"\n'
        "list(r).repr().print()\n"
    )
    assert _printed(source, capsys) == "[{'a': '1', 'b': '2', 'more': ['3']}]\n"


def test_dict_writer_s_attributes_are_assigned(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        f"{_SINK}s = Sink()\n"
        'w = Csv.DictWriter(s, ["a"])\n'
        'w.fieldnames = ["a", "b"]\n'
        'w.restval = "?"\n'
        'w.extrasaction = "IGNORE"\n'
        'w.writerow({"a": 1, "c": 3})\n'
        "s.text().repr().print()\n"
        "w.extrasaction.print()\n"
    )
    assert _printed(source, capsys) == "'1,?\\r\\n'\nignore\n"


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        (
            "w.fieldnames = None",
            "TypeError: #DictWriter's fieldnames must be a list, got None",
        ),
        (
            'w.extrasaction = "drop"',
            "ValueError: extrasaction (drop) must be 'raise' or 'ignore'",
        ),
        (
            "w.extrasaction = 1",
            "TypeError: #DictWriter's extrasaction must be a str, got an int",
        ),
    ],
)
def test_dict_writer_assignment_refusals(send: str, expected: str) -> None:
    assert expected in _refusal(f'{_SINK}w = Csv.DictWriter(Sink(), ["a"])\n{send}')


def test_sniffer_s_preferred_is_assigned(capsys: pytest.CaptureFixture[str]) -> None:
    source = 's = Csv.Sniffer()\ns.preferred = [";"]\ns.preferred.repr().print()\n'
    assert _printed(source, capsys) == "[';']\n"


def test_sniffer_s_preferred_must_be_a_list() -> None:
    assert "TypeError: #Sniffer's preferred must be a list, got an int" in _refusal(
        "Csv.Sniffer().preferred = 1"
    )


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        (
            "Csv.Dialect()",
            'Error: "delimiter" must be a unicode character, not NoneType',
        ),
        (
            'Csv.excel(delimiter=",,")',
            'Error: "delimiter" must be a unicode character, not a string of length 2',
        ),
        ("Csv.excel(width=3)", "TypeError: #excel has no setting named width"),
    ],
)
def test_dialect_refusals(send: str, expected: str) -> None:
    assert expected in _refusal(send)


def test_dialects_are_registered_and_unregistered(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Csv.register_dialect("pipes", delimiter="|").print()\n'
        'Csv.get_dialect("pipes").delimiter.print()\n'
        'Csv.list_dialects().includes("pipes").print()\n'
        'Csv.reader(["a|b"], "pipes").next().repr().print()\n'
        'Csv.unregister_dialect("pipes").print()\n'
        'Csv.register_dialect("semi", Csv.excel(delimiter=";"))\n'
        'Csv.get_dialect("semi").print()\n'
        'Csv.unregister_dialect("semi")\n'
        "Csv.list_dialects().repr().print()\n"
    )
    assert _printed(source, capsys) == (
        "None\n|\nTrue\n['a', 'b']\nNone\n"
        "Dialect(delimiter=';', quotechar='\"', escapechar=None, doublequote=True, "
        "skipinitialspace=False, lineterminator='\\r\\n', quoting=0, strict=False)\n"
        "['excel', 'excel-tab', 'unix']\n"
    )


@pytest.mark.parametrize(
    ("send", "expected"),
    [
        ('Csv.unregister_dialect("nope")', "Error: unknown dialect"),
        (
            "Csv.get_dialect(1)",
            "TypeError: #get_dialect's name must be a str, got an int",
        ),
        (
            "Csv.register_dialect(1)",
            "TypeError: #register_dialect's name must be a str, got an int",
        ),
    ],
)
def test_registry_refusals(send: str, expected: str) -> None:
    assert expected in _refusal(send)


def test_field_size_limit(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "old = Csv.field_size_limit()\n"
        "old.print()\n"
        "Csv.field_size_limit(10).print()\n"
        "Csv.field_size_limit().print()\n"
        "Csv.field_size_limit(old)\n"
    )
    assert _printed(source, capsys) == f"{csv.field_size_limit()}\n131072\n10\n"


def test_field_size_limit_refuses_a_str() -> None:
    assert (
        "TypeError: #field_size_limit's new_limit must be an int, got a str"
    ) in _refusal('Csv.field_size_limit("10")')


# --- Sniffer ---


def test_sniffer_guesses_a_dialect(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "s = Csv.Sniffer()\n"
        's.sniff("a;b\\n1;2\\n").delimiter.print()\n'
        's.sniff("a;b|c\\n", delimiters="|").delimiter.print()\n'
        's.has_header("name,age\\nAna,3\\n").print()\n'
        "s.preferred.repr().print()\n"
    )
    assert _printed(source, capsys) == (f";\n|\nTrue\n{csv.Sniffer().preferred!r}\n")


def test_sniffer_refusals() -> None:
    assert "Error: Could not determine delimiter" in _refusal('Csv.Sniffer().sniff("")')
    assert "TypeError: #sniff's sample must be a str, got an int" in _refusal(
        "Csv.Sniffer().sniff(1)"
    )


def test_a_dialect_in_a_list_shows_its_settings(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("[Csv.excel()].repr().print()", capsys) == "[excel()]\n"


# --- with a File ---


def test_csv_reads_and_writes_a_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "people.csv"
    source = (
        f"p = Path({str(target)!r})\n"
        'With(lambda: p.open("w", newline="")).do(\n'
        '    lambda f: Csv.writer(f).writerows([["name", "city"], ["Ana", "Rio, RJ"]])\n'
        ")\n"
        'With(lambda: p.open(newline="")).do(\n'
        "    lambda f: Csv.DictReader(f).do(lambda row: row.repr().print())\n"
        ")\n"
    )
    assert _printed(source, capsys) == "{'name': 'Ana', 'city': 'Rio, RJ'}\n"
    assert target.read_bytes() == b'name,city\r\nAna,"Rio, RJ"\r\n'


def test_a_file_opened_in_binary_mode_is_refused(tmp_path: pathlib.Path) -> None:
    target = tmp_path / "data.csv"
    target.write_text("a,b\n")
    source = f'With(lambda: Path({str(target)!r}).open("rb")).do(lambda f: Csv.reader(f).next())'
    assert (
        "TypeError: #reader reads lines of str, got a bytes — open the file in text mode"
    ) in _refusal(source)


def test_a_text_is_a_row_of_its_letters(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "out = Io.StringIO()\n"
        "Csv.writer(out).writerow('ab')\n"
        "Csv.writer(out).writerows(['cd'])\n"
        "out.getvalue().repr().print()\n"
    )
    assert _printed(source, capsys) == "'a,b\\r\\nc,d\\r\\n'\n"


def test_no_quotechar_quotes_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Csv.reader(['a,\"b\"'], quotechar=None).do(lambda row: row.repr().print())\n"
        "Csv.writer(Io.StringIO(), quotechar=None).dialect.quoting.print()\n"
    )
    assert _printed(source, capsys) == "['a', '\"b\"']\n3\n"
