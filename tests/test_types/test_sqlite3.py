import gc
import sqlite3
import sys
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._descriptor import message
from poop.types._selectors import is_message
from poop.types.sqlite3_ import Sqlite3, _int_answer
from poop.types.string import Str

if TYPE_CHECKING:
    import pathlib

# A table every program below starts from.
_SETUP = """
conn = Sqlite3.connect(":memory:")
conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT, score REAL, data BLOB)")
conn.executemany(
    "INSERT INTO t (name, score, data) VALUES (?, ?, ?)",
    [("ana", 9.5, b"\\x01\\x02"), ("bia", 7, None)],
)
conn.commit()
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_SETUP + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_SETUP + source)
    return str(exc_info.value)


# --- the module ---


# `PrepareProtocol` is `__conform__`'s protocol, and a program cannot define
# `__conform__`; `adapt`, `adapters`, `converters` and the submodules
# (`dbapi2`, `datetime`, `time`, `collections`, and `dump`, which `iterdump`
# imports) are undocumented internals.
_LEFT_OUT = {
    "PrepareProtocol",
    "adapt",
    "adapters",
    "converters",
    "dbapi2",
    "datetime",
    "time",
    "collections",
    "dump",
}


def test_sqlite3_mirrors_every_public_name_of_the_module() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    public = {name for name in dir(sqlite3) if not name.startswith("_")}
    mirrored = {name for name in dir(Sqlite3) if not name.startswith("_")}
    assert public - _LEFT_OUT <= mirrored
    assert not _LEFT_OUT & mirrored


def test_every_function_is_a_message() -> None:
    functions = {"connect", "complete_statement", "enable_callback_tracebacks"}
    functions |= {"register_adapter", "register_converter"}
    functions |= {"DateFromTicks", "TimeFromTicks", "TimestampFromTicks"}
    messages = {
        name
        for name in vars(Sqlite3)
        if is_message(name) and isinstance(vars(Sqlite3)[name], message)
    }
    assert messages == functions


def test_sqlite3_is_named_sqlite3(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Sqlite3.name().print()", capsys) == "Sqlite3\n"


def test_sqlite3_has_no_instances() -> None:
    assert (
        "TypeError: Sqlite3 has no instances — send its functions to the "
        'class, as in Sqlite3.connect(":memory:")'
    ) in _refusal("Sqlite3()")


def test_shadowing_sqlite3_is_refused() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Sqlite3 = 1")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Sqlite3.apilevel", "2.0"),
        ("Sqlite3.paramstyle", "qmark"),
        ("Sqlite3.threadsafety", str(sqlite3.threadsafety)),
        ("Sqlite3.sqlite_version", sqlite3.sqlite_version),
        ("Sqlite3.sqlite_version_info.at(0)", "3"),
        ("Sqlite3.SQLITE_OK", "0"),
        ("Sqlite3.SQLITE_DENY", "1"),
        ("Sqlite3.PARSE_DECLTYPES", "1"),
        ("Sqlite3.LEGACY_TRANSACTION_CONTROL", "-1"),
        ("Sqlite3.SQLITE_KEYWORDS.includes('SELECT')", "True"),
    ],
)
def test_a_constant_is_an_attribute(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == f"{expected}\n"


def test_complete_statement(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'Sqlite3.complete_statement("SELECT 1;").print()\n'
        'Sqlite3.complete_statement("SELECT 1").print()',
        capsys,
    )
    assert out == "True\nFalse\n"


def test_the_dbapi_constructors_answer_poop_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "Sqlite3.Date(2026, 12, 8).print()\n"
        "Sqlite3.Timestamp(2026, 12, 8, 1, 2).print()\n"
        "Sqlite3.Time(1, 2).print()\n"
        "Sqlite3.DateFromTicks(0).is_instance(Date).print()\n"
        "Sqlite3.TimeFromTicks(0.5).is_instance(Time).print()\n"
        "Sqlite3.TimestampFromTicks(0).is_instance(DateTime).print()\n"
        'bytes(Sqlite3.Binary(b"ab")).print()',
        capsys,
    )
    assert out == (
        "2026-12-08\n2026-12-08 01:02:00\n01:02:00\nTrue\nTrue\nTrue\nb'ab'\n"
    )


def test_ticks_must_be_a_number() -> None:
    assert "#DateFromTicks's ticks must be a number, got a str" in _refusal(
        'Sqlite3.DateFromTicks("0")'
    )


# --- connecting ---


def test_a_file_database_is_written_to_the_disk(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    db = tmp_path / "app.db"
    out = _printed(
        f'd = Sqlite3.connect(Path("{db}"))\n'
        'd.execute("CREATE TABLE x (a)")\n'
        'd.execute("INSERT INTO x VALUES (42)")\n'
        "d.commit()\n"
        "d.close()\n"
        f'e = Sqlite3.connect("{db}")\n'
        'e.execute("SELECT a FROM x").fetchone().repr().print()\n'
        "e.close()",
        capsys,
    )
    assert out == "(42,)\n"
    assert db.exists()


def test_connect_takes_sqlite3s_keywords(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'c = Sqlite3.connect(":memory:", timeout=1, detect_types=0, '
        "isolation_level=None, check_same_thread=False, cached_statements=8, "
        "uri=False)\n"
        "c.isolation_level.print()\n"
        'c.execute("SELECT 1")\n'
        "c.in_transaction.print()\n"
        'u = Sqlite3.connect("file:mem?mode=memory", uri=True, autocommit=True)\n'
        "u.autocommit.print()",
        capsys,
    )
    assert out == "None\nFalse\nTrue\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "Sqlite3.connect(5)",
            "#connect's database must be a str, a bytes or a path, got an int",
        ),
        (
            'Sqlite3.connect(":memory:", timeout="x")',
            "#connect's timeout must be a number, got a str",
        ),
        (
            'Sqlite3.connect(":memory:", isolation_level=1)',
            "#connect's isolation_level must be a str, got an int",
        ),
        (
            'Sqlite3.connect(":memory:", autocommit=5)',
            "autocommit must be True, False, or Sqlite3.LEGACY_TRANSACTION_CONTROL",
        ),
        (
            'Sqlite3.connect(":memory:", isolation_level="NOPE")',
            "isolation_level string must be '', 'DEFERRED', 'IMMEDIATE', or "
            "'EXCLUSIVE'",
        ),
    ],
)
def test_connect_refuses_a_wrong_argument(source: str, expected: str) -> None:
    assert expected in _refusal(source)


# --- running statements ---


def test_rows_come_back_as_poop_values(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'rows = conn.execute("SELECT * FROM t").fetchall()\n'
        "rows.print()\n"
        "rows.at(0).at(1).upper().print()\n"
        "rows.at(1).at(3).is_none().print()",
        capsys,
    )
    assert out == "(1, 'ana', 9.5, b'\\x01\\x02') (2, 'bia', 7.0, None)\nANA\nTrue\n"


def test_named_parameters_take_a_dict(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'conn.execute("SELECT name FROM t WHERE score > :min", {"min": 8})'
        ".fetchone().repr().print()",
        capsys,
    )
    assert out == "('ana',)\n"


def test_a_cursor_is_walked_by_collection_messages(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'list(conn.execute("SELECT name FROM t").map(lambda row: row.at(0))).print()\n'
        'conn.execute("SELECT name FROM t").do(lambda row: row.repr().print())\n'
        'cur = conn.execute("SELECT id FROM t")\n'
        "cur.next().repr().print()\n"
        "cur.iter().is_identical(cur).print()",
        capsys,
    )
    assert out == "ana bia\n('ana',)\n('bia',)\n(1,)\nTrue\n"


def test_fetchmany_reads_arraysize_rows(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'cur = conn.execute("SELECT id FROM t")\n'
        "cur.arraysize.print()\n"
        "cur.fetchmany().print()\n"
        "cur.arraysize = 5\n"
        "cur.fetchmany().print()\n"
        "cur.fetchone().repr().print()\n"
        'conn.execute("SELECT id FROM t").fetchmany(2).len().print()',
        capsys,
    )
    assert out == "1\n(1,)\n(2,)\nNone\n2\n"


def test_a_cursor_answers_its_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "cur = conn.cursor()\n"
        "cur.description.print()\n"
        "cur.lastrowid.print()\n"
        "cur.execute(\"INSERT INTO t (name) VALUES ('cid')\")\n"
        "cur.lastrowid.print()\n"
        "cur.rowcount.print()\n"
        'cur.execute("SELECT id, name FROM t").description.at(1).at(0).print()\n'
        "cur.connection.is_identical(conn).print()\n"
        "cur.setinputsizes([1])\n"
        "cur.setoutputsize(1)\n"
        "cur.close()",
        capsys,
    )
    assert out == "None\nNone\n3\n1\nname\nTrue\n"


def test_executescript_runs_several_statements(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'conn.executescript("CREATE TABLE u (a); INSERT INTO u VALUES (1);")\n'
        'conn.cursor().executescript("INSERT INTO u VALUES (2);")\n'
        'conn.execute("SELECT count(*) FROM u").fetchone().at(0).print()',
        capsys,
    )
    assert out == "2\n"


def test_parameters_cross_as_their_natives(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'conn.execute("SELECT ?, ?, ?, ?, ?", (True, 1.5, None, bytearray(b"a"), '
        'memoryview(b"b"))).fetchone().repr().print()',
        capsys,
    )
    assert out == "(1, 1.5, None, b'a', b'b')\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            'conn.execute("SELECT ?", 5)',
            "#execute's parameters must be a tuple, a list or a dict, got an int",
        ),
        ("conn.execute(5)", "#execute's sql must be a str, got an int"),
        (
            'conn.executemany("SELECT ?", 5)',
            "#executemany's parameters must be a collection, got an int",
        ),
        ('conn.execute("SELECT ?", ([1],))', "type 'list' is not supported"),
        ('conn.execute("SELECT ?", (1, 2))', "Incorrect number of bindings supplied"),
    ],
)
def test_a_wrong_statement_is_refused(source: str, expected: str) -> None:
    assert expected in _refusal(source)


# --- errors ---


def test_sqlites_errors_are_caught_by_their_mirrors(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'Try(lambda: conn.execute("SELECT * FROM nope"))'
        ".except_(Sqlite3.OperationalError, lambda e: e.message().print()).run()\n"
        'Try(lambda: conn.execute("INSERT INTO t (id) VALUES (1)"))'
        ".except_(conn.IntegrityError, lambda e: e.sqlite_errorname.print()).run()\n"
        'Try(lambda: conn.execute("INSERT INTO t (id) VALUES (1)"))'
        ".except_(Sqlite3.DatabaseError, lambda e: e.sqlite_errorcode.print()).run()\n"
        'Try(lambda: conn.execute("SELECT * FROM nope"))'
        ".except_(Sqlite3.Error, lambda e: e.kind().name().print()).run()\n"
        "Sqlite3.Warning.is_subclass(Exception).print()\n"
        "Sqlite3.NotSupportedError.is_subclass(Sqlite3.DatabaseError).print()\n"
        "Sqlite3.InterfaceError.is_subclass(Sqlite3.Error).print()",
        capsys,
    )
    assert out == (
        "no such table: nope\nSQLITE_CONSTRAINT_PRIMARYKEY\n1555\n"
        "OperationalError\nTrue\nTrue\nTrue\n"
    )


def test_a_closed_connection_is_refused() -> None:
    assert "ProgrammingError: Cannot operate on a closed database." in _refusal(
        'conn.close()\nconn.execute("SELECT 1")'
    )


# --- transactions and `With` ---


def test_with_commits_on_success_and_rolls_back_on_failure(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "With(lambda: conn).do(lambda c: c.execute(\"INSERT INTO t (name) VALUES ('ok')\"))\n"
        "conn.in_transaction.print()\n"
        "Try(lambda: With(lambda: conn).do(lambda c: [\n"
        "    c.execute(\"INSERT INTO t (name) VALUES ('no')\"),\n"
        "    1 / 0,\n"
        "])).except_(ZeroDivisionError, lambda e: None).run()\n"
        'conn.execute("SELECT name FROM t WHERE id > 2").fetchall().print()\n'
        'conn.execute("SELECT 1").fetchone().repr().print()',
        capsys,
    )
    assert out == "False\n('ok',)\n(1,)\n"


def test_commit_and_rollback(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "conn.execute(\"INSERT INTO t (name) VALUES ('x')\")\n"
        "conn.in_transaction.print()\n"
        "conn.rollback()\n"
        'conn.execute("SELECT count(*) FROM t").fetchone().repr().print()\n'
        "conn.total_changes.print()\n"
        "conn.interrupt()",
        capsys,
    )
    assert out == "True\n(2,)\n3\n"


def test_the_transaction_settings_are_assignable(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "conn.isolation_level.print()\n"
        "conn.isolation_level = None\n"
        "conn.isolation_level.print()\n"
        'conn.isolation_level = "IMMEDIATE"\n'
        "conn.autocommit.print()\n"
        "conn.autocommit = False\n"
        "conn.autocommit.print()\n"
        "conn.in_transaction.print()\n"
        "conn.autocommit = Sqlite3.LEGACY_TRANSACTION_CONTROL\n"
        "conn.autocommit.print()",
        capsys,
    )
    assert out == "\nNone\n-1\nFalse\nTrue\n-1\n"


def test_a_read_only_attribute_refuses_an_assignment() -> None:
    assert "Connection computes #in_transaction" in _refusal(
        "conn.in_transaction = True"
    )


# --- rows ---


def test_a_row_is_read_by_name_or_position(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "conn.row_factory = Sqlite3.Row\n"
        "conn.row_factory.is_identical(Sqlite3.Row).print()\n"
        'row = conn.execute("SELECT id, name FROM t").fetchone()\n'
        'row.at("NAME").print()\n'
        "row.at(0).print()\n"
        "row.at(-1).print()\n"
        "row.keys().print()\n"
        "row.len().print()\n"
        "list(row.map(lambda v: v.repr())).print()\n"
        "row.print()\n"
        '(row == conn.execute("SELECT id, name FROM t").fetchone()).print()\n'
        "(row.hash() == row.hash()).print()\n"
        "conn.cursor().row_factory.is_identical(Sqlite3.Row).print()",
        capsys,
    )
    assert out == (
        "True\nana\n1\nana\nid name\n2\n1 'ana'\n(1, 'ana')\nTrue\nTrue\nTrue\n"
    )


def test_a_row_is_built_from_a_cursor_and_a_tuple(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'cur = conn.execute("SELECT 1 AS a")\nSqlite3.Row(cur, (5,)).at("a").print()',
        capsys,
    )
    assert out == "5\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('row.at("nope")', "IndexError: Row has no key 'nope'"),
        ("row.at(9)", "IndexError: Row has no element at 9"),
        ("row.at(1.5)", "#at's key must be an int or a str, got a float"),
        ("Sqlite3.Row(1, (1,))", "#Row's cursor must be a Cursor, got an int"),
        ("Sqlite3.Row(conn.cursor(), [1])", "#Row's data must be a tuple, got a list"),
    ],
)
def test_a_row_refuses_a_wrong_key(source: str, expected: str) -> None:
    assert expected in _refusal(
        "conn.row_factory = Sqlite3.Row\n"
        'row = conn.execute("SELECT id, name FROM t").fetchone()\n' + source
    )


def test_a_block_is_a_row_factory(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "conn.row_factory = lambda cursor, row: dict(\n"
        "    cursor.description.map(lambda d: d.at(0)).zip(row)\n"
        ")\n"
        'conn.execute("SELECT id, name FROM t").fetchone().repr().print()\n'
        "cur = conn.cursor()\n"
        "cur.row_factory = lambda cursor, row: row.at(1)\n"
        'cur.execute("SELECT id, name FROM t").fetchall().print()\n'
        "cur.row_factory = None\n"
        "cur.row_factory.print()\n"
        "conn.row_factory = None\n"
        'conn.execute("SELECT id FROM t").fetchone().repr().print()',
        capsys,
    )
    assert out == "{'id': 1, 'name': 'ana'}\nana bia\nNone\n(1,)\n"


def test_a_row_factory_must_be_a_block() -> None:
    assert "#row_factory expects a block, Sqlite3.Row or none, got an int" in _refusal(
        "conn.row_factory = 5"
    )


def test_text_factory(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "conn.text_factory.is_identical(str).print()\n"
        "conn.text_factory = bytes\n"
        'conn.execute("SELECT name FROM t").fetchone().repr().print()\n'
        "conn.text_factory = lambda data: data.decode().upper()\n"
        'conn.execute("SELECT name FROM t").fetchone().repr().print()\n'
        "conn.text_factory = str\n"
        'conn.execute("SELECT name FROM t").fetchone().repr().print()',
        capsys,
    )
    assert out == "True\n(b'ana',)\n('ANA',)\n('ana',)\n"


# --- the program's own SQL ---


def test_a_block_is_a_sql_function(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'conn.create_function("double", 1, lambda x: x * 2, deterministic=True)\n'
        'conn.execute("SELECT double(score) FROM t").fetchall().print()\n'
        'conn.create_function("shout", 1, lambda s: s.upper())\n'
        "conn.execute(\"SELECT shout('a')\").fetchone().repr().print()\n"
        'conn.create_function("double", 1, None)',
        capsys,
    )
    assert out == "(19.0,) (14.0,)\n('A',)\n"


def test_a_sql_function_answering_a_list_fails_the_statement() -> None:
    assert "user-defined function raised exception" in _refusal(
        'conn.create_function("bad", 0, lambda: [1])\nconn.execute("SELECT bad()")'
    )


def test_callback_tracebacks_report_a_failing_sql_function(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    reported: list[str] = []
    monkeypatch.setattr(
        sys, "unraisablehook", lambda u: reported.append(type(u.exc_value).__name__)
    )
    source = """
conn.create_function("bad", 0, lambda: 1 / 0)
Sqlite3.enable_callback_tracebacks(True).print()
Try(lambda: conn.execute("SELECT bad()")).except_(Sqlite3.OperationalError, lambda e: e.message().print()).run()
Sqlite3.enable_callback_tracebacks(False).print()
Try(lambda: conn.execute("SELECT bad()")).except_(Sqlite3.OperationalError, lambda e: e.message().print()).run()
"""
    try:
        out = _printed(source, capsys)
    finally:
        sqlite3.enable_callback_tracebacks(False)
    assert out == ("None\nuser-defined function raised exception\n" * 2)
    assert reported == ["ZeroDivisionError"]


def test_a_sql_function_needs_a_block() -> None:
    assert "#create_function expects a block or none, got an int" in _refusal(
        'conn.create_function("f", 1, 5)'
    )


_AGGREGATE = """
class Total:
    def __init__(self):
        self.n = 0
    def step(self, value):
        self.n = self.n + value
    def inverse(self, value):
        self.n = self.n - value
    def value(self):
        return self.n
    def finalize(self):
        return self.n
"""


def test_a_class_is_an_aggregate(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        _AGGREGATE + 'conn.create_aggregate("total2", 1, Total)\n'
        'conn.execute("SELECT total2(score) FROM t").fetchone().repr().print()\n'
        'conn.create_aggregate("total2", 1, None)',
        capsys,
    )
    assert out == "(16.5,)\n"


def test_a_class_is_a_window_function(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        _AGGREGATE + 'conn.create_window_function("running", 1, Total)\n'
        'conn.execute("SELECT running(id) OVER (ORDER BY id ROWS BETWEEN 1 '
        'PRECEDING AND CURRENT ROW) FROM t").fetchall().print()\n'
        'conn.create_window_function("running", 1, None)',
        capsys,
    )
    assert out == "(1,) (3,)\n"


def test_a_window_function_takes_back_a_row_leaving_the_frame(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # A third row moves the first out of the two-row frame: `inverse` is sent.
    out = _printed(
        _AGGREGATE + "conn.execute(\"INSERT INTO t (name) VALUES ('cai')\")\n"
        'conn.create_window_function("running", 1, Total)\n'
        'conn.execute("SELECT running(id) OVER (ORDER BY id ROWS BETWEEN 1 '
        'PRECEDING AND CURRENT ROW) FROM t").fetchall().print()\n',
        capsys,
    )
    assert out == "(1,) (3,) (5,)\n"


def test_an_aggregate_must_be_a_class() -> None:
    assert "#create_aggregate's aggregate_class must be a class, got an int" in (
        _refusal('conn.create_aggregate("x", 1, 5)')
    )


def test_a_block_is_a_collation(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'conn.create_collation("reverse", lambda a, b: (b > a).if_true_if_false('
        "lambda: 1, lambda: (a == b).if_true_if_false(lambda: 0, lambda: -1)))\n"
        'conn.execute("SELECT name FROM t ORDER BY name COLLATE reverse")'
        ".fetchall().print()\n"
        'conn.create_collation("reverse", None)',
        capsys,
    )
    assert out == "('bia',) ('ana',)\n"


def test_a_collation_must_answer_an_int() -> None:
    # SQLite swallows what a collation raises, so the refusal is read here.
    compare = _int_answer(lambda _a, _b: Str("x"), "the collation c")
    with pytest.raises(
        TypeError, match="the collation c must answer an int, got a str"
    ):
        compare("a", "b")


def test_an_authorizer_is_a_block(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "conn.set_authorizer(lambda action, table, column, db, source: "
        '(column == "data").if_true_if_false(lambda: Sqlite3.SQLITE_DENY, '
        "lambda: Sqlite3.SQLITE_OK))\n"
        'Try(lambda: conn.execute("SELECT data FROM t"))'
        ".except_(Sqlite3.DatabaseError, lambda e: e.message().print()).run()\n"
        "conn.set_authorizer(None)\n"
        'conn.execute("SELECT data FROM t WHERE id = 1").fetchone().repr().print()',
        capsys,
    )
    assert out == "access to t.data is prohibited\n(b'\\x01\\x02',)\n"


def test_a_progress_handler_can_abort(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "conn.set_progress_handler(lambda: True, 1)\n"
        'Try(lambda: conn.execute("SELECT * FROM t").fetchall())'
        ".except_(Sqlite3.OperationalError, lambda e: e.message().print()).run()\n"
        "conn.set_progress_handler(None, 1)",
        capsys,
    )
    assert out == "interrupted\n"


def test_a_trace_callback_sees_each_statement(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "conn.set_trace_callback(lambda sql: sql.print())\n"
        'conn.execute("SELECT 1")\n'
        "conn.set_trace_callback(None)\n"
        'conn.execute("SELECT 2")',
        capsys,
    )
    assert out == "SELECT 1\n"


def test_an_adapter_and_a_converter_cross_a_programs_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "class Point:\n"
        "    def __init__(self, x, y):\n"
        "        self.x = x\n"
        "        self.y = y\n"
        'Sqlite3.register_adapter(Point, lambda p: str(p.x) + ";" + str(p.y))\n'
        'Sqlite3.register_converter("point", lambda data: Point(*data.split(b";")'
        ".map(lambda n: int(n.decode()))))\n"
        'c = Sqlite3.connect(":memory:", detect_types=Sqlite3.PARSE_DECLTYPES)\n'
        'c.execute("CREATE TABLE p (at point)")\n'
        'c.execute("INSERT INTO p VALUES (?)", (Point(1, 2),))\n'
        'p = c.execute("SELECT at FROM p").fetchone().at(0)\n'
        "(p.x + p.y).print()",
        capsys,
    )
    assert out == "3\n"


def test_register_adapter_needs_a_class() -> None:
    assert "#register_adapter's type must be a class, got an int" in _refusal(
        "Sqlite3.register_adapter(1, lambda v: v)"
    )


# --- the database as a whole ---


def test_iterdump_answers_the_sql(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'conn.iterdump().next().print()\nlist(conn.iterdump(filter="t")).len().print()',
        capsys,
    )
    assert out == "BEGIN TRANSACTION;\n5\n"


def test_backup_copies_into_another_connection(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        'copy = Sqlite3.connect(":memory:")\n'
        "seen = []\n"
        "conn.backup(copy, pages=1, progress=lambda s, r, t: seen.append(t), "
        'name="main", sleep=0)\n'
        'copy.execute("SELECT count(*) FROM t").fetchone().repr().print()\n'
        "(seen.len() > 0).print()",
        capsys,
    )
    assert out == "(2,)\nTrue\n"


def test_backup_needs_a_connection() -> None:
    assert "#backup's target must be a Connection, got an int" in _refusal(
        "conn.backup(1)"
    )


def test_serialize_and_deserialize(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "data = conn.serialize()\n"
        'copy = Sqlite3.connect(":memory:")\n'
        "copy.deserialize(data)\n"
        'copy.execute("SELECT name FROM t").fetchall().print()\n'
        '(conn.serialize(name="main").len() == data.len()).print()\n'
        'copy.deserialize(data, name="main")',
        capsys,
    )
    assert out == "('ana',) ('bia',)\nTrue\n"


def test_limits_and_configuration(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "conn.setlimit(Sqlite3.SQLITE_LIMIT_ATTACHED, 1)\n"
        "conn.getlimit(Sqlite3.SQLITE_LIMIT_ATTACHED).print()\n"
        "conn.setconfig(Sqlite3.SQLITE_DBCONFIG_ENABLE_FKEY)\n"
        "conn.getconfig(Sqlite3.SQLITE_DBCONFIG_ENABLE_FKEY).print()\n"
        "conn.setconfig(Sqlite3.SQLITE_DBCONFIG_ENABLE_FKEY, False)\n"
        "conn.getconfig(Sqlite3.SQLITE_DBCONFIG_ENABLE_FKEY).print()",
        capsys,
    )
    assert out == "1\nTrue\nFalse\n"


def test_load_extension_is_left_out() -> None:
    assert "does not understand #load_extension" in _refusal('conn.load_extension("x")')


# --- blobs ---


def test_a_blob_reads_and_writes_in_place(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        'blob = conn.blobopen("t", "data", 1)\n'
        "blob.len().print()\n"
        "blob.at(1).print()\n"
        "blob.at_put(0, 9)\n"
        "blob.read().print()\n"
        "blob.tell().print()\n"
        "blob.seek(0)\n"
        "blob.read(1).print()\n"
        "blob.seek(-1, 2)\n"
        'blob.write(b"\\x07")\n'
        "blob.slice(0, 2).print()\n"
        "blob.slice(None, None, 2).print()\n"
        "blob.close()\n"
        'With(lambda: conn.blobopen("t", "data", 1, readonly=True, name="main"))'
        ".do(lambda b: b.read().print())",
        capsys,
    )
    assert out == ("2\n2\nb'\\t\\x02'\n2\nb'\\t'\nb'\\t\\x07'\nb'\\t'\nb'\\t\\x07'\n")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("blob.at(5)", "IndexError: Blob has no element at 5 — it has 2 elements"),
        ("blob.at_put(5, 1)", "IndexError: Blob has no element at 5"),
        ('blob.write("x")', "#write expects bytes, got a str"),
        ("blob.close()\nblob.read()", "Cannot operate on a closed blob."),
        ("blob.close()\nblob.at(0)", "Cannot operate on a closed blob."),
    ],
)
def test_a_blob_refuses(source: str, expected: str) -> None:
    assert expected in _refusal('blob = conn.blobopen("t", "data", 1)\n' + source)


# --- the objects a program cannot build ---


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "Sqlite3.Connection()",
            "Connection has no constructor — Sqlite3.connect answers one",
        ),
        ("Sqlite3.Cursor()", "Cursor has no constructor — a connection answers one"),
        ("Sqlite3.Blob()", "Blob has no constructor — a connection opens one"),
    ],
)
def test_the_objects_have_no_constructor(source: str, expected: str) -> None:
    assert expected in _refusal(source)


def test_the_objects_print_their_class(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "conn.print()\nconn.cursor().print()\n"
        'conn.blobopen("t", "data", 1).print()\nconn.iterdump().print()',
        capsys,
    )
    assert out == "<Connection>\n<Cursor>\n<Blob>\n<dump_iterator>\n"


def test_import_sqlite3_names_sqlite3() -> None:
    with pytest.raises(ValidationError, match="sqlite3 is already in scope as Sqlite3"):
        Interpreter().run_source("import sqlite3")


def test_a_collation_answers_a_bool(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
c = Sqlite3.connect(":memory:")
c.create_collation("down", lambda a, b: a < b)
c.execute(
    "select * from (select 'a' as q union select 'b') order by q collate down"
).fetchall().repr().print()
"""
    assert _printed(source, capsys) == "[('b',), ('a',)]\n"


def test_a_connection_left_open_is_warned_of_by_pythons_name() -> None:
    source = 'Warnings.simplefilter("always")\nSqlite3.connect(":memory:")\nNone\n'
    with pytest.warns(ResourceWarning, match=r"<sqlite3\.Connection object at"):
        Interpreter().run_source(source)
        gc.collect()
