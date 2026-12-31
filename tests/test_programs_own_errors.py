"""A wrapper that rewords an error lets the program's own error through.

A wrapper catches what a native call raised and raises it again, worded as
POOP words it. The program's code runs inside many of those calls — a block
the call takes, a method Python's protocol reaches, a signal handler that
fires while the call waits — and what it raised must reach it with its class,
its words and its cause. Each handler that raises an error of its own first
hands the caught one to `reraise_programs_own`, or tests `PoopExcMeta` itself.
Like `test_mirrored_raises`, the rule is a sweep: a per-site test cannot stop
the next wrapper from leaving the call out.
"""

import ast
from typing import TYPE_CHECKING

from tests._support import REPO_ROOT

if TYPE_CHECKING:
    from pathlib import Path

# Errors a handler is right to turn into something else: the end of a run, a
# stop, and POOP's own refusals before any program code runs.
_LET_THROUGH = {
    "GeneratorExit",
    "KeyboardInterrupt",
    "PoopError",
    "StopAsyncIteration",
    "StopIteration",
    "SystemExit",
}

# `file:function` -> why its handler takes the program's error on purpose.
_EXEMPT: dict[str, str] = {
    "poop/types/logging_config.py:add_filters": (
        "names the filter that failed and keeps the error as the cause, as Python does"
    ),
    "poop/types/unittest_.py:_raised": (
        "assertRaises catches the program's error to check it, as Python's does"
    ),
    "poop/types/pickle_.py:save": (
        "carries every error past pickle's add_note, unchanged, to dump_walked"
    ),
    "poop/types/pickle_.py:dump_walked": ("raises again, unchanged, what save carried"),
    "poop/types/xmlrpc_server.py:call": (
        "hands the program's Fault to Python's server, which sends it to the client"
    ),
    "poop/types/_session.py:send": (
        "lets Python's session read a refusal, and _network.answer raises the "
        "program's again"
    ),
}

# What a handler calls, or tests, to let the program's error through.
_GUARDS = ("reraise_programs_own", "PoopExcMeta", "reword_if_native")


def _handlers(path: Path) -> list[tuple[str, ast.ExceptHandler]]:
    """Every handler in `path` that raises an error other than the caught one."""
    found: list[tuple[str, ast.ExceptHandler]] = []

    def visit(node: ast.AST, function: str) -> None:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            function = node.name
        if isinstance(node, ast.ExceptHandler) and _raises_another(node):
            found.append((function, node))
        for child in ast.iter_child_nodes(node):
            visit(child, function)

    visit(ast.parse(path.read_text(encoding="utf-8")), "")
    return found


def _raises_another(handler: ast.ExceptHandler) -> bool:
    if handler.type is None:
        return False
    caught = {
        node.id if isinstance(node, ast.Name) else node.attr
        for node in ast.walk(handler.type)
        if isinstance(node, ast.Name | ast.Attribute)
    }
    if caught & _LET_THROUGH:
        return False
    return any(
        isinstance(node, ast.Raise)
        and node.exc is not None
        and not (
            handler.name is not None
            and isinstance(node.exc, ast.Name)
            and node.exc.id == handler.name
        )
        for node in ast.walk(handler)
    )


def _guarded(handler: ast.ExceptHandler) -> bool:
    body = "\n".join(ast.unparse(statement) for statement in handler.body)
    return any(guard in body for guard in _GUARDS)


def test_every_rewording_handler_lets_the_program_s_error_through() -> None:
    offenders = []
    for path in sorted((REPO_ROOT / "poop" / "types").rglob("*.py")):
        relative = path.relative_to(REPO_ROOT).as_posix()
        for function, handler in _handlers(path):
            if f"{relative}:{function}" in _EXEMPT or _guarded(handler):
                continue
            offenders.append(f"{relative}:{handler.lineno} in {function}")
    assert offenders == [], (
        "call reraise_programs_own(exc) first in the handler — the program's "
        "own error, raised by a block, a method or a signal handler, reaches it "
        "as raised"
    )


def test_every_exemption_names_a_handler_that_needs_it() -> None:
    needed = set()
    for path in sorted((REPO_ROOT / "poop" / "types").rglob("*.py")):
        relative = path.relative_to(REPO_ROOT).as_posix()
        needed |= {
            f"{relative}:{function}"
            for function, handler in _handlers(path)
            if not _guarded(handler)
        }
    assert set(_EXEMPT) <= needed
