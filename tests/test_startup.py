"""A mirrored module is loaded by the program that names it, and by no other.

`doc/adr/0325-a-mirrored-module-is-loaded-by-the-program-that-names-it.md`
says why. The rest of the suite runs with every module loaded, so what depends
on which are is asked here, in a process of its own. Startup is guarded by what
is loaded, never by a timing (ADR 62).
"""

import json
import subprocess
import sys
import textwrap

import pytest

from tests._support import REPO_ROOT

# Runs each case in a fork of a process that has loaded `poop` and nothing a
# program names, so each one starts as a new interpreter does.
_EACH_ALONE = """
import json, os, sys, traceback
import poop

def alone(case):
    if (pid := os.fork()) == 0:
        status = 1
        try:
            check(case)
            status = 0
        except BaseException:
            traceback.print_exc()
        finally:
            sys.stderr.flush()
            os._exit(status)
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 0

def report(cases):
    print(json.dumps([str(case) for case in cases if not alone(case)]))
"""


def _python(source: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 — this suite's own interpreter
        [sys.executable, "-c", source],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=120,
        check=False,
    )


def _failing(script: str) -> list[str]:
    done = _python(_EACH_ALONE + textwrap.dedent(script))
    assert done.returncode == 0, done.stderr
    failing = json.loads(done.stdout)
    assert not failing, done.stderr
    return failing


def _poop(program: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 — this suite's own interpreter
        [sys.executable, "-m", "poop", "-c", textwrap.dedent(program)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=60,
        check=False,
    )


def test_a_program_that_names_no_module_loads_none() -> None:
    done = _python(
        "import sys, json, poop.cli\n"
        "from poop import Interpreter\n"
        "Interpreter().run_source('[1, 2].map(lambda x: x + 1).print()')\n"
        "print(json.dumps(sorted(sys.modules)))"
    )
    loaded = set(json.loads(done.stdout.splitlines()[-1]))
    heavy = {
        "asyncio",
        "concurrent.futures",
        "email",
        "http.client",
        "logging",
        "multiprocessing",
        "pygments",
        "sqlite3",
        "ssl",
        "unittest",
    }
    assert loaded & heavy == set()
    assert "poop.types.threading_" not in loaded
    assert "poop.repl" not in loaded


def test_a_program_loads_what_it_names_before_its_first_line() -> None:
    done = _python(
        "import sys\n"
        "from poop import Interpreter\n"
        "class Out:\n"
        "    def write(self, text):\n"
        "        if text.strip():\n"
        "            sys.stderr.write(str('poop.types.csv_' in sys.modules))\n"
        "    def flush(self): pass\n"
        "sys.stdout = Out()\n"
        "Interpreter().run_source('(1).print()\\nlambda: Csv')\n"
    )
    assert done.stderr == "True"


def test_every_injected_name_answers_when_it_is_the_first_one_named() -> None:
    _failing("""
        from poop.transformers import DEFAULT_NAMESPACE

        def check(name):
            poop.Interpreter().run_source(name)

        report(name for name in DEFAULT_NAMESPACE if name[0] != "_")
    """)


def test_every_module_s_exception_finds_its_mirror_unloaded() -> None:
    """`_MIRRORED_IN` is complete: each native, met before its mirror is built."""
    _failing("""
        import importlib, pickle, pkgutil
        from poop.types.exceptions import NATIVE_TO_POOP, mirror_of

        def everything():
            import poop.types
            for module in pkgutil.iter_modules(poop.types.__path__):
                importlib.import_module(f"poop.types.{module.name}")
            return [(n.__module__, n.__qualname__) for n in NATIVE_TO_POOP]

        read, write = os.pipe()
        if os.fork() == 0:
            with open(write, "wb") as out:
                pickle.dump(everything(), out)
            os._exit(0)
        os.close(write)
        with open(read, "rb") as into:
            natives = pickle.load(into)
        assert len(natives) > 150

        def check(case):
            found = importlib.import_module(case[0])
            for part in case[1].split("."):
                found = getattr(found, part)
            # `dbm.error` is a tuple: the class, and `OSError`.
            found = found[0] if isinstance(found, tuple) else found
            assert mirror_of(found) is not None

        report(natives)
    """)


@pytest.mark.parametrize(
    ("program", "shown"),
    [
        pytest.param(
            """
            Try(lambda: Gzip.decompress(b"\\x1f\\x8b\\x08\\0\\0\\0\\0\\0\\0\\0\\xff\\xff\\xff\\xff")).except_(
                Exception, lambda e: e.kind().name().print()
            ).run()
            """,
            "error\n",
            id="another module's exception",
        ),
        pytest.param(
            """
            Atexit.register(
                lambda: Concurrent.futures.ThreadPoolExecutor.name().print()
            )
            """,
            "ThreadPoolExecutor\n",
            id="a name first sent to by an exit handler",
        ),
        pytest.param(
            "int(Uuid.UUID(int=5)).print()\nint(Ipaddress.ip_address('0.0.0.7')).print()",
            "5\n7\n",
            id="int of a UUID and of an address",
        ),
        pytest.param(
            "CancelledError.superclass().print()",
            "BaseException\n",
            id="CancelledError",
        ),
        pytest.param(
            """
            Io.BlockingIOError.is_identical(BlockingIOError).print()
            """,
            "True\n",
            id="Io's BlockingIOError is the builtin",
        ),
    ],
)
def test_a_program_alone_in_its_process(program: str, shown: str) -> None:
    done = _poop(program)
    assert (done.stdout, done.stderr) == (shown, "")
