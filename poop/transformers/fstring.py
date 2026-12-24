import ast

from poop.transformers.base import BaseTransformer


def _escaped(text: str) -> str:
    """`text` as the literal part of a template, its braces doubled."""
    return text.replace("{", "{{").replace("}", "}}")


class _FstringRewriter(ast.NodeTransformer):
    """`f"Hi {name!r:>8}!"` → `"Hi {!r:>8}!".format(name)`, a message send.

    An f-string hides its message sends inside a literal; the rewrite sends
    them to `Str.format`, POOP's template, which formats each value as the
    f-string would (ADR 263).
    An f-string formats each field before it evaluates the next, so each field
    gets a template of its own and the texts are added:
    `"{}".format(xs) + " {}".format(xs.pop())` (ADR 299). A debugging `{x=}`
    is already a literal and a `!r` field in the tree Python's parser builds.
    """

    def visit_JoinedStr(self, node: ast.JoinedStr) -> ast.AST:
        return ast.copy_location(self._joined(node.values), node)

    def _joined(self, parts: list[ast.expr]) -> ast.expr:
        """The text of `parts`, one template per field, literals beside them."""
        templates: list[tuple[str, list[ast.expr]]] = [("", [])]
        for part in parts:
            text, values = templates[-1]
            if not isinstance(part, ast.FormattedValue):
                # A `JoinedStr` holds only `Constant` strs between its fields.
                templates[-1] = (text + _escaped(str(ast.literal_eval(part))), values)
                continue
            field, added = self._field(part)
            if values:
                templates.append((field, added))
            else:
                templates[-1] = (text + field, added)
        first, *rest = (_sent_format(*template) for template in templates)
        for call in rest:
            first = ast.BinOp(left=first, op=ast.Add(), right=call)
        return first

    def _field(self, part: ast.FormattedValue) -> tuple[str, list[ast.expr]]:
        """The `{…}` of one field, and the values it takes."""
        value = self.visit(part.value)
        conversion = "" if part.conversion == -1 else f"!{chr(part.conversion)}"
        # The parser builds a spec as a `JoinedStr` of its own.
        spec = part.format_spec
        if not isinstance(spec, ast.JoinedStr):
            return "{" + conversion + "}", [value]
        if all(isinstance(piece, ast.Constant) for piece in spec.values):
            text = "".join(str(ast.literal_eval(piece)) for piece in spec.values)
            return "{" + conversion + ":" + _escaped(text) + "}", [value]
        return "{" + conversion + ":{}}", [value, self._joined(spec.values)]


def _sent_format(template: str, values: list[ast.expr]) -> ast.expr:
    return ast.Call(
        func=ast.Attribute(
            value=ast.Constant(value=template), attr="format", ctx=ast.Load()
        ),
        args=values,
        keywords=[],
    )


class FstringTransformer(BaseTransformer):
    """Rewrites an f-string into templates sent `format`, one per field."""

    rewriter = _FstringRewriter
