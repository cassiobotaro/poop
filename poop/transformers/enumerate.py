from typing import TYPE_CHECKING, cast

from poop.transformers._arity import by_slot
from poop.transformers.base import BaseTransformer, BuiltinRewriter
from poop.types import mirrors
from poop.types._alias import builtin_alias
from poop.types.enumerate import Enumerate

if TYPE_CHECKING:
    from poop.types.int import Int


def _poop_enumerate(*args: object, **kwargs: object) -> Enumerate:
    built_from = "a collection and an optional start"
    hint = "write enumerate(collection, start)"
    given = by_slot(
        "enumerate",
        ("iterable", "start"),
        args,
        kwargs,
        built_from=built_from,
        hint=hint,
    )
    if 0 not in given:
        raise mirrors.TypeError(
            f"enumerate is built from {built_from}, got nothing — {hint}"
        )
    return Enumerate(given[0], cast("Int | None", given.get(1)))


class _EnumerateRewriter(BuiltinRewriter):
    builtin = "enumerate"
    call_target = "_poop_enumerate"
    name_target = "_poop_enumerate_cls"


class EnumerateTransformer(BaseTransformer):
    rewriter = _EnumerateRewriter
    BINDINGS = {
        "_poop_enumerate": _poop_enumerate,
        "_poop_enumerate_cls": builtin_alias(Enumerate, _poop_enumerate, "enumerate"),
    }
