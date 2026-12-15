import platform
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.platform_ import Platform

if TYPE_CHECKING:
    import pathlib

# The public names of `platform` that `Platform` does not answer, and why:
# the `*_ver`, `win32_*` and `ios_ver` queries answer one other system each;
# `system_alias` is `platform`'s own helper; and the three classes are the
# kinds of answers, not messages (ADR 186). `architecture` and `libc_ver`
# are mirrored (ADR 226).
_LEFT_OUT = {
    "win32_ver",
    "win32_edition",
    "win32_is_iot",
    "mac_ver",
    "ios_ver",
    "android_ver",
    "system_alias",
    "uname_result",
    "AndroidVer",
    "IOSVersionInfo",
}

# The modules `platform` imports, which are not its own names.
_IMPORTED = {"collections", "functools", "itertools", "os", "re", "sys"}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_platform_mirrors_every_public_name_it_does_not_leave_out() -> None:
    public = {n for n in vars(platform) if not n.startswith("_")} - _IMPORTED
    mirrored = {name for name in vars(Platform) if is_message(name)}
    assert mirrored == public - _LEFT_OUT
    assert public >= _LEFT_OUT


def test_platform_is_named_platform(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Platform.name().print()", capsys) == "Platform\n"


def test_platform_has_no_instances() -> None:
    assert (
        "TypeError: Platform has no instances — send its functions to the "
        "class, as in Platform.system()"
    ) in _refusal("Platform()")


def test_platform_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Platform = 1")


@pytest.mark.parametrize(
    "query",
    [
        "system",
        "node",
        "release",
        "version",
        "machine",
        "processor",
        "python_version",
        "python_implementation",
        "python_compiler",
        "python_branch",
        "python_revision",
    ],
)
def test_a_query_answers_what_platform_answers(
    query: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"Platform.{query}().print()\nPlatform.{query}().upper().print()"
    expected = getattr(platform, query)()
    assert _printed(source, capsys) == f"{expected}\n{expected.upper()}\n"


def test_the_tuples_are_poop_tuples(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Platform.python_version_tuple().repr().print()
".".join(Platform.python_version_tuple()).print()
Platform.python_build().repr().print()
Platform.python_build().len().print()
"""
    assert _printed(source, capsys) == (
        f"{platform.python_version_tuple()}\n{platform.python_version()}\n"
        f"{platform.python_build()}\n2\n"
    )


def test_uname_answers_a_named_tuple_of_six(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
u = Platform.uname()
u.system.print()
u.machine.print()
u.processor.print()
u.len().print()
u.at(0).print()
"""
    native = platform.uname()
    assert _printed(source, capsys) == (
        f"{native.system}\n{native.machine}\n{native.processor}\n6\n{native.system}\n"
    )


def test_platform_takes_aliased_and_terse(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Platform.platform().print()
Platform.platform(True).print()
Platform.platform(terse=True).print()
Platform.platform(aliased=True, terse=True).print()
"""
    assert _printed(source, capsys) == (
        f"{platform.platform()}\n{platform.platform(aliased=True)}\n"
        f"{platform.platform(terse=True)}\n"
        f"{platform.platform(aliased=True, terse=True)}\n"
    )


def test_os_release_is_a_dict_of_its_own(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    release = tmp_path / "os-release"
    release.write_text('NAME="POOP Linux"\nID=poop\n')
    monkeypatch.setattr(platform, "_os_release_candidates", (str(release),))
    monkeypatch.setattr(platform, "_os_release_cache", None)
    source = """
r = Platform.freedesktop_os_release()
r.at("NAME").print()
r.at("ID").print()
r.at_put("ID", "changed")
Platform.freedesktop_os_release().at("ID").print()
"""
    assert _printed(source, capsys) == "POOP Linux\npoop\npoop\n"


def test_invalidate_caches_rereads_os_release(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    release = tmp_path / "os-release"
    release.write_text("ID=old\n")
    monkeypatch.setattr(platform, "_os_release_candidates", (str(release),))
    monkeypatch.setattr(platform, "_os_release_cache", None)
    source = f"""
Platform.freedesktop_os_release().at("ID").print()
Path({str(release)!r}).write_text("ID=new\\n")
Platform.freedesktop_os_release().at("ID").print()
Platform.invalidate_caches().print()
Platform.freedesktop_os_release().at("ID").print()
"""
    assert _printed(source, capsys) == "old\nold\nNone\nnew\n"


def test_a_missing_os_release_is_an_os_error(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = str(tmp_path / "nope")
    monkeypatch.setattr(platform, "_os_release_candidates", (missing,))
    monkeypatch.setattr(platform, "_os_release_cache", None)
    sentence = _refusal("Platform.freedesktop_os_release()")
    assert f"FileNotFoundError: Unable to read files {missing}" in sentence


def test_an_os_error_is_caught_as_its_mirror(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(platform, "_os_release_candidates", (str(tmp_path / "nope"),))
    monkeypatch.setattr(platform, "_os_release_cache", None)
    source = """
Try(lambda: Platform.freedesktop_os_release()).except_(
    OSError, lambda e: e.kind().name().print()
).run()
"""
    assert _printed(source, capsys) == "FileNotFoundError\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Platform.platform('yes')", "#platform's aliased must be a bool, got a str"),
        (
            "Platform.architecture(1)",
            "#architecture's executable must be a str or a path, got an int",
        ),
        (
            "Platform.architecture(bits=64)",
            "#architecture's bits must be a str, got an int",
        ),
        ("Platform.libc_ver(lib=1)", "#libc_ver's lib must be a str, got an int"),
        (
            'Platform.libc_ver(chunksize="1")',
            "#libc_ver's chunksize must be an int, got a str",
        ),
        (
            'Platform.platform(terse="x")',
            "#platform's terse must be a bool, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, sentence: str) -> None:
    assert sentence in _refusal(send)


def test_architecture_reads_a_binary(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Platform.architecture().repr().print()
Platform.architecture("/bin/sh").repr().print()
Platform.architecture(Path("/bin/sh"), "32bit", "x").len().print()
"""
    here = repr(platform.architecture())
    shell = repr(platform.architecture("/bin/sh"))
    assert _printed(source, capsys) == f"{here}\n{shell}\n2\n"


def test_libc_ver_reads_a_binary(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Platform.libc_ver().repr().print()
Platform.libc_ver("/bin/sh", "", "", 4096).repr().print()
Try(lambda: Platform.libc_ver("/poop-no-such-binary")).except_(
    OSError, lambda e: e.print()
).run()
"""
    here = repr(platform.libc_ver())
    shell = repr(platform.libc_ver("/bin/sh", chunksize=4096))
    assert _printed(source, capsys) == (
        f"{here}\n{shell}\n"
        "FileNotFoundError: No such file or directory: '/poop-no-such-binary'\n"
    )
