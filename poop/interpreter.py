from operator import attrgetter
from typing import TYPE_CHECKING

from poop.errors import ParseError, TransformError, ValidationError
from poop.executor import execute, remember_source
from poop.explain import forbidden_calls, snippet_for
from poop.parser import parse, parse_error
from poop.transformers import DEFAULT_NAMESPACE, DEFAULT_TRANSFORMERS
from poop.validators import DEFAULT_VALIDATORS

if TYPE_CHECKING:
    import ast
    from collections.abc import Callable, Mapping, Sequence

    from poop.errors import PoopError
    from poop.transformers import Transformer
    from poop.validators import Validator


def _position(error: ParseError) -> tuple[int, int]:
    """Where `error` points: its line, then its column. A missing one is 0."""
    return error.lineno or 0, error.col_offset or 0


class Interpreter:
    def __init__(
        self,
        validators: Sequence[Validator] | None = None,
        transformers: Sequence[Transformer] | None = None,
        namespace: Mapping[str, object] | None = None,
    ) -> None:
        # Tuples of what the caller passed, not the sequences themselves: a
        # caller's list can change after this, and `validators` hands the
        # tuple out, which no one outside can change either.
        self._validators: tuple[Validator, ...] = tuple(
            validators if validators is not None else DEFAULT_VALIDATORS
        )
        self._transformers: tuple[Transformer, ...] = tuple(
            transformers if transformers is not None else DEFAULT_TRANSFORMERS
        )
        self._namespace: Mapping[str, object] = (
            namespace if namespace is not None else DEFAULT_NAMESPACE
        )

    @property
    def validators(self) -> tuple[Validator, ...]:
        return self._validators

    def new_namespace(self) -> dict[str, object]:
        """A fresh copy of the namespace programs run against."""
        return dict(self._namespace)

    def run_source(
        self,
        source: str,
        filename: str = "<string>",
        *,
        namespace: dict[str, object] | None = None,
        on_failure: Callable[[PoopError], None] | None = None,
    ) -> None:
        tree = self.transform_source(source, filename)
        if namespace is None:
            namespace = self.new_namespace()
        remember_source(namespace, filename, source)
        execute(tree, filename=filename, namespace=namespace, on_failure=on_failure)

    def validate_all(
        self, source: str, filename: str = "<string>"
    ) -> list[ValidationError]:
        """Every rejection in the file, in source order.

        `validate` stops at the first error per validator and emits in
        DEFAULT_VALIDATORS order, so it reports one `if` out of three, and
        errors on lines 2, 3, 4, 5 come back from it as 3, 5, 2, 4. Collecting
        reports every occurrence; sorting puts them in the order they are read
        in.
        """
        tree: ast.Module = parse(source, filename, self._explained)
        return sorted(
            (
                error
                for validator in self._validators
                for error in validator.collect(tree)
            ),
            key=attrgetter("lineno", "col_offset"),
        )

    def explain(self, construct: str) -> list[str]:
        """The sentences this interpreter's validators answer for `construct`.

        Empty for a construct with no topic and for one these validators
        allow: a caller that must tell the two apart asks `snippet_for`. Its
        own validators, so an interpreter built with another set explains
        that set's bans.
        """
        snippet = snippet_for(construct, forbidden_calls(self._validators))
        if snippet is None:
            return []
        return [error.message for error in self.validate_all(snippet, "<explain>")]

    def _explained(self, construct: str) -> str | None:
        """The first of `explain`'s sentences: what a syntax hint quotes."""
        sentences = self.explain(construct)
        return sentences[0] if sentences else None

    def parse_error(self, exc: SyntaxError, source: str) -> ParseError:
        """The `ParseError` for `source`, which `codeop` refused with `exc`.

        For the REPL. `codeop` compiles an input with no newline after it,
        and CPython's position for a mistake at the token that ends a line is
        then lost: offset 0, or a column short. So the report is the one a
        file's parse of the same text gives, hinted as `parse` hints
        (`doc/adr/0088-the-repl-reports-a-syntax-error-as-a-file-s-parser-does.md`).

        Two texts keep `exc`'s report. One a file's parser accepts: `return`
        at the prompt is refused by `compile`, after the parse. And one whose
        mistake is inside a bracket still open: a file ends where the input
        stops, so its parser goes back to the bracket, behind the mistake
        `codeop` met
        (`doc/adr/0090-the-repl-shows-the-report-that-points-further-into-the-input.md`).
        """
        at_the_prompt = parse_error(exc, self._explained)
        try:
            parse(source, explain=self._explained)
        except ParseError as as_a_file:
            # On a tie the file's: where both point at one place it has the
            # sentence, and the prompt's column may be the one it lost.
            if _position(at_the_prompt) <= _position(as_a_file):
                return as_a_file
        return at_the_prompt

    def run_source_repl(
        self, source: str, namespace: dict[str, object], filename: str = "<repl>"
    ) -> None:
        # Each REPL input needs its own filename: a traceback carries frames
        # from functions defined in *earlier* inputs too, and their line
        # numbers count against that earlier buffer. A per-input filename lets
        # the executor keep only frames from the input being run, so a reported
        # line always exists in the source shown alongside it.
        tree = self.transform_source(source, filename=filename)
        remember_source(namespace, filename, source)
        execute(tree, filename=filename, namespace=namespace, mode="single")

    def transform_source(self, source: str, filename: str = "<string>") -> ast.Module:
        tree: ast.Module = parse(source, filename, self._explained)
        for validator in self._validators:
            validator.validate(tree)
        for transformer in self._transformers:
            try:
                tree = transformer.transform(tree)
            except Exception as exc:
                raise TransformError(str(exc), type(transformer).__name__) from exc
        return tree
