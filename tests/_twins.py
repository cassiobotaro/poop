"""One program run by both languages: `ElementTree.fromstring("<a/>")` in each.

POOP names a module of Python's with a capital, so a program that keeps to
messages Python spells alike runs in Python too, once those names stand for
the modules.
"""

import array
import collections
import functools
import multiprocessing
import struct
from typing import Any

from poop.interpreter import Interpreter
from poop.transformers import DEFAULT_NAMESPACE
from poop.types._selectors import is_message
from tests.test_overrides_reach import _twin

# A name that is a class of the module of the same name.
_CLASSES = {
    "Array": array.array,
    "Struct": struct.Struct,
    "frozendict": getattr(collections, "frozendict", None),
}


@functools.cache
def _named() -> dict[str, object]:
    twins = {name: _twin(name) for name in DEFAULT_NAMESPACE if is_message(name)}
    twins |= {name: twin for name, twin in _CLASSES.items() if twin is not None}
    return {name: twin for name, twin in twins.items() if twin is not None}


def in_python(source: str) -> dict[str, Any]:
    """What `source` leaves in its names, run by Python."""
    namespace: dict[str, Any] = {**_named(), "__name__": "__main__"}
    # Python fixes how it starts a process the first time one is asked for, and
    # POOP's own choice of `fork` gives way to it.
    start_method = multiprocessing.get_start_method(allow_none=True)
    try:
        exec(source, namespace)  # noqa: S102 — the test's own source
    finally:
        multiprocessing.set_start_method(start_method, force=True)
    return namespace


def in_poop(source: str) -> dict[str, Any]:
    """What `source` leaves in its names, run by POOP."""
    poop = Interpreter()
    namespace = poop.new_namespace()
    poop.run_source_repl(source, namespace)
    return namespace
