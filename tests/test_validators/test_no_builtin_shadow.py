import ast

import pytest

from poop.errors import ValidationError
from poop.transformers import RESERVED_NAMES
from poop.types.exceptions import MIRROR_ALIASES, MIRRORS
from poop.validators.no_builtin_shadow import NoBuiltinShadowValidator


def test_assign_to_str_raises() -> None:
    tree = ast.parse("str = 'hello'")
    with pytest.raises(ValidationError, match="POOP builtin name"):
        NoBuiltinShadowValidator().validate(tree)


def test_assign_to_int_raises() -> None:
    tree = ast.parse("int = 5")
    with pytest.raises(ValidationError, match="'int'"):
        NoBuiltinShadowValidator().validate(tree)


def test_function_scope_assign_to_str_raises() -> None:
    tree = ast.parse(
        "class App:\n    def run(self):\n        str = 'x'\n        return str"
    )
    with pytest.raises(ValidationError, match="POOP builtin name"):
        NoBuiltinShadowValidator().validate(tree)


def test_parameter_named_dict_raises() -> None:
    tree = ast.parse("class Tag:\n    def __init__(self, dict):\n        return dict")
    with pytest.raises(ValidationError, match="POOP builtin name"):
        NoBuiltinShadowValidator().validate(tree)


def test_lambda_parameter_named_list_raises() -> None:
    tree = ast.parse("f = lambda list: list")
    with pytest.raises(ValidationError, match="POOP builtin name"):
        NoBuiltinShadowValidator().validate(tree)


def test_class_named_int_raises() -> None:
    tree = ast.parse("class int:\n    pass")
    with pytest.raises(ValidationError, match="POOP builtin name"):
        NoBuiltinShadowValidator().validate(tree)


def test_assign_to_slice_raises() -> None:
    # `slice` is rewritten to `_poop_slice` by SliceTransformer, so rebinding
    # it would silently clobber the runtime's Slice class.
    tree = ast.parse("slice = 3")
    with pytest.raises(ValidationError, match="'slice'"):
        NoBuiltinShadowValidator().validate(tree)


def test_constructor_call_passes() -> None:
    # Using the builtins as constructors is fine — only rebinding is blocked.
    tree = ast.parse("x = int('5')\ny = list((1, 2))")
    NoBuiltinShadowValidator().validate(tree)


def test_ordinary_name_passes() -> None:
    tree = ast.parse("integer = 5\nmy_list = (1, 2)")
    NoBuiltinShadowValidator().validate(tree)


def test_nested_def_named_dict_raises() -> None:
    # Nested defs bind a local name, so `def dict(): ...` inside a method
    # shadows the builtin the transformers rely on.
    source = (
        "class Demo:\n    def run(self):\n        def dict():\n            return 1"
    )
    tree = ast.parse(source)
    with pytest.raises(ValidationError, match="'dict'"):
        NoBuiltinShadowValidator().validate(tree)


def test_method_named_dict_is_fine() -> None:
    # Methods bind as class attributes, not in the enclosing scope.
    tree = ast.parse("class Demo:\n    def dict(self):\n        pass")
    NoBuiltinShadowValidator().validate(tree)


def test_assign_to_object_raises() -> None:
    # ObjectTransformer rewrites `object`/`Object` to `_poop_object` in every
    # position, Store included, so `object = 5` silently clobbers the root
    # class — the exact corruption this validator exists to stop.
    tree = ast.parse("object = 5")
    with pytest.raises(ValidationError, match="'object'"):
        NoBuiltinShadowValidator().validate(tree)


def test_assign_to_capital_object_raises() -> None:
    tree = ast.parse("Object = 5")
    with pytest.raises(ValidationError, match="'Object'"):
        NoBuiltinShadowValidator().validate(tree)


def test_parameter_named_object_raises() -> None:
    # Same hazard as a parameter named `dict`: body references rewrite to the
    # root class, not the argument.
    tree = ast.parse(
        "class Tag:\n    def __init__(self, object):\n        return object"
    )
    with pytest.raises(ValidationError, match="'object'"):
        NoBuiltinShadowValidator().validate(tree)


def test_object_as_base_class_is_fine() -> None:
    # Naming `Object`/`object` as a base is the sanctioned spelling; only
    # rebinding is blocked.
    tree = ast.parse("class Foo(Object):\n    pass\nclass Bar(object):\n    pass")
    NoBuiltinShadowValidator().validate(tree)


def test_assign_to_ellipsis_raises() -> None:
    # EllipsisTransformer rewrites the name *and* the `...` literal to
    # `_poop_ellipsis`, so `Ellipsis = 5` made `...` itself answer 5.
    tree = ast.parse("Ellipsis = 5")
    with pytest.raises(ValidationError, match="'Ellipsis'"):
        NoBuiltinShadowValidator().validate(tree)


def test_parameter_named_ellipsis_raises() -> None:
    tree = ast.parse(
        "class Tag:\n    def hold(self, Ellipsis):\n        return Ellipsis"
    )
    with pytest.raises(ValidationError, match="'Ellipsis'"):
        NoBuiltinShadowValidator().validate(tree)


# --- the exception mirrors ---
#
# Three binding shapes, because the failure differs by shape: an assignment
# target *is* an `ast.Name` and so gets rewritten (clobbering the mirror),
# while a parameter and a class name are not — they keep their spelling while
# every read of them in the body resolves to the mirror instead.


def test_assign_to_mirror_raises() -> None:
    tree = ast.parse("ValueError = 5")
    with pytest.raises(ValidationError, match="'ValueError'"):
        NoBuiltinShadowValidator().validate(tree)


def test_parameter_named_mirror_raises() -> None:
    tree = ast.parse(
        "class Box:\n    def hold(self, ValueError):\n        return ValueError"
    )
    with pytest.raises(ValidationError, match="'ValueError'"):
        NoBuiltinShadowValidator().validate(tree)


def test_lambda_parameter_named_mirror_raises() -> None:
    tree = ast.parse("b = lambda KeyError: KeyError")
    with pytest.raises(ValidationError, match="'KeyError'"):
        NoBuiltinShadowValidator().validate(tree)


def test_class_named_mirror_raises() -> None:
    tree = ast.parse("class KeyError:\n    pass")
    with pytest.raises(ValidationError, match="'KeyError'"):
        NoBuiltinShadowValidator().validate(tree)


def test_every_mirror_is_reserved() -> None:
    """Derived from MIRRORS, so a new mirror cannot be added unreserved."""
    for name in MIRRORS:
        tree = ast.parse(f"{name} = 5")
        with pytest.raises(ValidationError, match=f"'{name}'"):
            NoBuiltinShadowValidator().validate(tree)


def test_mirror_as_base_class_is_fine() -> None:
    # `class MyErr(ValueError)` is the sanctioned spelling of a user error, and
    # a method may still be named after a mirror — it binds as a class
    # attribute, not in the enclosing scope.
    tree = ast.parse(
        "class MyErr(ValueError):\n    pass\n"
        "class Demo:\n    def ValueError(self):\n        pass"
    )
    NoBuiltinShadowValidator().validate(tree)


def test_raising_a_mirror_is_fine() -> None:
    tree = ast.parse('ValueError.raise_("boom")')
    NoBuiltinShadowValidator().validate(tree)


def test_the_reserved_names_are_every_spelling_a_rewriter_claims() -> None:
    """Pinned so a rewriter that stops declaring its names is noticed.

    The set is derived from the rewriters; this is the list it replaced.
    """
    assert (
        frozenset(
            {
                "object",
                "Object",
                "bool",
                "int",
                "float",
                "complex",
                "str",
                "bytes",
                "bytearray",
                "memoryview",
                "list",
                "tuple",
                "dict",
                "set",
                "frozenset",
                "frozendict",
                "sentinel",
                "range",
                "slice",
                "enumerate",
                "zip",
                "Ellipsis",
                *MIRRORS,
                "CancelledError",
                *MIRROR_ALIASES,
            }
        )
        == RESERVED_NAMES
    )
    # The mirrors come from `_ExceptionRewriter.names`, not from a union the
    # validator kept by hand: a new mirror is reserved the day it is added.
    assert "ValueError" in RESERVED_NAMES


@pytest.mark.parametrize("name", sorted(RESERVED_NAMES))
def test_every_reserved_name_is_refused_as_a_target(name: str) -> None:
    with pytest.raises(ValidationError, match=f"^{name!r} is a POOP builtin name"):
        NoBuiltinShadowValidator().validate(ast.parse(f"{name} = 5"))


def test_del_of_a_builtin_name_raises() -> None:
    tree = ast.parse("del Object")
    with pytest.raises(
        ValidationError, match="'Object' is a POOP builtin name; it cannot be deleted"
    ):
        NoBuiltinShadowValidator().validate(tree)


def test_del_of_a_program_name_passes() -> None:
    NoBuiltinShadowValidator().validate(ast.parse("x = 1\ndel x"))
