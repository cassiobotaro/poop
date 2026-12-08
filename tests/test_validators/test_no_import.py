import ast
import re

import pytest

from poop.errors import ValidationError
from poop.transformers import DEFAULT_NAMESPACE
from poop.validators.no_import import NoImportValidator


def test_import_raises_validation_error() -> None:
    tree = ast.parse("import os")
    with pytest.raises(ValidationError, match="import is forbidden"):
        NoImportValidator().validate(tree)


def test_import_from_raises_validation_error() -> None:
    tree = ast.parse("from os import getcwd")
    with pytest.raises(ValidationError, match="import is forbidden"):
        NoImportValidator().validate(tree)


def test_import_as_alias_raises() -> None:
    tree = ast.parse("import json as j")
    with pytest.raises(ValidationError, match="import is forbidden"):
        NoImportValidator().validate(tree)


def _refusal(source: str) -> str:
    (error,) = NoImportValidator().collect(ast.parse(source))
    return error.message


@pytest.mark.parametrize("source", ["import os", "from os import getcwd"])
def test_the_sentence_names_every_injected_name(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — POOP is the language, not the library; "
        "the only names it injects (Try, With, Async, AsyncWith, Math, Random, "
        "Statistics, Json, Re, Decimal, Base64, Hashlib, Uuid) "
        "are already in scope"
    )


def test_the_names_in_the_sentence_are_the_ones_a_program_is_handed() -> None:
    # The sentence said `(Try, With)` after `Async` and `AsyncWith` had joined
    # them: a name added to the namespace has to be added here.
    listed = re.search(r"\((.+?)\)", _refusal("import os"))
    assert listed is not None
    injected = {name for name in DEFAULT_NAMESPACE if not name.startswith("_poop_")}
    assert set(listed.group(1).split(", ")) == injected


@pytest.mark.parametrize(
    "source",
    ["lazy import json", "lazy from os import getcwd"],
    ids=["lazy_import", "lazy_import_from"],
)
def test_lazy_import_is_the_same_ban(source: str) -> None:
    # Python 3.15's `lazy` (PEP 810) is a flag on the same two nodes, not a
    # node of its own, so the ban needs no new case — this pins that.
    tree = ast.parse(source)
    with pytest.raises(ValidationError, match="import is forbidden"):
        NoImportValidator().validate(tree)


@pytest.mark.parametrize(
    "source",
    [
        "import math",
        "from math import sqrt",
        "import os, math",
        "from math.integer import gcd",
    ],
)
def test_importing_math_names_math(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — math is already in scope as Math, as in Math.sqrt(2)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import random",
        "from random import choice",
        "import os, random",
        "import random as r",
    ],
)
def test_importing_random_names_random(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — random is already in scope as Random, "
        "as in Random.randint(1, 6)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import statistics",
        "from statistics import mean",
        "import os, statistics",
    ],
)
def test_importing_statistics_names_statistics(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — statistics is already in scope as Statistics, "
        "as in Statistics.mean([1, 2, 3])"
    )


@pytest.mark.parametrize(
    "source",
    ["import json", "from json import loads", "import os, json", "import json as j"],
)
def test_importing_json_names_json(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — json is already in scope as Json, "
        "as in Json.dumps([1, 2])"
    )


@pytest.mark.parametrize(
    "source",
    ["import re", "from re import sub", "import os, re", "import re as regex"],
)
def test_importing_re_names_re(source: str) -> None:
    assert _refusal(source) == (
        'import is forbidden — re is already in scope as Re, as in Re.search("a+", "baa")'
    )


@pytest.mark.parametrize(
    "source",
    ["import decimal", "from decimal import Decimal, getcontext"],
)
def test_importing_decimal_names_decimal(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — decimal is already in scope as Decimal, "
        'as in Decimal("1.10")'
    )


@pytest.mark.parametrize(
    "source",
    ["import base64", "from base64 import b64encode", "import os, base64"],
)
def test_importing_base64_names_base64(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — base64 is already in scope as Base64, "
        'as in Base64.b64encode(b"hi")'
    )


@pytest.mark.parametrize(
    "source",
    ["import hashlib", "from hashlib import sha256", "import hashlib as h"],
)
def test_importing_hashlib_names_hashlib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — hashlib is already in scope as Hashlib, "
        'as in Hashlib.sha256(b"poop")'
    )


@pytest.mark.parametrize(
    "source",
    ["import uuid", "from uuid import uuid4", "import uuid as u"],
)
def test_importing_uuid_names_uuid(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — uuid is already in scope as Uuid, as in Uuid.uuid4()"
    )
