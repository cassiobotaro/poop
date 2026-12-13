import ast

from poop.validators._node import NodeValidator


class NoTryValidator(NodeValidator):
    messages = {
        ast.Try: "try/except is forbidden — use Try(block).except_(ExcType, handler).run() instead",
        # Banned as `try` is, for the same builder: `except_star` splits a
        # group as `except*` does (ADR 349).
        ast.TryStar: "try/except* is forbidden — use Try(block).except_star(ExcType, handler).run() instead",
    }
