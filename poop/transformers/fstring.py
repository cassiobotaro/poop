import ast

from poop.transformers.base import BaseTransformer


def _escaped(text: str) -> str:
    """`text` as the literal part of a template, its braces doubled."""
    return text.replace("{", "{{").replace("}", "}}")


class _FstringRewriter(ast.NodeTransformer):
    """`f"Hi {name!r:>8}"` → `"Hi {!r:>8}".format(name)`, a message send.

    An f-string hides its message sends inside a literal; the rewrite sends
    them to `Str.format`, POOP's template, which formats each value as the
    f-string would (ADR 263).
    The values are handed over in the order they are written, a nested spec's
    after its own field's, which is the order `str.format` numbers a bare `{}`
    in. A debugging `{x=}` is already a literal and a `!r` field in the tree
    Python's parser builds.
    """

    def visit_JoinedStr(self, node: ast.JoinedStr) -> ast.AST:
        values: list[ast.expr] = []
        template = self._template(node.values, values)
        call = ast.Call(
            func=ast.Attribute(
                value=ast.Constant(value=template), attr="format", ctx=ast.Load()
            ),
            args=values,
            keywords=[],
        )
        return ast.copy_location(call, node)

    def _template(self, parts: list[ast.expr], values: list[ast.expr]) -> str:
        pieces: list[str] = []
        for part in parts:
            if isinstance(part, ast.FormattedValue):
                values.append(self.visit(part.value))
                conversion = "" if part.conversion == -1 else f"!{chr(part.conversion)}"
                # The parser builds a spec as a `JoinedStr` of its own.
                spec = (
                    ":" + self._template(part.format_spec.values, values)
                    if isinstance(part.format_spec, ast.JoinedStr)
                    else ""
                )
                pieces.append("{" + conversion + spec + "}")
            else:
                # A `JoinedStr` holds only `Constant` strs between its fields.
                pieces.append(_escaped(str(ast.literal_eval(part))))
        return "".join(pieces)


class FstringTransformer(BaseTransformer):
    """Rewrites an f-string into a template sent `format`."""

    rewriter = _FstringRewriter
