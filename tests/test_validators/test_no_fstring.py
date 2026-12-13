import ast
import re

import pytest

from poop.errors import ValidationError
from poop.interpreter import Interpreter
from poop.validators.no_fstring import NoFstringValidator


def test_plain_string_passes() -> None:
    tree = ast.parse('x = "hello"')
    NoFstringValidator().validate(tree)


def test_concatenation_passes() -> None:
    tree = ast.parse('x = "Hello, " + name + "!"')
    NoFstringValidator().validate(tree)


def test_an_fstring_passes() -> None:
    # An f-string is rewritten into a template sent `format` (ADR 346).
    tree = ast.parse('x = f"hi {n}"')
    NoFstringValidator().validate(tree)


def test_interpolated_tstring_raises() -> None:
    # t-strings (PEP 750, Python 3.14) produce a raw Template, so they
    # bypass POOP Str.
    tree = ast.parse('x = t"hi {n}"')
    with pytest.raises(ValidationError, match=re.escape("t-string")):
        NoFstringValidator().validate(tree)


def test_constant_tstring_also_raises() -> None:
    tree = ast.parse('x = t"hello"')
    with pytest.raises(ValidationError):
        NoFstringValidator().validate(tree)


def test_tstring_rejected_by_default_pipeline() -> None:
    # Regression: a t-string used to pass validation and execute to a raw
    # Python Template, fully bypassing the POOP type system.
    with pytest.raises(ValidationError):
        Interpreter().run_source('n = 5\nt"hi {n}"')


def test_error_suggests_an_fstring() -> None:
    tree = ast.parse('x = t"hi {n}"')
    with pytest.raises(
        ValidationError, match=re.escape('write an f-string, e.g. f"count: {n}"')
    ):
        NoFstringValidator().validate(tree)


def test_tstring_carries_line_number() -> None:
    tree = ast.parse('x = 1\ny = t"hi {n}"')
    with pytest.raises(ValidationError) as exc_info:
        NoFstringValidator().validate(tree)
    assert exc_info.value.lineno == 2
