from compression import zstd
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.zstd_ import (
    CompressionParameter,
    DecompressionParameter,
    Strategy,
    Zstd,
)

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


_SAMPLES = (
    'list(range(500).map(lambda i: (("poop " + str(i) + " is a word ") * 5).encode()))'
)


def test_zstd_mirrors_every_name_of_compression_zstd_s_all() -> None:
    # `ZstdFile` is left out: `open` answers its instances as a `File`.
    mirrored = {name for name in vars(Zstd) if is_message(name)}
    assert mirrored == set(zstd.__all__) - {"ZstdFile"}


@pytest.mark.parametrize(
    ("mirror", "native"),
    [
        (CompressionParameter, zstd.CompressionParameter),
        (DecompressionParameter, zstd.DecompressionParameter),
        (Strategy, zstd.Strategy),
    ],
)
def test_an_enum_holds_every_member_of_its_native(mirror: type, native: type) -> None:
    members = {name: int(value) for name, value in native.__members__.items()}
    mine = {name: int(member._value_) for name, member in mirror.__members__.items()}
    assert mine == members


def test_zstd_is_named_zstd(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Zstd.name().print()", capsys) == "Zstd\n"


def test_zstd_has_no_instances() -> None:
    assert (
        "TypeError: Zstd has no instances — send its functions to the "
        'class, as in Zstd.compress(b"data")'
    ) in _refusal("Zstd()")


def test_zstd_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Zstd = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ('Zstd.decompress(Zstd.compress(b"hello"))', "b'hello'"),
        ('Zstd.compress(b"hello").slice(0, 4)', "b'(\\xb5/\\xfd'"),
        ('Zstd.decompress(Zstd.compress(bytearray(b"x"), 19))', "b'x'"),
        ('Zstd.decompress(Zstd.compress(b"x", level=-5))', "b'x'"),
        (
            'Zstd.decompress(Zstd.compress(b"x" * 100, options={'
            "Zstd.CompressionParameter.strategy: Zstd.Strategy.btultra2, "
            "Zstd.CompressionParameter.checksum_flag: 1}), "
            "options={Zstd.DecompressionParameter.window_log_max: 20}).len()",
            "100",
        ),
        ("Zstd.CompressionParameter.window_log.bounds()", "10 31"),
        ("Zstd.Strategy.lazy == 4", "True"),
        ('Zstd.get_frame_info(Zstd.compress(b"hello")).decompressed_size', "5"),
        ('Zstd.get_frame_info(Zstd.compress(b"hello")).dictionary_id', "0"),
        (
            'Zstd.get_frame_size(Zstd.compress(b"hi") + b"tail")',
            f"{len(zstd.compress(b'hi'))}",
        ),
        ("Zstd.COMPRESSION_LEVEL_DEFAULT", f"{zstd.COMPRESSION_LEVEL_DEFAULT}"),
        ("Zstd.zstd_version", zstd.zstd_version),
        ("Zstd.zstd_version_info.len()", "3"),
    ],
)
def test_a_function_answers_what_zstd_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_frame_without_its_size_answers_none(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Zstd.ZstdCompressor(options={Zstd.CompressionParameter.content_size_flag: 0})
data = c.compress(b"hi") + c.flush()
Zstd.get_frame_info(data).decompressed_size.print()
"""
    assert _printed(source, capsys) == "None\n"


def test_a_compressor_is_fed_one_piece_at_a_time(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Zstd.ZstdCompressor(level=5)
c.set_pledged_input_size(7)
data = c.compress(b"one ") + c.compress(b"two", Zstd.ZstdCompressor.FLUSH_BLOCK) + c.flush()
c.last_mode.print()
d = Zstd.ZstdDecompressor()
d.needs_input.print()
d.decompress(data + b"tail").print()
d.eof.print()
d.unused_data.print()
r = Zstd.ZstdDecompressor()
r.decompress(data, 3).print()
"""
    assert _printed(source, capsys) == ("2\nTrue\nb'one two'\nTrue\nb'tail'\nb'one'\n")


def test_a_trained_dictionary_compresses_and_decompresses(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = f"""
samples = {_SAMPLES}
d = Zstd.train_dict(samples, 4096)
d.dict_content.len().print()
c = Zstd.compress(b"poop 3 is a word", zstd_dict=d)
Zstd.decompress(c, zstd_dict=d.as_undigested_dict).print()
(Zstd.get_frame_info(c).dictionary_id == d.dict_id).print()
p = Zstd.ZstdCompressor(zstd_dict=d.as_prefix)
Zstd.ZstdDecompressor(d.as_prefix).decompress(p.compress(b"hi") + p.flush()).print()
Zstd.ZstdDecompressor(d.as_digested_dict).decompress(c).print()
f = Zstd.finalize_dict(d, samples, 8192, 3)
(f.dict_content.len() > 4096).print()
Zstd.ZstdDict(b"0123456789abcdef", is_raw=True).dict_id.print()
"""
    assert _printed(source, capsys) == (
        "4096\nb'poop 3 is a word'\nTrue\nb'hi'\nb'poop 3 is a word'\nTrue\n0\n"
    )


def test_open_writes_and_reads_text(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "notes.txt.zst"
    source = f"""
p = Path({str(target)!r})
With(lambda: Zstd.open(p, "wt", level=9, encoding="utf-8")).do(lambda f: f.write("one\\ntwo\\n"))
With(lambda: Zstd.open(p, "rt")).do(lambda f: f.do(lambda line: line.strip().print()))
raw = Path({str(target)!r}).open("rb")
With(lambda: Zstd.open(raw)).do(lambda g: g.read(3).print())
raw.close()
"""
    assert _printed(source, capsys) == "one\ntwo\nb'one'\n"
    assert zstd.decompress(target.read_bytes()) == b"one\ntwo\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        (
            "Zstd.ZstdError",
            'Zstd.decompress(b"nope")',
            "Unable to decompress Zstandard data: Unknown frame descriptor",
        ),
        (
            "Exception",
            'Zstd.decompress(Zstd.compress(b"hi").slice(0, -2))',
            "Compressed data ended before the end-of-stream marker was reached",
        ),
        (
            "ValueError",
            'Zstd.compress(b"x", level=100)',
            "illegal compression level 100; the valid range is [-131072, 22]",
        ),
        (
            "ValueError",
            'Zstd.compress(b"x", options={Zstd.CompressionParameter.window_log: 100})',
            "compression parameter 'window_log' received an illegal value 100; "
            "the valid range is [10, 31]",
        ),
        (
            "TypeError",
            'Zstd.compress(b"x", options={Zstd.DecompressionParameter.window_log_max: 1})',
            "compression options dictionary key must not be a "
            "DecompressionParameter attribute",
        ),
        (
            "TypeError",
            'Zstd.compress(b"x", 3, {Zstd.CompressionParameter.window_log: 20})',
            "Only one of level or options should be used.",
        ),
        (
            "ValueError",
            'Zstd.ZstdDict(b"short")',
            "Zstandard dictionary content too short (must have at least eight bytes)",
        ),
        ("ValueError", 'Zstd.open("x.zst", "q")', "Invalid mode: 'q'"),
        (
            "FileNotFoundError",
            'Zstd.open("/no/such/dir/x.zst")',
            "No such file or directory: '/no/such/dir/x.zst'",
        ),
    ],
)
def test_a_failure_is_raised_as_its_mirror(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


def test_a_pledged_size_comes_before_the_frame(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
c = Zstd.ZstdCompressor()
c.compress(b"x")
Try(lambda: c.set_pledged_input_size(1)).except_(
    ValueError, lambda e: e.message().print()
).run()
"""
    assert _printed(source, capsys) == (
        "#set_pledged_input_size is sent before a frame's first compress, "
        "when last_mode is FLUSH_FRAME\n"
    )


def test_a_finished_decompressor_refuses_more(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
d = Zstd.ZstdDecompressor()
d.decompress(Zstd.compress(b"x"))
Try(lambda: d.decompress(b"x")).except_(EOFError, lambda e: e.message().print()).run()
"""
    assert _printed(source, capsys) == "Already at the end of a Zstandard frame.\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        ('Zstd.compress("x")', "#compress expects bytes, got a str"),
        ('Zstd.compress(b"x", "1")', "#compress's level must be an int, got a str"),
        (
            'Zstd.compress(b"x", options=5)',
            "#compress's options must be a dict, got an int",
        ),
        (
            'Zstd.compress(b"x", options={"a": 1})',
            "#compress's options key must be an int, got a str",
        ),
        (
            'Zstd.compress(b"x", options={Zstd.CompressionParameter.window_log: "a"})',
            "#compress's options value must be an int, got a str",
        ),
        (
            'Zstd.compress(b"x", zstd_dict=b"abc")',
            "#compress's zstd_dict must be a ZstdDict, got a bytes",
        ),
        (
            'Zstd.decompress(b"x", zstd_dict=(1, 2))',
            "#decompress's zstd_dict must be a ZstdDict, got a tuple",
        ),
        ("Zstd.train_dict(5, 100)", "#train_dict expects a collection, got an int"),
        ('Zstd.train_dict(["a"], 100)', "#train_dict expects bytes, got a str"),
        (
            'Zstd.train_dict([b"a"], "1")',
            "#train_dict's dict_size must be an int, got a str",
        ),
        (
            "Zstd.finalize_dict(5, [], 100, 3)",
            "#finalize_dict's zstd_dict must be a ZstdDict, got an int",
        ),
        ("Zstd.get_frame_info(5)", "#get_frame_info expects bytes, got an int"),
        ("Zstd.get_frame_size(5)", "#get_frame_size expects bytes, got an int"),
        ("Zstd.open(5)", "#open expects a str, a path or a file, got an int"),
        ('Zstd.open("x", level="a")', "#open's level must be an int, got a str"),
        (
            'Zstd.ZstdDict(b"0123456789", is_raw="yes")',
            "#ZstdDict's is_raw must be a bool, got a str",
        ),
        (
            'Zstd.ZstdCompressor("a")',
            "#ZstdCompressor's level must be an int, got a str",
        ),
        ("Zstd.ZstdCompressor().compress(1)", "#compress expects bytes, got an int"),
        ('Zstd.ZstdCompressor().flush("a")', "#flush's mode must be an int, got a str"),
        (
            'Zstd.ZstdCompressor().set_pledged_input_size("a")',
            "#set_pledged_input_size's size must be an int, got a str",
        ),
        (
            "Zstd.ZstdDecompressor(5)",
            "#ZstdDecompressor's zstd_dict must be a ZstdDict, got an int",
        ),
        (
            'Zstd.ZstdDecompressor().decompress(b"x", "a")',
            "#decompress's max_length must be an int, got a str",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(send: str, message: str) -> None:
    assert f"TypeError: {message}" in _refusal(send)
