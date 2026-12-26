"""A message's parameters have Python's names, so a keyword call carries over."""

import abc
import contextlib
import ftplib
import inspect
import mailbox
import stringprep
from typing import Any

import pytest

from poop.types.abc_ import Abc
from poop.types.contextlib_ import Contextlib
from poop.types.ftplib_ import Ftplib
from poop.types.mailbox_ import Mailbox
from poop.types.stringprep_ import Stringprep

_PAIRS: list[tuple[Any, Any]] = [
    (Abc.abstractmethod, abc.abstractmethod),
    (Contextlib.asynccontextmanager, contextlib.asynccontextmanager),
    (Contextlib.contextmanager, contextlib.contextmanager),
    (vars(Ftplib.FTP)["cwd"], ftplib.FTP.cwd),
    (vars(Ftplib.FTP)["mkd"], ftplib.FTP.mkd),
    (vars(Mailbox.Maildir)["__init__"], mailbox.Maildir.__init__),
    (Stringprep.map_table_b2, stringprep.map_table_b2),
    (Stringprep.map_table_b3, stringprep.map_table_b3),
]


@pytest.mark.parametrize(
    ("poop", "python"), _PAIRS, ids=[python.__qualname__ for _, python in _PAIRS]
)
def test_a_message_names_its_parameters_as_python_does(poop: Any, python: Any) -> None:
    fn = getattr(poop, "__func__", getattr(poop, "_fn", poop))
    assert list(inspect.signature(fn).parameters) == list(
        inspect.signature(python).parameters
    )
