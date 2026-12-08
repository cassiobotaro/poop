import wave
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.wave_ import Wave

if TYPE_CHECKING:
    import pathlib


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def _tone(path: pathlib.Path, frames: bytes = b"\x00\x01" * 4) -> pathlib.Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(frames)
    return path


def test_wave_mirrors_every_name_of_wave_s_all() -> None:
    mirrored = {name for name in vars(Wave) if is_message(name)}
    assert mirrored == set(wave.__all__)


def test_wave_is_named_wave(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Wave.name().print()", capsys) == "Wave\n"


def test_wave_has_no_instances() -> None:
    assert (
        "TypeError: Wave has no instances — send its functions to the "
        'class, as in Wave.open("tone.wav")'
    ) in _refusal("Wave()")


def test_wave_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Wave = 1")


def test_the_format_constants_are_wave_s(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
Wave.WAVE_FORMAT_PCM.print()
Wave.WAVE_FORMAT_IEEE_FLOAT.print()
Wave.WAVE_FORMAT_EXTENSIBLE.print()
"""
    assert _printed(source, capsys) == (
        f"{wave.WAVE_FORMAT_PCM}\n{wave.WAVE_FORMAT_IEEE_FLOAT}\n"
        f"{wave.WAVE_FORMAT_EXTENSIBLE}\n"
    )


def test_open_writes_a_file_python_reads(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "tone.wav"
    source = f"""
w = Wave.open(Path({str(target)!r}), "wb")
w.class_name().print()
w.setnchannels(2)
w.setsampwidth(1)
w.setframerate(11025.4)
w.setnframes(0)
w.setcomptype("NONE", "not compressed")
w.setformat(Wave.WAVE_FORMAT_PCM)
w.writeframesraw(b"ab")
w.writeframes(bytearray(b"cd"))
w.tell().print()
w.getnchannels().print()
w.getsampwidth().print()
w.getframerate().print()
w.getformat().print()
w.close()
"""
    assert _printed(source, capsys) == "Wave_write\n2\n2\n1\n11025\n1\n"
    with wave.open(str(target)) as r:
        assert r.getparams()[:4] == (2, 1, 11025, 2)
        assert r.readframes(2) == b"abcd"


def test_open_reads_a_file_python_wrote(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _tone(tmp_path / "tone.wav")
    source = f"""
r = Wave.open({str(target)!r})
r.class_name().print()
p = r.getparams()
p.print()
p.nframes.print()
r.getnchannels().print()
r.getsampwidth().print()
r.getframerate().print()
r.getnframes().print()
r.getcomptype().print()
r.getcompname().print()
r.getformat().print()
r.readframes(1).print()
r.tell().print()
r.setpos(3)
r.readframes(5).print()
r.rewind()
r.tell().print()
r.close()
"""
    assert _printed(source, capsys) == (
        "Wave_read\n1 2 8000 4 NONE not compressed\n4\n1\n2\n8000\n4\n"
        "NONE\nnot compressed\n1\nb'\\x00\\x01'\n1\nb'\\x00\\x01'\n0\n"
    )


def test_with_closes_what_it_opens(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "tone.wav"
    source = f"""
With(lambda: Wave.open({str(target)!r}, "wb")).do(
    lambda w: (
        w.setparams((1, 2, 8000, 0, "NONE", "not compressed")),
        w.writeframes(b"\\x01\\x02"),
    )
)
With(lambda: Wave.open({str(target)!r}, "rb")).do(
    lambda r: r.readframes(10).print()
)
"""
    assert _printed(source, capsys) == "b'\\x01\\x02'\n"


def test_a_file_opened_as_bytes_is_read_and_written(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _tone(tmp_path / "tone.wav")
    source = f"""
raw = Path({str(target)!r}).open("rb")
Wave.open(raw).getnframes().print()
raw.seek(0)
Wave.Wave_read(raw).getnframes().print()
raw.close()
buffer = Io.BytesIO()
w = Wave.Wave_write(buffer)
w.setparams((1, 1, 8000, 0, "NONE", "not compressed", Wave.WAVE_FORMAT_PCM))
w.writeframes(b"xyz")
w.close()
Wave.open(Io.BytesIO(buffer.getvalue())).readframes(3).print()
Wave.Wave_read(Path({str(target)!r})).getnframes().print()
"""
    assert _printed(source, capsys) == "4\n4\nb'xyz'\n4\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        (
            "Wave.Error",
            'Wave.open("x.wav", "q")',
            "mode must be 'r', 'rb', 'w', or 'wb'",
        ),
        (
            "Wave.Error",
            "Wave.open(Io.BytesIO(b'0' * 12))",
            "file does not start with RIFF id",
        ),
        ("EOFError", "Wave.open(Io.BytesIO(b''))", ""),
        (
            "FileNotFoundError",
            'Wave.open("/no/such/dir/x.wav")',
            "No such file or directory: '/no/such/dir/x.wav'",
        ),
        (
            "Wave.Error",
            "Wave.open(Io.BytesIO(), 'wb').setnchannels(0)",
            "bad # of channels",
        ),
        (
            "Wave.Error",
            "Wave.open(Io.BytesIO(), 'wb').getnchannels()",
            "number of channels not set",
        ),
        (
            "Wave.Error",
            "Wave.open(Io.BytesIO(), 'wb').setformat(9)",
            "unsupported wave format",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_a_wave_error_is_an_exception(capsys: pytest.CaptureFixture[str]) -> None:
    send = 'Wave.open("x.wav", "q")'
    assert (
        _printed(
            f"Try(lambda: {send}).except_(Exception, lambda e: e.kind().print()).run()",
            capsys,
        )
        == "Error\n"
    )


def test_a_position_out_of_range_is_refused(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _tone(tmp_path / "tone.wav")
    send = f"Wave.open({str(target)!r}).setpos(99)"
    assert _caught("Wave.Error", send, capsys) == "position not in range\n"


def test_wave_s_own_reader_and_writer_print_as_themselves(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _tone(tmp_path / "tone.wav")
    source = f"""
r = Wave.open({str(target)!r})
r.print()
r.close()
Wave.open(Io.BytesIO(), "wb").print()
"""
    assert _printed(source, capsys) == "<Wave_read>\n<Wave_write>\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            "Wave.open(5)",
            "#open expects a str, a path or a file opened as bytes, got an int",
        ),
        (
            'Wave.open(Io.StringIO("x"))',
            "#open expects a str, a path or a file opened as bytes, got a StringIO",
        ),
        ('Wave.open("x.wav", 5)', "#open's mode must be a str, got an int"),
        (
            "Wave.Wave_read(None)",
            "#Wave_read expects a str, a path or a file opened as bytes, got a NoneType",
        ),
        (
            "Wave.Wave_write(1.5)",
            "#Wave_write expects a str, a path or a file opened as bytes, got a float",
        ),
        (
            'Wave.open(Io.BytesIO(), "wb").setnchannels("1")',
            "#setnchannels's nchannels must be an int, got a str",
        ),
        (
            'Wave.open(Io.BytesIO(), "wb").setframerate("8000")',
            "#setframerate expects a real number, got a str",
        ),
        (
            'Wave.open(Io.BytesIO(), "wb").writeframes("x")',
            "#writeframes expects bytes, got a str",
        ),
        (
            'Wave.open(Io.BytesIO(), "wb").setcomptype(1, "x")',
            "#setcomptype's comptype must be a str, got an int",
        ),
        (
            'Wave.open(Io.BytesIO(), "wb").setparams((1, 2))',
            "#setparams expects six or seven values, got 2",
        ),
        (
            'Wave.open(Io.BytesIO(), "wb").setparams(5)',
            "#setparams expects a collection, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_naming_the_message(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)


def test_a_reader_refuses_a_wrong_kind(tmp_path: pathlib.Path) -> None:
    target = _tone(tmp_path / "tone.wav")
    assert "TypeError: #readframes's nframes must be an int, got a str" in _refusal(
        f'Wave.open({str(target)!r}).readframes("1")'
    )
    assert "TypeError: #setpos's pos must be an int, got a str" in _refusal(
        f'Wave.open({str(target)!r}).setpos("1")'
    )
