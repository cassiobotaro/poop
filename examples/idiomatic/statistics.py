"""
Basic Statistics

Computes sum, mean, min, max, median and standard deviation of the
squares 1²…10². Demonstrates a lazy `range.map()` chain materialized into
a List via `list(...)` so List-only methods (`.sorted()`, `.len()`) work,
and `Statistics`, Python's `statistics` module, for the mean, the median
and the spread.

Smalltalk:
    data := (1 to: 10) collect: [:i | i * i].

    Transcript showCr: 'Sum:    ' , data sum printString.
    Transcript showCr: 'Mean:   ' , (data sum / data size) printString.
    Transcript showCr: 'Min:    ' , data min printString.
    Transcript showCr: 'Max:    ' , data max printString.
    | sorted mid |
    sorted := data asSortedCollection.
    mid := data size // 2.
    Transcript showCr: 'Median: ' , ((sorted at: mid) + (sorted at: mid + 1) / 2) printString.
    Transcript showCr: 'Stdev:  ' , data stdev printString.
"""


class Report:
    def _label(self, text, value):
        (text + value.repr()).print()

    def run(self):
        data = list(range(1, 11).map(lambda i: i * i))

        sorted_data = data.sorted()

        self._label("Sum:    ", data.sum())
        self._label("Mean:   ", Statistics.mean(data))
        self._label("Min:    ", sorted_data.at(0))
        self._label("Max:    ", sorted_data.at(sorted_data.len() - 1))
        self._label("Median: ", Statistics.median(data))
        self._label("Stdev:  ", Statistics.stdev(data))


Report().run()
