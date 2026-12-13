import ast

from poop.validators._node import NodeValidator

# An f-string is rewritten into a template sent `format` (ADR 346). A t-string
# answers a `Template`, whose interpolations hold the raw values, so it stays
# refused.


class NoFstringValidator(NodeValidator):
    messages = {
        ast.TemplateStr: (
            "t-strings are forbidden — the {...} interpolation yields a raw "
            'Template, bypassing POOP Str; write an f-string, e.g. f"count: {n}"'
        ),
    }
