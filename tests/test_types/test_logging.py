import logging
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types.logging_ import Logging

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterator

# Every name of `logging.__all__` that `Logging` does not answer, each for a
# reason ADR 142 gives.
_LEFT_OUT = {
    # Deprecated since Python 3.3.
    "warn",
    # They swap `logging`'s own machinery for a program's class or factory.
    "getLoggerClass",
    "setLoggerClass",
    "getLogRecordFactory",
    "setLogRecordFactory",
    # Module state a program assigns, or the handler `logging` falls back on.
    "raiseExceptions",
    "lastResort",
    # POOP has no `warnings` module to capture.
    "captureWarnings",
    # Left for a later change.
    "BufferingFormatter",
}


@pytest.fixture(autouse=True)
def _fresh_root() -> Iterator[None]:
    """The root logger as each test found it: `basicConfig` changes it for all."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers[:]:
        if handler not in handlers:
            root.removeHandler(handler)
            handler.close()
    root.setLevel(level)
    logging.disable(logging.NOTSET)


def _run(source: str, capsys: pytest.CaptureFixture[str]) -> tuple[str, str]:
    Interpreter().run_source(source)
    captured = capsys.readouterr()
    return captured.out, captured.err


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _run(source, capsys)[0]


def _logged(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _run(source, capsys)[1]


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(
    send: str, capsys: pytest.CaptureFixture[str], kind: str = "TypeError"
) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_logging_mirrors_every_name_of_the_logging_module_but_the_ones_left_out() -> (
    None
):
    answered = {name for name in logging.__all__ if name in vars(Logging)}
    assert answered | _LEFT_OUT == set(logging.__all__)
    assert not answered & _LEFT_OUT
    assert "root" in vars(Logging)


def test_logging_has_no_instances() -> None:
    assert (
        "TypeError: Logging has no instances — send its functions to the class, "
        'as in Logging.getLogger("app")'
    ) in _refusal("Logging()")


def test_the_levels_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    source = "[Logging.DEBUG, Logging.INFO, Logging.WARNING, Logging.ERROR, Logging.CRITICAL, Logging.NOTSET].print()"
    assert _printed(source, capsys) == "10 20 30 40 50 0\n"


def test_a_logger_writes_through_basic_config(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(level=Logging.DEBUG, format="%(levelname)s %(name)s %(message)s", force=True)\n'
        'log = Logging.getLogger("t.basic")\n'
        'log.debug("x is %d", 5)\n'
        'log.info("%s and %s", "a", [1, 2])\n'
    )
    assert (
        _logged(source, capsys) == "DEBUG t.basic x is 5\nINFO t.basic a and [1, 2]\n"
    )


def test_the_module_functions_log_to_the_root(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(format="%(levelname)s:%(name)s:%(message)s", force=True)\n'
        'Logging.warning("careful")\n'
        'Logging.info("hidden")\n'
    )
    assert _logged(source, capsys) == "WARNING:root:careful\n"


def test_get_logger_answers_the_same_logger(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'a = Logging.getLogger("t.same")\n'
        'a.is_identical(Logging.getLogger("t.same")).print()\n'
        "a.parent.name.print()\n"
        'Logging.getLogger("t").getChild("same").is_identical(a).print()\n'
        "Logging.getLogger().is_identical(Logging.root).print()\n"
    )
    assert _printed(source, capsys) == "True\nroot\nTrue\nTrue\n"


def test_the_record_names_the_programs_line_and_method(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(format="%(lineno)d %(funcName)s %(message)s", force=True)\n'
        'log = Logging.getLogger("t.caller")\n'
        "class Job:\n"
        "    def run(self):\n"
        '        log.warning("in run")\n'
        "Job().run()\n"
        '[1].do(lambda x: log.warning("in a block"))\n'
    )
    assert _logged(source, capsys) == "5 run in run\n7 <block> in a block\n"


def test_exception_logs_the_programs_own_traceback(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(format="%(levelname)s %(message)s", force=True)\n'
        'log = Logging.getLogger("t.exc")\n'
        'Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: log.exception("failed")).run()\n'
    )
    logged = _logged(source, capsys)
    assert logged.startswith("ERROR failed\nTraceback (most recent call last):\n")
    assert logged.endswith("ZeroDivisionError: division by zero\n")
    assert "poop/types" not in logged


def test_exc_info_takes_a_caught_error(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Logging.basicConfig(format="%(message)s", force=True)\n'
        'Try(lambda: [].pop()).except_(IndexError, lambda e: Logging.error("no", exc_info=e)).run()\n'
    )
    assert _logged(source, capsys).endswith(
        "IndexError: list has no element to remove — it is empty\n"
    )


def test_a_logged_error_lists_its_notes(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Logging.basicConfig(format="%(message)s", force=True)\n'
        'e = ValueError("x")\n'
        'e.add_note("n")\n'
        'Logging.error("no", exc_info=e)\n'
    )
    assert _logged(source, capsys).endswith("ValueError: x\nn\n")


def test_a_programs_handler_overrides_emit(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class Shout(Logging.Handler):\n"
        "    def emit(self, record):\n"
        "        self.format(record).upper().print()\n"
        'log = Logging.getLogger("t.shout")\n'
        "log.propagate = False\n"
        "log.addHandler(Shout())\n"
        'log.warning("quiet %s", "please")\n'
        "log.handlers.print()\n"
    )
    assert _printed(source, capsys) == "QUIET PLEASE\n<Shout (NOTSET)>\n"


def test_a_programs_formatter_overrides_format(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Brackets(Logging.Formatter):\n"
        "    def format(self, record):\n"
        '        return "[" + super().format(record) + "]"\n'
        "h = Logging.StreamHandler()\n"
        "h.setFormatter(Brackets())\n"
        'log = Logging.getLogger("t.brackets")\n'
        "log.propagate = False\n"
        "log.addHandler(h)\n"
        'log.warning("hi")\n'
    )
    assert _logged(source, capsys) == "[hi]\n"


def test_a_block_filters_records(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "h = Logging.StreamHandler()\n"
        'log = Logging.getLogger("t.filter")\n'
        "log.propagate = False\n"
        "log.addHandler(h)\n"
        "keep = lambda r: r.levelno >= Logging.ERROR\n"
        "h.addFilter(keep)\n"
        'log.warning("dropped")\n'
        'log.error("kept")\n'
        "h.removeFilter(keep)\n"
        'log.warning("back")\n'
        'h.addFilter(Logging.Filter("other"))\n'
        'log.error("dropped by name")\n'
    )
    assert _logged(source, capsys) == "kept\nback\n"


def test_a_file_handler_writes_to_the_disk(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "app.log"
    source = (
        f'h = Logging.FileHandler(Path("{target}"), mode="w")\n'
        'h.setFormatter(Logging.Formatter("{levelname}|{message}", style="{"))\n'
        'log = Logging.getLogger("t.file")\n'
        "log.propagate = False\n"
        "log.addHandler(h)\n"
        'log.error("on disk")\n'
        "h.close()\n"
        "h.baseFilename.print()\n"
    )
    assert _printed(source, capsys) == f"{target}\n"
    assert target.read_text() == "ERROR|on disk\n"


def test_a_stream_handler_writes_to_an_open_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "out.log"
    source = (
        f'f = Path("{target}").open("w")\n'
        "h = Logging.StreamHandler(f)\n"
        'h.terminator = ";"\n'
        'log = Logging.getLogger("t.stream")\n'
        "log.propagate = False\n"
        "log.addHandler(h)\n"
        'log.warning("a")\n'
        'log.warning("b")\n'
        "f.close()\n"
    )
    _run(source, capsys)
    assert target.read_text() == "a;b;"


def test_levels_and_their_names(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'log = Logging.getLogger("t.levels")\n'
        'log.setLevel("ERROR")\n'
        "log.level.print()\n"
        "log.isEnabledFor(Logging.WARNING).print()\n"
        "log.getEffectiveLevel().print()\n"
        "Logging.getLevelName(Logging.INFO).print()\n"
        'Logging.getLevelNamesMapping().at("DEBUG").print()\n'
    )
    assert _printed(source, capsys) == "40\nFalse\n40\nINFO\n10\n"


def test_a_record_reads_its_fields_and_extra(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Keep(Logging.Handler):\n"
        "    def emit(self, record):\n"
        "        record.levelname.print()\n"
        "        record.getMessage().print()\n"
        "        record.user.print()\n"
        'log = Logging.getLogger("t.record")\n'
        "log.propagate = False\n"
        "log.addHandler(Keep())\n"
        'log.warning("hi %s", "you", extra={"user": "ana"})\n'
        'Logging.makeLogRecord({"msg": "made"}).getMessage().print()\n'
    )
    assert _printed(source, capsys) == "WARNING\nhi you\nana\nmade\n"


def test_disable_silences_every_logger(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Logging.basicConfig(format="%(message)s", force=True)\n'
        "Logging.disable(Logging.ERROR)\n"
        'Logging.error("hidden")\n'
        'Logging.critical("shown")\n'
    )
    assert _logged(source, capsys) == "shown\n"


def test_disable_takes_a_level_by_its_name(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Logging.basicConfig(format="%(message)s", force=True)\n'
        'Logging.disable("ERROR")\n'
        'Logging.error("hidden")\n'
        'Logging.critical("shown")\n'
        'Try(lambda: Logging.disable("LOUD")).except_(\n'
        "    ValueError, lambda e: Logging.critical(e)\n"
        ").run()\n"
    )
    assert _logged(source, capsys) == "shown\nValueError: Unknown level: 'LOUD'\n"


def test_a_wrong_kind_is_refused_in_poops_words(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught('Logging.getLogger("t").setLevel([1])', capsys) == (
        "#setLevel's level must be an int or a level name, got a list\n"
    )
    assert _caught('Logging.getLogger("t").addHandler(5)', capsys) == (
        "#addHandler expects a handler, got an int\n"
    )
    assert _caught("Logging.StreamHandler(5)", capsys) == (
        "#StreamHandler's stream must be a file, got an int — open one with "
        'Path("app.log").open("w")\n'
    )


def test_a_wrong_value_is_refused_in_loggings_words(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught('Logging.getLogger("t").setLevel("LOUD")', capsys, "ValueError")
        == "Unknown level: 'LOUD'\n"
    )
    assert (
        _caught("Logging.basicConfig(colour=1)", capsys, "ValueError")
        == "Unrecognised argument(s): colour\n"
    )


def test_the_base_handler_has_no_emit(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'r = Logging.makeLogRecord({"msg": "m"})\n'
        "Try(lambda: Logging.Handler().emit(r)).except_(NotImplementedError, "
        "lambda e: e.message().print()).run()\n"
    )
    assert (
        _printed(source, capsys) == "emit must be implemented by Handler subclasses\n"
    )


def test_import_logging_names_logging() -> None:
    with pytest.raises(ValidationError, match="logging is already in scope as Logging"):
        Interpreter().run_source("import logging")


def test_a_programs_filter_and_formatter_time(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class OnlyOdd(Logging.Filter):\n"
        "    def filter(self, record):\n"
        "        return record.args.at(0) % 2 == 1\n"
        "class Fixed(Logging.Formatter):\n"
        "    def formatTime(self, record, datefmt=None):\n"
        '        return "noon"\n'
        "h = Logging.StreamHandler()\n"
        'h.setFormatter(Fixed("%(asctime)s %(message)s"))\n'
        "h.addFilter(OnlyOdd())\n"
        'h.set_name("console")\n'
        'log = Logging.getLogger("t.odd")\n'
        "log.propagate = False\n"
        "log.addHandler(h)\n"
        '[1, 2, 3].do(lambda n: log.log(Logging.WARNING, "n=%d", n))\n'
        "h.name.print()\n"
        "h.formatter.datefmt.print()\n"
        "h.level.print()\n"
    )
    out, err = _run(source, capsys)
    assert err == "noon n=1\nnoon n=3\n"
    assert out == "console\nNone\n0\n"


def test_a_record_is_built_and_formatted(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'r = Logging.LogRecord("app", Logging.INFO, "app.py", 3, "hi %s", ("you",), None)\n'
        'f = Logging.Formatter("%(name)s:%(lineno)d:%(message)s", datefmt="%Y")\n'
        "f.format(r).print()\n"
        "f.usesTime().print()\n"
        "f.datefmt.print()\n"
        'f.datefmt = "%H"\n'
        "f.datefmt.print()\n"
        'r.msg = "bye %s"\n'
        "r.getMessage().print()\n"
        'Logging.Filter("app").filter(r).print()\n'
        'Logging.Filter("other").filter(r).print()\n'
    )
    assert _printed(source, capsys) == (
        "app:3:hi you\nFalse\n%Y\n%H\nbye you\nTrue\nFalse\n"
    )


def test_the_root_functions_and_handler_names(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(format="%(levelname)s %(message)s", force=True)\n'
        'Logging.critical("c")\n'
        'Logging.fatal("f")\n'
        'Logging.error("e")\n'
        'Logging.log(Logging.ERROR, "l")\n'
        'Logging.addLevelName(35, "NOTICE")\n'
        'Logging.log(35, "n")\n'
        'Logging.getLevelName("NOTICE").print()\n'
        "h = Logging.NullHandler()\n"
        'h.name = "quiet"\n'
        'Logging.getLogger("t.null").addHandler(h)\n'
        'Logging.getHandlerByName("quiet").is_identical(h).print()\n'
        'Logging.getHandlerNames().includes("quiet").print()\n'
        'Logging.getLogger("t.null").hasHandlers().print()\n'
    )
    out, err = _run(source, capsys)
    assert err == "CRITICAL c\nCRITICAL f\nERROR e\nERROR l\nNOTICE n\n"
    assert out == "35\nTrue\nTrue\nTrue\n"


@pytest.mark.parametrize(
    ("send", "field"),
    [
        (
            'Logging.Formatter("{msg.__init__.__globals__}", style="{")',
            "msg.__init__.__globals__",
        ),
        ('Logging.Formatter("{message:{msg.__class__}}", style="{")', "msg.__class__"),
        (
            'Logging.basicConfig(format="{msg.__init__}", style="{", force=True)',
            "msg.__init__",
        ),
    ],
)
def test_a_brace_field_reaching_an_attribute_or_an_item_is_refused(
    send: str, field: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # `str.format` walks `.` and `[` at runtime, so the `{` style would print
    # what a dunder holds; it is refused as `Str.format` refuses it.
    name = next(part for part in field.split(".") if part.startswith("_"))
    assert _caught(send, capsys, "ValueError") == (
        f"{{{field}}} is forbidden — {name} starts with _, and a format field "
        "reaches no name a program cannot send\n"
    )


def test_a_dot_that_reads_no_attribute_is_kept() -> None:
    # A dot outside a `{` field, or in a format spec, reads no attribute.
    Interpreter().run_source(
        'Logging.Formatter("%(name)s.%(message)s", style="%")\n'
        'Logging.Formatter("${name}.${message}", style="$")\n'
        'Logging.Formatter("{name}.{message:.5}", style="{")\n'
    )


def test_stacklevel_names_a_callers_line(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Logging.basicConfig(format="%(lineno)d %(message)s", force=True)\n'
        "class Alarm:\n"
        "    def warn(self, text):\n"
        '        Logging.getLogger("t.stack").warning(text, stacklevel=2)\n'
        'Alarm().warn("from line 5")\n'
    )
    assert _logged(source, capsys) == "5 from line 5\n"


def test_a_stacklevel_past_every_frame_still_logs(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(format="%(message)s", force=True)\n'
        'Logging.getLogger("t.far").warning("far", stacklevel=100000)\n'
    )
    assert _logged(source, capsys) == "far\n"


def test_the_handler_and_formatter_basic_config_made_are_wrapped(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(format="%(message)s", force=True)\n'
        "h = Logging.root.handlers.at(0)\n"
        "h.is_identical(Logging.root.handlers.at(0)).print()\n"
        "h.formatter.print()\n"
        "h.formatter.is_identical(h.formatter).print()\n"
        "h.formatter.repr().print()\n"
    )
    assert _printed(source, capsys) == (
        "True\n<Formatter '%(message)s'>\nTrue\n<Formatter '%(message)s'>\n"
    )


def test_exception_names_the_programs_method_in_the_traceback(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(format="%(levelname)s %(message)s", force=True)\n'
        "class Job:\n"
        "    def run(self):\n"
        "        return 1 / 0\n"
        "Try(lambda: Job().run()).except_(ZeroDivisionError, "
        'lambda e: Logging.exception("failed")).run()\n'
    )
    assert _logged(source, capsys) == (
        "ERROR failed\n"
        "Traceback (most recent call last):\n"
        '  File "<string>", line 5, in <block>\n'
        '  File "<string>", line 4, in run\n'
        "ZeroDivisionError: division by zero\n"
    )


def test_exc_info_takes_a_programs_error_or_false(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Boom(Exception):\n"
        "    pass\n"
        'Logging.basicConfig(format="%(message)s", force=True)\n'
        'Logging.error("with", exc_info=Boom("bad"))\n'
        'Logging.error("without", exc_info=False)\n'
    )
    assert _logged(source, capsys) == (
        "with\nTraceback (most recent call last):\nBoom: bad\nwithout\n"
    )


def test_asctime_follows_the_formatters_datefmt(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'r = Logging.LogRecord("app", Logging.INFO, "app.py", 3, "hi", None, None)\n'
        'f = Logging.Formatter("%(asctime)s|%(message)s", datefmt="fixed")\n'
        "f.format(r).print()\n"
        'f.formatTime(r, "given").print()\n'
        "f.usesTime().print()\n"
    )
    assert _printed(source, capsys) == "fixed|hi\ngiven\nTrue\n"


def test_a_formatter_with_defaults_fills_a_missing_field(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'r = Logging.LogRecord("app", Logging.INFO, "app.py", 3, "hi", None, None)\n'
        'Logging.Formatter("%(user)s %(message)s", defaults={"user": "ana"})'
        ".format(r).print()\n"
    )
    assert _printed(source, capsys) == "ana hi\n"


def test_a_cleared_exc_text_is_formatted_again_from_the_programs_frames(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Again(Logging.Handler):\n"
        "    def emit(self, record):\n"
        "        record.exc_text = None\n"
        "        self.format(record).print()\n"
        "h = Again()\n"
        'h.setFormatter(Logging.Formatter("%(message)s"))\n'
        'log = Logging.getLogger("t.again")\n'
        "log.propagate = False\n"
        "log.addHandler(h)\n"
        'Try(lambda: [].pop()).except_(IndexError, lambda e: log.exception("gone")).run()\n'
    )
    assert _printed(source, capsys) == (
        "gone\n"
        "Traceback (most recent call last):\n"
        '  File "<string>", line 10, in <block>\n'
        "IndexError: list has no element to remove — it is empty\n"
    )


def test_a_handlers_format_override_shapes_what_it_writes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Tag(Logging.StreamHandler):\n"
        "    def format(self, record):\n"
        '        return "tag:" + record.getMessage()\n'
        'log = Logging.getLogger("t.tag")\n'
        "log.propagate = False\n"
        "log.addHandler(Tag())\n"
        'log.warning("hi")\n'
    )
    assert _logged(source, capsys) == "tag:hi\n"


def test_a_format_override_answering_no_text_is_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Bad(Logging.Formatter):\n"
        "    def format(self, record):\n"
        "        return 5\n"
        "h = Logging.Handler()\n"
        "h.setFormatter(Bad())\n"
        'r = Logging.makeLogRecord({"msg": "m"})\n'
        "Try(lambda: h.format(r)).except_(TypeError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == "#format must answer a str, got an int\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        pytest.param(
            'Logging.LogRecord("a", 20, "a.py", 3, "m", None, "yes")',
            "LogRecord's exc_info must be None — a logger sets it from the "
            "exception being handled",
            id="record-exc-info",
        ),
        pytest.param(
            'Logging.LogRecord("a", 20, "a.py", "3", "m", None, None)',
            "#LogRecord's lineno must be an int, got a str",
            id="record-lineno",
        ),
        pytest.param(
            'Logging.LogRecord("a", 20, "a.py", 3, "m", [1], None)',
            "LogRecord's args must be a tuple or a dict, got a list",
            id="record-args",
        ),
        pytest.param(
            'Logging.getLogger("t").warning("m", stacklevel="2")',
            "#log's stacklevel must be an int, got a str",
            id="stacklevel",
        ),
        pytest.param(
            'Logging.getLogger("t").warning("m", extra=5)',
            "#log's extra must be a dict, got an int",
            id="extra",
        ),
        pytest.param(
            "Logging.makeLogRecord(5)",
            "#makeLogRecord expects a dict, got an int",
            id="make-log-record",
        ),
        pytest.param(
            'Logging.Formatter("%(message)s", defaults=5)',
            "#Formatter's defaults must be a dict, got an int",
            id="formatter-defaults",
        ),
        pytest.param(
            "Logging.basicConfig(handlers=5)",
            "#basicConfig's handlers must be a list of handlers, got an int",
            id="handlers-int",
        ),
        pytest.param(
            'Logging.basicConfig(handlers="h")',
            "#basicConfig's handlers must be a list of handlers, got a str",
            id="handlers-str",
        ),
    ],
)
def test_a_wrong_kind_of_argument_is_refused(
    send: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, capsys) == f"{message}\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        pytest.param(
            'Logging.Formatter(style="#")', "Style must be one of: $,%,{", id="style"
        ),
        pytest.param(
            'Logging.Formatter("{", style="{")',
            "invalid format: Single '{' encountered in format string",
            id="unreadable-brace-template",
        ),
    ],
)
def test_a_wrong_format_is_refused(
    send: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(send, capsys, "ValueError") == f"{message}\n"


def test_each_object_shows_itself(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "shown.log"
    source = (
        'r = Logging.LogRecord("app", 20, "app.py", 3, "hi %s", ("you",), None)\n'
        "r.repr().print()\n"
        'Logging.Filter("a").repr().print()\n'
        'Logging.getLogger("t.shown").repr().print()\n'
        "Logging.Handler().repr().print()\n"
        f'f = Path("{target}").open("w")\n'
        "Logging.StreamHandler(f).print()\n"
        "f.close()\n"
        f'h = Logging.FileHandler(Path("{target}"), delay=True)\n'
        "h.print()\n"
        "h.close()\n"
    )
    assert _printed(source, capsys) == (
        '<LogRecord: app, 20, app.py, 3, "hi %s">\n'
        "<Filter 'a'>\n"
        "<Logger t.shown (WARNING)>\n"
        "<Handler (NOTSET)>\n"
        f"<StreamHandler {target} (NOTSET)>\n"
        f"<FileHandler {target} (NOTSET)>\n"
    )


def test_a_handler_emits_handles_and_filters_a_record(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "handled.log"
    source = (
        f'f = Path("{target}").open("w")\n'
        "h = Logging.StreamHandler(f)\n"
        'r = Logging.makeLogRecord({"name": "app", "msg": "m"})\n'
        "h.emit(r)\n"
        "h.handle(r).getMessage().print()\n"
        "h.filter(r).getMessage().print()\n"
        'h.addFilter(Logging.Filter("other"))\n'
        "h.filter(r).print()\n"
        "h.handle(r).print()\n"
        "h.flush()\n"
        "f.close()\n"
    )
    assert _printed(source, capsys) == "m\nm\nFalse\nFalse\n"
    assert target.read_text() == "m\nm\n"


def test_a_logger_handles_filters_and_lets_go_of_a_handler(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'log = Logging.getLogger("t.kids")\n'
        "log.propagate = False\n"
        "h = Logging.StreamHandler()\n"
        "log.addHandler(h)\n"
        'r = Logging.makeLogRecord({"name": "t.kids", "msg": "direct", "levelno": 30})\n'
        "log.handle(r)\n"
        "log.filter(r).getMessage().print()\n"
        'log.addFilter(Logging.Filter("other"))\n'
        "log.filter(r).print()\n"
        "log.disabled = True\n"
        "log.disabled.print()\n"
        "log.disabled = False\n"
        "log.removeHandler(h)\n"
        "log.hasHandlers().print()\n"
        'child = Logging.getLogger("t.kids.a")\n'
        "log.getChildren().includes(child).print()\n"
    )
    out, err = _run(source, capsys)
    assert err == "direct\n"
    assert out == "direct\nFalse\nTrue\nFalse\nTrue\n"


def test_basic_config_takes_a_list_of_handlers_and_skips_none(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "listed.log"
    source = (
        f'f = Path("{target}").open("w")\n'
        "h = Logging.StreamHandler(f)\n"
        "Logging.basicConfig(handlers=[h], format=None, force=True)\n"
        'Logging.warning("via list")\n'
        "f.close()\n"
    )
    _run(source, capsys)
    assert target.read_text() == "WARNING:root:via list\n"


def test_debug_logs_to_the_root(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        'Logging.basicConfig(level=Logging.DEBUG, format="%(levelname)s %(message)s", force=True)\n'
        'Logging.debug("d %d", 1)\n'
    )
    assert _logged(source, capsys) == "DEBUG d 1\n"


def test_shutdown_flushes_and_closes_every_handler(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Only the handlers this test makes: `shutdown` closes every handler
    # `logging` has ever built, pytest's own included.
    monkeypatch.setattr(logging, "_handlerList", [])
    target = tmp_path / "shut.log"
    source = (
        f'h = Logging.FileHandler(Path("{target}"))\n'
        'log = Logging.getLogger("t.shut")\n'
        "log.propagate = False\n"
        "log.addHandler(h)\n"
        'log.error("before")\n'
        "Logging.shutdown()\n"
        "log.removeHandler(h)\n"
    )
    _run(source, capsys)
    assert target.read_text() == "before\n"


def _reported(
    source: str,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> str:
    """What `source` prints as failures, without pytest's handler, which raises them."""
    monkeypatch.setattr(logging.root, "handlers", [])
    Interpreter().run_source(source, "app.poop.py")
    return capsys.readouterr().err


def test_a_record_that_fails_to_format_names_the_programs_frames(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    source = (
        "class App(Object):\n"
        "    def run(self):\n"
        '        [1].do(lambda n: Logging.error("%d", "x"))\n'
        "App().run()"
    )
    assert _reported(source, capsys, monkeypatch) == (
        "--- Logging error ---\n"
        "TypeError: format argument 1: %d requires a real number, not str\n"
        "Call stack:\n"
        '  File "app.poop.py", line 4, in <module>\n'
        "    App().run()\n"
        "    ~~~~~~~~~^^\n"
        '  File "app.poop.py", line 3, in run\n'
        '    [1].do(lambda n: Logging.error("%d", "x"))\n'
        "    ~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n"
        '  File "app.poop.py", line 3, in <block>\n'
        '    [1].do(lambda n: Logging.error("%d", "x"))\n'
        "                     ~~~~~~~~~~~~~^^^^^^^^^^^\n"
        "Message: '%d'\n"
        "Arguments: ('x',)\n"
    )


def test_a_logger_with_no_handler_reports_a_failure_alike(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    source = 'Logging.getLogger("lone").warning("%d", "x")'
    err = _reported(source, capsys, monkeypatch)
    assert err.startswith("--- Logging error ---\nTypeError: ")
    assert err.count("  File ") == 1


def test_a_failing_formatter_is_reported_with_its_own_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Bad(Logging.Formatter):\n"
        "    def format(self, record):\n"
        "        return 1 / 0\n"
        "h = Logging.StreamHandler()\n"
        "h.setFormatter(Bad())\n"
        'l = Logging.getLogger("bad")\n'
        "l.propagate = False\n"
        "l.addHandler(h)\n"
        'l.error("boom")\n'
    )
    Interpreter().run_source(source, "app.poop.py")
    err = capsys.readouterr().err
    assert '  File "app.poop.py", line 3, in format\n    return 1 / 0\n' in err
    assert "ZeroDivisionError: " in err
    assert '  File "app.poop.py", line 9, in <module>\n' in err


def test_a_failure_on_a_thread_with_no_program_frame_names_the_record(
    capsys: pytest.CaptureFixture[str],
) -> None:
    record = logging.LogRecord("n", 40, "/a/app.py", 7, "%d", ("x",), None)
    handler = Logging.StreamHandler()
    handler._native.handle(record)
    err = capsys.readouterr().err
    assert "Logged from file app.py, line 7\n" in err


def test_arguments_that_cannot_be_shown_are_said_so(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    source = (
        "class Odd(Object):\n"
        "    def __repr__(self):\n"
        "        return 1 / 0\n"
        'Logging.error("%d", Odd())\n'
    )
    err = _reported(source, capsys, monkeypatch)
    assert "Unable to print the message and arguments" in err


def test_handle_error_outside_a_failure_prints_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "Logging.StreamHandler().handleError(Logging.makeLogRecord({}))"
    )
    assert capsys.readouterr().err == ""


def test_basic_config_writes_a_file_and_force_starts_again(
    tmp_path: pathlib.Path,
) -> None:
    Interpreter().run_source(
        f"""
a = Path({str(tmp_path)!r}) / "a.log"
b = Path({str(tmp_path)!r}) / "b.log"
Logging.basicConfig(filename=a, filemode="w", format="%(message)s", force=True)
Logging.warning("\\udc80 é")
Logging.basicConfig(filename=b, filemode="wb", force=True)
Logging.basicConfig(filename=a, force=True, encoding="ascii", format="%(message)s")
Logging.warning("é")
Logging.basicConfig(force=True, handlers=[Logging.NullHandler()])
"""
    )
    assert (tmp_path / "a.log").read_bytes() == b"\\udc80 \xc3\xa9\n\\xe9\n"
    assert (tmp_path / "b.log").exists()


def test_basic_config_takes_a_stream_or_a_filename() -> None:
    assert _refusal(
        'Logging.basicConfig(stream=Path("/dev/null").open("w"), '
        'filename="x", force=True)'
    ).startswith("ValueError: 'stream' and 'filename' should not be specified together")


def test_a_program_s_every_hook_is_the_one_logging_calls(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Stacked(Logging.Formatter):
    def formatStack(self, stack_info):
        return "stack of " + str(stack_info.splitlines().len() > 1)
class Closing(Logging.Handler):
    def emit(self, record):
        self.format(record).print()
    def close(self):
        "closed".print()
        super().close()
class Deep(Logging.Logger):
    def getEffectiveLevel(self):
        return Logging.DEBUG
handler = Closing()
handler.setFormatter(Stacked())
deep = Deep("deep")
deep.addHandler(handler)
deep.debug("here", stack_info=True)
Logging.basicConfig(handlers=[handler], force=True)
Logging.basicConfig(handlers=[Logging.NullHandler()], force=True)
"""
    assert _printed(source, capsys) == "here\nstack of True\nclosed\n"


def test_a_formatter_words_a_caught_exception_and_a_stack(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "f = Logging.Formatter()\n"
        "Try(lambda: 1 / 0).except_(\n"
        "    ZeroDivisionError, lambda e: f.formatException(e).splitlines().at(-1).print()\n"
        ").run()\n"
        "h = Logging.StreamHandler()\n"
        'l = Logging.Logger("stack")\n'
        "l.addHandler(h)\n"
        "[1].do(lambda n: l.error('here', stack_info=True, stacklevel=2))\n"
        "l.error('there', stack_info=True)\n"
    )
    Interpreter().run_source(source, "a.py")
    captured = capsys.readouterr()
    assert captured.out == "ZeroDivisionError: division by zero\n"
    assert captured.err == (
        "here\n"
        "Stack (most recent call last):\n"
        '  File "a.py", line 8, in <module>\n'
        "    [1].do(lambda n: l.error('here', stack_info=True, stacklevel=2))\n"
        "    ~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n"
        "there\n"
        "Stack (most recent call last):\n"
        '  File "a.py", line 9, in <module>\n'
        "    l.error('there', stack_info=True)\n"
        "    ~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^\n"
    )


def test_format_exception_takes_a_caught_exception() -> None:
    assert "#formatException expects a caught exception, got an int" in _refusal(
        "Logging.Formatter().formatException(1)"
    )


def test_a_repr_that_recurses_without_end_is_not_hidden(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    source = (
        "class Deep(Object):\n"
        "    def __repr__(self):\n"
        "        return self.repr()\n"
        'Logging.error("%d", Deep())\n'
    )
    with pytest.raises(ExecutionError, match="RecursionError"):
        _reported(source, capsys, monkeypatch)


# --- LoggerAdapter ---

_ADAPTED = (
    'Logging.basicConfig(level=Logging.INFO, format="%(user)s %(message)s", force=True)\n'
    'log = Logging.getLogger("adapted")\n'
    'ana = Logging.LoggerAdapter(log, {"user": "ana", "n": 1})\n'
)


@pytest.mark.parametrize(
    ("send", "written"),
    [
        ('ana.info("in %d", 5)', "ana in 5\n"),
        ('ana.debug("below the level")', ""),
        ('ana.warning("w")', "ana w\n"),
        ('ana.error("e")', "ana e\n"),
        ('ana.critical("c")', "ana c\n"),
        ('ana.log(Logging.INFO, "l")', "ana l\n"),
        ('ana.info("x", extra={"user": "bia"})', "ana x\n"),
        ('ana.merge_extra = True\nana.info("x", extra={"user": "bia"})', "bia x\n"),
        ('ana.merge_extra = True\nana.info("x")', "ana x\n"),
        ('ana.extra = {"user": "cid"}\nana.info("x")', "cid x\n"),
        (
            'Logging.LoggerAdapter(log, None, True).info("x", extra={"user": "bia"})',
            "bia x\n",
        ),
    ],
)
def test_an_adapter_adds_its_extra(
    send: str, written: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _logged(_ADAPTED + send, capsys) == written


def test_an_adapter_answers_for_its_logger(capsys: pytest.CaptureFixture[str]) -> None:
    source = _ADAPTED + (
        'ana.setLevel("ERROR")\n'
        "log.level.print()\n"
        "ana.getEffectiveLevel().print()\n"
        "ana.isEnabledFor(Logging.INFO).print()\n"
        "ana.hasHandlers().print()\n"
        "ana.name.print()\n"
        "ana.repr().print()\n"
        'log.setLevel("NOTSET")\n'
    )
    assert _printed(source, capsys) == (
        "40\n40\nFalse\nTrue\nadapted\n<LoggerAdapter adapted (ERROR)>\n"
    )


def test_a_record_through_two_adapters_names_the_program_s_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Logging.basicConfig(format="%(lineno)d %(funcName)s %(message)s", force=True)\n'
        'inner = Logging.LoggerAdapter(Logging.getLogger("adapted"))\n'
        "class A(object):\n"
        "    def run(self):\n"
        '        Logging.LoggerAdapter(inner).warning("here")\n'
        "A().run()\n"
    )
    assert _logged(source, capsys) == "5 run here\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            'Broken(log).info("x")',
            "#process must answer a (msg, kwargs) tuple, got an int",
        ),
        (
            'Logging.LoggerAdapter(log, 5).info("x")',
            "#log's extra must be a dict, got an int",
        ),
        ("ana.process(1, 2)", "#process's kwargs must be a dict, got an int"),
    ],
)
def test_an_adapter_s_refusals(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = (
        f"{_ADAPTED}"
        "class Broken(Logging.LoggerAdapter):\n"
        "    def process(self, msg, kwargs):\n"
        "        return 5\n"
        f"Try(lambda: {send}).except_(TypeError, lambda e: e.message().print()).run()"
    )
    assert _printed(source, capsys) == f"{sentence}\n"


def test_a_setting_assigned_to_the_class_reaches_the_handlers_made(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Joined(Logging.StreamHandler):
    terminator = "|"

s = Io.StringIO()
record = Logging.makeLogRecord({"msg": "m"})
handler = Joined(s)
handler.handle(record)
Joined.terminator = "?"
handler.handle(record)
Joined(s).handle(record)
handler.terminator = "!"
handler.handle(record)
(s.getvalue(), Joined.terminator, Logging.StreamHandler.terminator).print()
"""
    assert _printed(source, capsys) == "m|m?m?m! ? \n\n"


def test_a_record_refuses_what_is_no_exc_info() -> None:
    source = 'Logging.makeLogRecord({"msg": "m"}).exc_info = 5'
    assert "exc_info must be a caught exception or None, got an int" in _refusal(source)


def test_a_record_has_no_attribute_until_one_is_given() -> None:
    source = 'Logging.makeLogRecord({"msg": "m"}).nothing'
    assert "AttributeError: nothing" in _refusal(source)
    source = 'Logging.makeLogRecord({"msg": "m"}).del_attr("nothing")'
    assert "AttributeError" in _refusal(source)


def test_a_handlers_stream_is_the_one_the_program_gave(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "class Tagged(Logging.StreamHandler):\n"
        "    def emit(self, record):\n"
        '        self.stream.write("<" + self.format(record) + ">")\n'
        "s = Io.StringIO()\n"
        "t = Io.StringIO()\n"
        "h = Tagged(s)\n"
        'h.handle(Logging.makeLogRecord({"msg": "hey"}))\n'
        "s.getvalue().print()\n"
        "h.stream.is_identical(s).print()\n"
        "h.setStream(t).is_identical(s).print()\n"
        "h.setStream(t).print()\n"
        "h.stream = s\n"
        "h.stream.is_identical(s).print()\n"
    )
    assert capsys.readouterr().out == "<hey>\nTrue\nTrue\nNone\nTrue\n"


def test_a_file_handlers_stream_is_none_until_its_file_is_open(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "app.log")
    Interpreter().run_source(
        f"h = Logging.FileHandler({path!r}, delay=True)\n"
        "h.stream.print()\n"
        'h.emit(Logging.makeLogRecord({"msg": "x"}))\n'
        "h.stream.name.print()\n"
        "h.stream.is_identical(h.stream).print()\n"
        "h.close()\n"
        "h.stream.print()\n"
    )
    assert capsys.readouterr().out == f"None\n{path}\nTrue\nNone\n"


def test_exception_and_fatal_go_through_error_and_critical(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Told(Logging.Logger):\n"
        "    def error(self, msg, *args, **kwargs):\n"
        "        [msg, args, kwargs].repr().print()\n"
        "        return super().error(msg, *args, **kwargs)\n"
        "    def critical(self, msg, *args, **kwargs):\n"
        "        [msg, args, kwargs].repr().print()\n"
        't = Told("t")\n'
        "t.addHandler(Logging.StreamHandler())\n"
        't.exception("a %s", 1, stacklevel=1)\n'
        't.exception("b", exc_info=False)\n'
        't.fatal("c", extra={"d": 2})\n'
    )
    out, err = _run(source, capsys)
    assert out == (
        "['a %s', (1,), {'stacklevel': 1, 'exc_info': True}]\n"
        "['b', (), {'exc_info': False}]\n"
        "['c', (), {'extra': {'d': 2}}]\n"
    )
    assert err == "a 1\nNoneType: None\nb\n"


def test_exc_info_outside_a_handler_says_there_is_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Short(Logging.Formatter):\n"
        "    def formatException(self, ei):\n"
        "        return ei.repr() + super().formatException(ei)\n"
        "h = Logging.StreamHandler()\n"
        'log = Logging.Logger("t")\n'
        "log.addHandler(h)\n"
        'log.exception("a")\n'
        'log.error("b", exc_info=True)\n'
        'h.setFormatter(Short("%(message)s"))\n'
        'log.exception("c")\n'
    )
    assert _logged(source, capsys) == (
        "a\nNoneType: None\nb\nNoneType: None\nc\nNoneNoneType: None\n"
    )
