"""The transformer pipeline and the namespace its rewrites resolve against.

Lives here rather than in the package `__init__`: importing the submodules
`dict`, `list` and `object` binds those names in the *package* namespace, so
the package's annotations would have to reach the three builtins under aliases
(`_list[type[...]]`). A submodule's own namespace shadows nothing.
"""

from collections import Counter
from keyword import iskeyword
from types import FunctionType, MappingProxyType
from typing import TYPE_CHECKING

from poop.transformers import _injected
from poop.transformers._collection import spread as _spread
from poop.transformers.await_ import AwaitTransformer
from poop.transformers.block import BlockTransformer
from poop.transformers.boolean import BooleanTransformer
from poop.transformers.byte_array import ByteArrayTransformer
from poop.transformers.bytes import BytesTransformer
from poop.transformers.class_ import ClassTransformer
from poop.transformers.complex import ComplexTransformer
from poop.transformers.del_ import DelTransformer
from poop.transformers.dict import DictTransformer
from poop.transformers.ellipsis import EllipsisTransformer
from poop.transformers.enumerate import EnumerateTransformer
from poop.transformers.exception import ExceptionTransformer
from poop.transformers.float import FloatTransformer
from poop.transformers.frozen_dict import FrozenDictTransformer
from poop.transformers.frozen_set import FrozenSetTransformer
from poop.transformers.fstring import FstringTransformer
from poop.transformers.generic import GenericTransformer
from poop.transformers.int import IntTransformer
from poop.transformers.list import ListTransformer
from poop.transformers.memory_view import MemoryViewTransformer
from poop.transformers.none import NoneTransformer
from poop.transformers.object import ObjectTransformer
from poop.transformers.range import RangeTransformer
from poop.transformers.return_ import ReturnTransformer
from poop.transformers.sentinel import SentinelTransformer
from poop.transformers.set import SetTransformer
from poop.transformers.slice import SliceTransformer
from poop.transformers.string import StrTransformer
from poop.transformers.tuple import TupleTransformer
from poop.transformers.unary import UnaryTransformer
from poop.transformers.unpack import UnpackTransformer
from poop.transformers.varargs import VarargsTransformer
from poop.transformers.yield_ import YieldTransformer
from poop.transformers.zip import ZipTransformer
from poop.types._cloak import cloak_callable

if TYPE_CHECKING:
    from collections.abc import Mapping

    from poop.transformers.base import BaseTransformer, Transformer

# Declaration order is load-bearing: every transformer runs on the tree
# the previous ones already rewrote (e.g. FrozenDictTransformer relies on
# DictTransformer having run). This single tuple drives both the pipeline
# order and the binding merge below, so a new transformer can never be
# wired into one and forgotten in the other.
_TRANSFORMER_CLASSES: tuple[type[BaseTransformer], ...] = (
    # First: the rewrite reads the call the program wrote, before any other
    # transformer has rewritten it, and the rest still descend into the
    # `Await` it leaves.
    AwaitTransformer,
    # Before every literal transformer: an f-string's parts are `str`
    # constants, which `StrTransformer` would wrap, and a unary operand is
    # still the literal the program wrote.
    FstringTransformer,
    UnaryTransformer,
    BooleanTransformer,
    NoneTransformer,
    EllipsisTransformer,
    ComplexTransformer,
    BytesTransformer,
    ByteArrayTransformer,
    MemoryViewTransformer,
    IntTransformer,
    FloatTransformer,
    StrTransformer,
    EnumerateTransformer,
    ZipTransformer,
    RangeTransformer,
    ListTransformer,
    TupleTransformer,
    DictTransformer,
    # After DictTransformer: its `frozendict(a, **b)` fold reuses the dict
    # merge helpers, and every `{...}` literal is already the dict's.
    FrozenDictTransformer,
    SetTransformer,
    FrozenSetTransformer,
    SentinelTransformer,
    ExceptionTransformer,
    ClassTransformer,
    ObjectTransformer,
    ReturnTransformer,
    DelTransformer,
    BlockTransformer,
    YieldTransformer,
    VarargsTransformer,
    UnpackTransformer,
    SliceTransformer,
    # Last: it wraps a subscript every earlier rewrite has already seen.
    GenericTransformer,
)

DEFAULT_TRANSFORMERS: tuple[Transformer, ...] = tuple(
    cls() for cls in _TRANSFORMER_CLASSES
)

# Two kinds of binding: the helpers and types a rewrite emits, declared on its
# transformer, and the names a program writes itself, which need no rewrite and
# are the imports of `_injected`. The build below refuses a key two sources
# declare, so a new transformer can't silently overwrite an earlier binding.
# One binding shared by four literal forms rather than declared on whichever
# transformer happens to run first: `[*x]`, `(*x,)`, `{*x}` and `{**x}` all
# resolve their spread through it, and `_merge_bindings` refuses duplicates, so
# it could not live in more than one `BINDINGS` anyway.
_spread_namespace: dict[str, object] = {"_poop_spread": _spread}

# Read off the module's dict, which answers a lazy import as it stands, where
# reading an attribute would load the module it names.
_injected_names: dict[str, object] = {
    name: value for name, value in vars(_injected).items() if name[:1] != "_"
}

_BINDING_SOURCES: list[dict[str, object]] = [
    *(cls.BINDINGS for cls in _TRANSFORMER_CLASSES),
    _injected_names,
    _spread_namespace,
]


# Helper-name suffixes that say how a binding is reached, not what it is:
# `_poop_dict_from_pairs` and `_poop_dict_merge` are both `dict`.
_HELPER_SUFFIXES = ("_from_kwargs", "_from_pairs", "_from", "_literal", "_merge")


def _spelling(key: str) -> str:
    """The POOP-visible name behind a mangled `_poop_*` binding key.

    Derived rather than tabulated: a table is a second list to keep in step
    with `BINDINGS`, and the whole point of this module's build is that a new
    transformer cannot be wired into one place and forgotten in another.
    `iskeyword` restores the trailing underscore POOP spells its keyword
    substitutes with (`raise_`), so a binding named after a keyword would read
    as the message a program writes.
    """
    stem = key.removeprefix("_poop_")
    for suffix in _HELPER_SUFFIXES:
        stem = stem.removesuffix(suffix)
    return f"{stem}_" if iskeyword(stem) else stem


def _merge_bindings(sources: list[dict[str, object]]) -> dict[str, object]:
    """Fold binding sources into one namespace, refusing duplicate keys.

    A later source silently overwriting an earlier binding is the failure this
    guards: it surfaces the collision at import time instead of letting a new
    transformer shadow an existing name.

    Every function binding is also cloaked on the way through. The key stays
    mangled — `no_poop_prefix` reserves it — but CPython builds a wrong-arity
    message from the callee's `__qualname__`, which would name `_poop_range()`,
    a spelling the interpreter refuses if the reader types it back, or, for a
    factory-built collection helper, `make_iterable_from.<locals>._from()`.
    Class bindings need nothing here; `cloak` already covers them at their
    definition, and so does a function a program names, such as `namedtuple`:
    here it is still an import nobody resolved.
    """
    counts = Counter(*src for src in sources)
    if dup := sorted(key for key, n in counts.items() if n > 1):
        raise RuntimeError(
            f"poop.transformers: duplicate bindings across sources: {dup}"
        )
    namespace: dict[str, object] = {**src for src in sources}
    for key, value in namespace.items():
        if isinstance(value, FunctionType):
            cloak_callable(value, _spelling(key))
    return namespace


DEFAULT_NAMESPACE: Mapping[str, object] = MappingProxyType(
    _merge_bindings(_BINDING_SOURCES)
)

# The names the rewriters claim in every position, Store included: rebinding
# one retargets the interpreter's internals, so `no_builtin_shadow` reserves
# them. Derived from the rewriters, as `DEFAULT_NAMESPACE` is from the
# bindings, so a new rewriter cannot ship without its reservation.
RESERVED_NAMES: frozenset[str] = frozenset(
    *getattr(cls.rewriter, "names", ()) for cls in _TRANSFORMER_CLASSES
)
