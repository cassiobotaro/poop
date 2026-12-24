"""A subclass of a date answers its own class, as Python's does
(`doc/adr/0312-a-date-of-a-subclass-stays-of-the-subclass.md`)."""

import pytest

from poop.interpreter import Interpreter

_CLASSES = """
class D(Date):
    pass
class Di(Date):
    def __init__(self, y, m, d):
        super().__init__(y, m, d)
        self.tag = "t" + d.repr()
class T(DateTime):
    pass
class Ti(DateTime):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.n = a.len()
class Dl(TimeDelta):
    pass
class Tm(Time):
    pass

u = TimeZone.utc
"""


@pytest.mark.parametrize(
    ("expression", "answer"),
    [
        ("D(2020, 1, 1)", "D(2020, 1, 1)"),
        ("D(2020, 1, 1) + TimeDelta(1)", "D(2020, 1, 2)"),
        ("TimeDelta(1) + D(2020, 1, 1)", "D(2020, 1, 2)"),
        ("D(2020, 1, 1) - TimeDelta(1)", "D(2019, 12, 31)"),
        ("D(2020, 1, 1) - D(2019, 1, 1)", "TimeDelta(days=365)"),
        ("D(2020, 1, 1).replace(day=2)", "D(2020, 1, 2)"),
        ("Copy.replace(D(2020, 1, 1), day=2)", "D(2020, 1, 2)"),
        ("Copy.copy(D(2020, 1, 1))", "D(2020, 1, 1)"),
        ("T(2020, 1, 1, 5) + TimeDelta(hours=1)", "T(2020, 1, 1, 6, 0)"),
        ("T(2020, 1, 1, 5).replace(hour=2)", "T(2020, 1, 1, 2, 0)"),
        ("T(2020, 1, 1).date()", "Date(2020, 1, 1)"),
        (
            "T(2020, 1, 1, tzinfo=u).astimezone(u)",
            "T(2020, 1, 1, 0, 0, tzinfo=TimeZone.utc)",
        ),
        ("Tm(1).replace(hour=2)", "Tm(2, 0)"),
        ("Dl(1)", "Dl(days=1)"),
        ("Dl(1) + Dl(1)", "TimeDelta(days=2)"),
        # Built through the `__init__` the subclass writes.
        ("(Di(2020, 1, 1) + TimeDelta(1)).tag", "'t2'"),
        ('Di.fromisoformat("2020-01-07").tag', "'t7'"),
        ("(Ti(2020, 1, 1) + TimeDelta(1)).n", "8"),
        ("Ti(2020, 1, 1, tzinfo=u).replace(fold=1).fold", "1"),
        ("Ti(2020, 1, 1, tzinfo=u).replace(fold=1).tzinfo", "TimeZone.utc"),
    ],
)
def test_a_subclass_stays_of_its_class(
    expression: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"{_CLASSES}\n[{expression}].repr().print()")
    assert capsys.readouterr().out == f"[{answer}]\n"
