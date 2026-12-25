import pytest

from poop import Interpreter
from poop.errors import ExecutionError


def test_a_collection_in_a_template_prints_itself(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        "xs = [Date(2026, 1, 2)]\nxs.append(xs)\n"
        "f'{xs} {Counter(\"a\")}'.print()\n"
        "('%s' % xs).print()\n"
    )
    assert capsys.readouterr().out.splitlines() == [
        "[Date(2026, 1, 2), [...]] Counter({'a': 1})",
        "[Date(2026, 1, 2), [...]]",
    ]


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("'b' % deque('a')", "not all arguments converted"),
        ("'%d' % [1]", "%d requires a real number, not list"),
        ("bytes([None])", "bytes expects ints, got a NoneType"),
        ("bytearray([[1]])", "bytearray expects ints, got a list"),
    ],
)
def test_a_value_that_does_not_fit_is_refused(source: str, sentence: str) -> None:
    with pytest.raises(ExecutionError) as caught:
        Interpreter().run_source(source)
    assert sentence in str(caught.value)
