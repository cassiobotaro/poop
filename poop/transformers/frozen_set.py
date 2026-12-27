from poop.transformers._collection import make_iterable_from
from poop.transformers.base import BaseTransformer, BuiltinRewriter
from poop.types._alias import builtin_alias
from poop.types._set_algebra import members
from poop.types.frozen_set import FrozenSet

# Share the collection conversion machinery so frozenset(x) rejects a
# non-iterable with the same clean "cannot convert int to frozenset"
# message as set/list/tuple, instead of leaking Python's raw type name
# and the internal "argument after * must be an iterable" wording.
# frozenset is immutable, so (like tuple) a FrozenSet argument is
# returned unchanged rather than copied.
_poop_frozenset_from = make_iterable_from(FrozenSet, walk=members)


class _FrozenSetRewriter(BuiltinRewriter):
    builtin = "frozenset"
    call_target = "_poop_frozenset_from"
    name_target = "_poop_frozenset_cls"


class FrozenSetTransformer(BaseTransformer):
    rewriter = _FrozenSetRewriter
    BINDINGS = {
        "_poop_frozenset_cls": builtin_alias(
            FrozenSet, _poop_frozenset_from, "frozenset"
        ),
        "_poop_frozenset_from": _poop_frozenset_from,
    }
