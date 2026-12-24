lazy from pathlib import Path

import pytest

from poop.interpreter import Interpreter

_NOT_UTF8 = 'Path("t.txt").write_bytes(b"\\xff")\n'


@pytest.mark.parametrize(
    ("expression", "kind"),
    [
        ('Path("t.txt").read_text(encoding="utf-8")', "Decode"),
        ('Path("o.txt").write_text("é", encoding="ascii")', "Encode"),
        ('Path("t.txt").open(encoding="utf-8").readlines()', "Decode"),
        ('Io.TextIOWrapper(Io.BytesIO(b"\\xff"), encoding="utf-8").read()', "Decode"),
        ('Io.TextIOWrapper(Io.BytesIO(), encoding="ascii").write("é")', "Encode"),
        (
            'Subprocess.run(["cat", "t.txt"], capture_output=True, encoding="utf-8")',
            "Decode",
        ),
        ('Configparser.ConfigParser().read("t.txt", encoding="utf-8")', "Decode"),
        ('list(Csv.reader(Path("t.txt").open(encoding="utf-8")))', "Decode"),
        ('Tomllib.load(Path("t.txt").open("rb"))', "Decode"),
        ('Urllib.parse.unquote("%ff", errors="strict")', "Decode"),
    ],
)
def test_text_a_file_cannot_code_is_a_unicode_error(
    expression: str,
    kind: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    Interpreter().run_source(
        f"{_NOT_UTF8}Try(lambda: {expression})"
        f'.except_(Unicode{kind}Error, lambda e: "caught".print()).run()'
    )
    assert capsys.readouterr().out == "caught\n"
