"""The contract every `CallNameValidator` shares, stated once.

A call-name validator is two class attributes — `forbidden` and `message` —
over one visitor, so its mechanical behaviour is the base's: any `Name` node
reading a forbidden builtin is refused, wherever it stands, unless the program
binds the name itself (ADR 276); an attribute or a keyword of the same
spelling is not a `Name` and passes. Each validator's own
test module keeps only what is specific to it.
"""

import ast
import re
from typing import TYPE_CHECKING

import pytest

from poop.errors import ValidationError
from poop.validators import DEFAULT_VALIDATORS
from poop.validators._call_name import CallNameValidator

if TYPE_CHECKING:
    from poop.validators.base import Validator

CALL_NAMES = [
    pytest.param(validator, name, id=name)
    for validator in DEFAULT_VALIDATORS
    if isinstance(validator, CallNameValidator)
    for name in sorted(validator.forbidden)
]

# A bare read of a forbidden builtin in any position — not only a call — would
# reach the builtin: `f = len` and `xs.map(len)` are refused with the call.
REFUSED = {
    "call": "{name}(x)",
    "call without arguments": "{name}()",
    "call inside a method": "class Foo:\n    def m(self):\n        {name}(self)",
    "passed as a value": "f = {name}",
    "passed as an argument": "xs.map({name})",
    # A class body's names are not seen by its methods, as in Python.
    "class field read in a method": (
        "class Foo:\n    {name} = 1\n    def m(self):\n        return {name}"
    ),
    "parameter of another method": (
        "class Foo:\n    def a(self, {name}):\n        return 1\n"
        "    def b(self):\n        return {name}"
    ),
}

# A name the program binds is its own, as in Python (ADR 276).
BOUND = {
    "assignment target": "{name} = 5",
    "assignment then read": "{name} = 5\n{name}.print()",
    "dataclass field": "@dataclass\nclass D:\n    {name}: int = 0",
    "class body read": "class Foo:\n    {name} = 1\n    other = {name}",
    "parameter": "class Foo:\n    def __init__(self, {name}):\n        self.x = {name}",
    "keyword-only parameter": "class Foo:\n    def m(self, *, {name}=1):\n        return {name}",
    "block parameter": "xs.map(lambda {name}: {name} + 1)",
    "local variable": "class Foo:\n    def m(self, n):\n        {name} = n\n        return {name}",
    "enclosing method's variable": (
        "class Foo:\n    def m(self, {name}):\n        return xs.map(lambda x: x + {name})"
    ),
    "module variable read in a method": (
        "{name} = 3\nclass Foo:\n    def m(self):\n        return {name}"
    ),
    "removed": "{name} = 5\ndel {name}",
}

# The value beside an annotation is still read.
REFUSED["value of an annotated field"] = "class Foo:\n    x: int = {name}(1)"
REFUSED["default beside an annotation"] = (
    "class Foo:\n    def m(self, x: int = {name}(1)):\n        return x"
)

ALLOWED = {
    # An annotation names a type and is not run (ADR 289).
    "parameter annotation": "class Foo:\n    def m(self, x: {name}):\n        return x",
    "generic parameter annotation": (
        "class Foo:\n    def m(self, x: {name}[int]):\n        return x"
    ),
    "return annotation": "class Foo:\n    def m(self) -> {name}:\n        return 1",
    "field annotation": "class Foo:\n    x: {name} = 1",
    "variable annotation": "x: {name} = 1",
    "type alias": "type K = {name}[int]",
    "type parameter bound": "class Box[T: {name}]:\n    pass",
    "method on self": "class Foo:\n    def m(self):\n        self.{name}()",
    "method on an object": "obj.{name}()",
    "keyword argument": "obj.call({name}=1)",
}


def _validator_id(validator: Validator) -> str:
    return type(validator).__name__


@pytest.mark.parametrize("validator", DEFAULT_VALIDATORS, ids=_validator_id)
def test_plain_code_passes(validator: Validator) -> None:
    validator.validate(ast.parse("x = 1 + 2\ny = x.times(2)\nz = [1, 2, 3]"))


@pytest.mark.parametrize("shape", REFUSED)
@pytest.mark.parametrize(("validator", "name"), CALL_NAMES)
def test_forbidden_name_is_refused(
    validator: CallNameValidator, name: str, shape: str
) -> None:
    expected = validator.message.format(name=name)
    tree = ast.parse(REFUSED[shape].format(name=name))
    with pytest.raises(ValidationError, match=re.escape(expected)) as exc_info:
        validator.validate(tree)
    assert exc_info.value.message == expected


@pytest.mark.parametrize(("validator", "name"), CALL_NAMES)
def test_refusal_carries_line_number(validator: CallNameValidator, name: str) -> None:
    tree = ast.parse(f"x = 1\ny = {name}(x)")
    with pytest.raises(ValidationError) as exc_info:
        validator.validate(tree)
    assert exc_info.value.lineno == 2
    assert exc_info.value.col_offset == 4


@pytest.mark.parametrize("shape", BOUND)
@pytest.mark.parametrize(("validator", "name"), CALL_NAMES)
def test_name_the_program_binds_passes(
    validator: CallNameValidator, name: str, shape: str
) -> None:
    validator.validate(ast.parse(BOUND[shape].format(name=name)))


@pytest.mark.parametrize("shape", ALLOWED)
@pytest.mark.parametrize(("validator", "name"), CALL_NAMES)
def test_same_spelling_off_a_name_passes(
    validator: CallNameValidator, name: str, shape: str
) -> None:
    validator.validate(ast.parse(ALLOWED[shape].format(name=name)))
