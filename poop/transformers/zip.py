from poop.transformers.base import BaseTransformer, BuiltinRewriter
from poop.types import mirrors
from poop.types._alias import builtin_alias
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import to_boolean
from poop.types.zip import Zip


def _poop_zip(*sources: object, **kwargs: object) -> Zip:
    # `zip` is the one converter that legitimately takes any number of
    # positional arguments, so `refuse_extra_arguments` has nothing to count
    # here — only the keyword half applies, and `strict` is the single real one.
    unexpected = next((name for name in kwargs if name != "strict"), None)
    if unexpected is not None:
        raise mirrors.TypeError(
            f"zip takes no keyword argument {unexpected!r} — "
            "it is built from collections and an optional strict"
        )
    strict = kwargs.get("strict")

    if _is_absent(strict):
        return Zip(*sources, strict=None)
    flag = as_flag(strict)
    if flag is not None:
        return Zip(*sources, strict=to_boolean(flag))
    raise mirrors.TypeError(f"strict must be bool, got {type(strict).__qualname__}")


class _ZipRewriter(BuiltinRewriter):
    builtin = "zip"
    call_target = "_poop_zip"
    name_target = "_poop_zip_cls"


class ZipTransformer(BaseTransformer):
    rewriter = _ZipRewriter
    BINDINGS = {
        "_poop_zip": _poop_zip,
        "_poop_zip_cls": builtin_alias(Zip, _poop_zip, "zip"),
    }
