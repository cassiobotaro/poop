import logging
import logging.config
import logging.handlers
import pickle
from typing import TYPE_CHECKING, Any

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._bridge import to_poop
from poop.types._selectors import is_message
from poop.types.logging_ import Logging
from poop.types.pickle_ import Pickle
from tests._servers import LineServer

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterator


@pytest.fixture(autouse=True)
def _fresh_logging() -> Iterator[None]:
    """`logging` as each test found it: a configuration changes it for all."""
    root, held = logging.getLogger(), logging.__dict__
    handlers, level = root.handlers[:], root.level
    named, listed = dict(held["_handlers"]), held["_handlerList"][:]
    off = {
        logger: logger.disabled
        for logger in root.manager.loggerDict.values()
        if isinstance(logger, logging.Logger)
    }
    # A configuration closes every handler `logging` still lists, and one that
    # another test left there may print as it closes.
    held["_handlerList"].clear()
    yield
    root.handlers[:] = handlers
    root.setLevel(level)
    held["_handlers"].update(named)
    held["_handlerList"][:] = listed
    for logger, disabled in off.items():
        logger.disabled = disabled


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _names(module: Any) -> set[str]:
    """What a module of Python's defines for a program, which lists it nowhere."""
    return {
        name
        for name, value in vars(module).items()
        if is_message(name)
        and (
            getattr(value, "__module__", None) == module.__name__
            or (name.isupper() and isinstance(value, int))
        )
    }


def test_handlers_mirrors_every_name_but_the_ones_left_out() -> None:
    left_out = {
        # It writes to Windows' own log.
        "NTEventLogHandler"
    }
    answered = {name for name in vars(Logging.handlers) if is_message(name)}
    assert answered | left_out == _names(logging.handlers)


def test_config_mirrors_every_name_but_the_ones_left_out() -> None:
    left_out = {
        # They run what a socket sends as a configuration (ADR 360).
        "listen",
        "stopListening",
        # The machinery `dictConfig` is written with.
        "BaseConfigurator",
        "ConvertingDict",
        "ConvertingList",
        "ConvertingMixin",
        "ConvertingTuple",
        "DictConfigurator",
        "dictConfigClass",
        "valid_ident",
        "RESET_ERROR",
    }
    answered = {name for name in vars(Logging.config) if is_message(name)}
    assert answered | left_out == _names(logging.config) | {"RESET_ERROR"}


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Logging.handlers()", "Logging.handlers has no instances"),
        ("Logging.config()", "Logging.config has no instances"),
        (
            "Logging.handlers.QueueHandler([])",
            "#QueueHandler's queue must be a queue, got a list",
        ),
        (
            'Logging.handlers.MemoryHandler(1, target="out")',
            "#MemoryHandler expects a handler, got a str",
        ),
        (
            "Logging.handlers.SysLogHandler(5)",
            "#SysLogHandler's address must be a str or a (host, port) tuple, got an int",
        ),
        (
            "Logging.handlers.BufferingHandler(1).buffer = 5",
            "#buffer must be a list, got an int",
        ),
        (
            'Logging.handlers.HTTPHandler("h", "/", method="PUT")',
            "ValueError: method must be GET or POST",
        ),
        ("Logging.config.dictConfig([])", "#dictConfig expects a dict, got a list"),
        (
            "Logging.config.fileConfig(5)",
            "#fileConfig's fname must be a str, a Path, a file or a parser, got an int",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


def test_a_failure_of_a_rotation_reports_the_program_s_frames(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
class Bad(Logging.handlers.RotatingFileHandler):
    def shouldRollover(self, record):
        return 1 / 0

log = Logging.getLogger("t.rotation")
log.propagate = False
log.addHandler(Bad("{tmp_path}/a.log"))
log.warning("lost")
log.handlers.clear()
"""
    Interpreter().run_source(source)
    err = capsys.readouterr().err
    assert "ZeroDivisionError" in err
    assert "logging/handlers.py" not in err


def test_a_failure_on_the_listener_s_thread_reaches_the_program_s_hook(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Bad(Logging.handlers.QueueListener):
    def handle(self, record):
        return 1 / 0

q = Queue.Queue()
q.put(Logging.makeLogRecord({"msg": "m"}))
Bad(q).start()
Threading.enumerate().do(lambda t: t.is_identical(Threading.current_thread()).if_false(lambda: t.join(5)))
"""
    Interpreter().run_source(source)
    err = capsys.readouterr().err
    assert "ZeroDivisionError" in err
    assert "logging/handlers.py" not in err


def test_an_smtp_handler_mails_each_record(capsys: pytest.CaptureFixture[str]) -> None:
    received: list[str] = []

    def answer(line: str, session: Any) -> bytes:
        word = line.split(maxsplit=1)[0].upper()
        if word == "DATA":
            session.handler.wfile.write(b"354 go on\r\n")
            while (text := session.handler.rfile.readline()) != b".\r\n":
                received.append(text.decode().strip())
        return b"221 bye\r\n" if word == "QUIT" else b"250 ok\r\n"

    with LineServer(b"220 ready\r\n", answer) as server:
        source = f"""
class Mail(Logging.handlers.SMTPHandler):
    def getSubject(self, record):
        return super().getSubject(record) + " " + record.levelname

log = Logging.getLogger("t.mail")
log.propagate = False
h = Mail(("127.0.0.1", {server.port}), "a@x.org", ["b@x.org"], "trouble")
log.addHandler(h)
log.error("the disk is full")
(h.mailhost, h.toaddrs, h.subject, h.timeout).print()
log.handlers.clear()
"""
        out = _printed(source, capsys)
    assert out == "127.0.0.1 ['b@x.org'] trouble 5.0\n"
    assert "Subject: trouble ERROR" in received
    assert "the disk is full" in received


def test_an_http_handler_sends_the_fields_its_override_answers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    seen: list[str] = []

    def answer(line: str, session: Any) -> bytes:
        seen.append(line)
        while session.handler.rfile.readline().strip():
            pass
        return b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n"

    with LineServer(b"", answer) as server:
        source = f"""
class Brief(Logging.handlers.HTTPHandler):
    def mapLogRecord(self, record):
        fields = super().mapLogRecord(record)
        (fields.at("exc_info"), fields.at("levelname")).print()
        return {{"m": record.getMessage()}}
    def getConnection(self, host, secure):
        made = super().getConnection(host, secure)
        made.class_name().print()
        return made

log = Logging.getLogger("t.http")
log.propagate = False
h = Brief("127.0.0.1:{server.port}", "/log")
log.addHandler(h)
log.warning("a b")
log.handlers.clear()
"""
        out = _printed(source, capsys)
    assert out == "HTTPConnection\nNone WARNING\n"
    assert seen == ["GET /log?m=a+b HTTP/1.1"]


def test_a_socket_handler_that_cannot_connect_tries_later(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Down(Logging.handlers.SocketHandler):
    def makeSocket(self, timeout=1):
        "trying".print()
        return ConnectionRefusedError.raise_("down")

h = Down("127.0.0.1", 9)
h.closeOnError = True
h.emit(Logging.makeLogRecord({"msg": "m"}))
h.emit(Logging.makeLogRecord({"msg": "m"}))
(h.sock, h.retryTime.not_none()).print()
h.handleError(Logging.makeLogRecord({}))
h.close()
"""
    assert _printed(source, capsys) == "trying\nNone True\n"


@pytest.mark.parametrize(
    ("text", "cause"),
    [
        ("os.Nothing", "Cannot resolve 'os.Nothing': Os has no Nothing"),
        ("nowhere.Thing", "Cannot resolve 'nowhere.Thing': this program has no"),
        ("__main__._poop_int", "this program has no _poop_int in scope"),
        ("logging.StreamHandler.__init__", "Logging has no __init__"),
        ("builtins.eval", "Cannot resolve 'builtins.eval'"),
    ],
)
def test_a_text_names_only_what_a_program_has_in_scope(
    text: str, cause: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
Try(lambda: Logging.config.dictConfig(
    {{"version": 1, "handlers": {{"h": {{"class": "{text}"}}}}}}
)).except_(ValueError, lambda e: (e.message(), e.cause().message()).print()).run()
"""
    printed = _printed(source, capsys)
    assert printed.startswith("Unable to configure handler 'h' ")
    assert cause in printed


@pytest.mark.parametrize(
    ("args", "refusal"),
    [
        ("(open('x'),)", "cannot read \"open('x')\": an option holds literals"),
        ("(1 +", "cannot read '(1 +'"),
        ("(sys.modules,)", "Cannot resolve 'sys.modules'"),
    ],
)
def test_an_option_of_a_file_is_read_and_not_run(
    args: str, refusal: str, tmp_path: pathlib.Path
) -> None:
    (tmp_path / "a.ini").write_text(
        "[loggers]\nkeys=root\n[handlers]\nkeys=h\n[formatters]\nkeys=\n"
        f"[logger_root]\nhandlers=h\n[handler_h]\nclass=StreamHandler\nargs={args}\n",
        encoding="utf-8",
    )
    assert refusal in _refusal(f'Logging.config.fileConfig("{tmp_path}/a.ini")')


def test_a_file_is_read_from_a_path_or_an_open_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.ini").write_text(
        "[loggers]\nkeys=root\n[handlers]\nkeys=h\n[formatters]\nkeys=f\n"
        "[logger_root]\nhandlers=h\n[handler_h]\nclass=StreamHandler\nformatter=f\n"
        "args=(sys.stdout,)\nkwargs={}\n[formatter_f]\nclass=logging.Formatter\n"
        "format=%(who)s %(message)s\ndefaults={'who': 'me', 'n': [-1]}\n",
        encoding="utf-8",
    )
    source = f"""
path = Path("{tmp_path}/a.ini")
Logging.config.fileConfig(path)
Logging.warning("path")
With(lambda: path.open()).do(lambda f: Logging.config.fileConfig(f))
Logging.warning("file")
"""
    assert _printed(source, capsys) == "me path\nme file\n"


@pytest.mark.parametrize(
    ("text", "error"),
    [("[a]\nb", "is invalid"), ("[loggers]\nx=1", "KeyError")],
)
def test_a_file_that_configures_nothing_is_refused(
    text: str, error: str, tmp_path: pathlib.Path
) -> None:
    (tmp_path / "a.ini").write_text(text, encoding="utf-8")
    assert error in _refusal(f'Logging.config.fileConfig("{tmp_path}/a.ini")')


def test_a_configuration_builds_queues_and_reports_what_it_cannot_build(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class F(Logging.Formatter):
    def format(self, record):
        return "F " + super().format(record)

Logging.config.dictConfig({
    "version": 1,
    "formatters": {"f": {"class": "__main__.F", "format": "%(message)s", "validate": True}},
    "handlers": {
        "out": {"class": "logging.StreamHandler", "stream": Sys.stdout, "formatter": "f"},
        "q": {"class": "Logging.handlers.QueueHandler", "handlers": ["out"], "respect_handler_level": True},
        "q2": {"class": "logging.handlers.QueueHandler", "queue": "queue.Queue", "listener": "logging.handlers.QueueListener", "handlers": ["out"]},
    },
    "root": {"handlers": ["q"], "level": "INFO"},
})
q = Logging.getHandlerByName("q")
(q.listener.respect_handler_level, q.listener.handlers.len(), q.queue.class_name()).print()
q.listener.queue.is_identical(q.queue).print()
With(lambda: q.listener).do(lambda l: Logging.info("hi"))
q.listener = None
q.listener.print()
show = lambda conf: Try(lambda: Logging.config.dictConfig(conf)).except_(ValueError, lambda e: (e.message(), e.cause()).print()).run()
show({"version": 1, "handlers": {"h": {"class": "logging.StreamHandler", ".": {"__class__": 1}}}})
show({"version": 1, "handlers": {"h": {"class": "logging.StreamHandler", "filters": ["none"]}}})
show({"version": 1, "handlers": {"h": {"class": "logging.StreamHandler", "filters": [5]}}})
show({"version": 1, "handlers": {"h": {"class": 5}}})
show({"version": 1, "handlers": {"h": {"()": "logging.handlers.QueueHandler", "queue": 5}}})
"""
    unable = "Unable to configure handler 'h'"
    assert _printed(source, capsys).splitlines() == [
        "True 1 Queue",
        "True",
        "F hi",
        "None",
        f"{unable} ValueError: Not a name a program can assign: '__class__'",
        f"{unable} ValueError: Unable to add filter 'none'",
        f"{unable} ValueError: Unable to add filter 5",
        f"{unable} TypeError: a class is named by a str, got an int",
        f"{unable} TypeError: #QueueHandler's queue must be a queue, got an int",
    ]


def test_the_settings_of_a_handler_read_as_they_were_given(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
w = Logging.handlers.HTTPHandler("h", "/", secure=True, context=Ssl.create_default_context())
w.getConnection("h", True).class_name().print()
t = Logging.handlers.TimedRotatingFileHandler("{tmp_path}/t.log", when="S")
t.extMatch = Re.compile("a")
t.extMatch.print()
t.close()
s = Logging.handlers.SMTPHandler("h:1", "a", "b", "s", ("u", "p"), ())
(s.username, s.password, s.toaddrs, s.mailport, s.secure).print()
s.toaddrs.append("c")
s.toaddrs.print()
"""
    assert _printed(source, capsys).splitlines() == [
        "HTTPSConnection",
        "re.compile('a')",
        "u p ['b'] None ()",
        "b c",
    ]


def test_a_record_goes_through_pickle_and_python_reads_it() -> None:
    record = Logging.makeLogRecord(to_poop({"msg": "m %d", "args": (1,)}))
    data = Pickle.dumps(record)
    assert pickle.loads(bytes(data)).getMessage() == "m 1"  # noqa: S301 — written above
    back = Pickle.loads(data)
    assert isinstance(back, Logging.LogRecord)
    assert str(back.getMessage()) == "m 1"
