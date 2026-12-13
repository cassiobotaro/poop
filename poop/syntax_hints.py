"""POOP's hint for a syntax error, read off CPython's own report.

POOP parses with CPython's parser, so a syntax error arrives as CPython words
it. For most mistakes that sentence is right. For the ones POOP itself
invites it says nothing about the fix, or recommends a construct POOP bans:
`1.print()` answers `invalid decimal literal`.

`hinted` reads what a `SyntaxError` carries — its sentence, the offending
line, the offset into it and, for one family, where its range ends — and
answers the sentence to show, or `None` to keep CPython's. Every family tests the sentence first, so one that
CPython rewords stops matching and its own text is shown, which is what the
reader had before (`doc/adr/0086-a-syntax-error-is-hinted-from-cpython-s-own-report.md`).

The last families are the spellings a reader brings from Smalltalk. One of
them, a message written without its dot, shares its report with a slip such
as `x = y z`, so its hint opens with "if"
(`doc/adr/0087-a-smalltalk-spelling-is-hinted-and-a-guess-says-if.md`).
Inside brackets it shares CPython's report of a missing comma, and the hint
follows CPython's own question
(`doc/adr/0089-a-message-with-no-dot-is-hinted-inside-brackets-after-cpython-s-sentence.md`).
"""

import keyword
import re
from typing import TYPE_CHECKING

from poop.types._selectors import SMALLTALK_SELECTORS

if TYPE_CHECKING:
    from collections.abc import Callable

# The validators' own sentence for a construct, or `None` when they have
# none: how a hint speaks for a validator without copying it.
type Explain = Callable[[str], str | None]

# A decimal integer literal at the end of the text, not the tail of a name or
# of a float.
_DECIMAL_LITERAL = re.compile(r"(?<![\w.])\d[\d_]*$")
_DOT_THEN_NAME = re.compile(r"\.([^\W\d]\w*)")
_LAST_WORD = re.compile(r"\w+$")
# What a minus follows when it is the sign of a literal and not a subtraction.
_BEFORE_A_SIGN = frozenset("=([{,:;+-*/%<>&|^~!@")


def _is_a_sign(preceding: str) -> bool:
    """Whether a `-` after `preceding` negates what follows it.

    After nothing, an operator, an opening bracket or a keyword it is a sign:
    `x = -1`, `f(-1)`, `lambda: -1`, `y if -1`. After a value it subtracts:
    `a - 1`, `f(a) - 1`.
    """
    stripped = preceding.rstrip()
    if not stripped or stripped[-1] in _BEFORE_A_SIGN:
        return True
    word = _LAST_WORD.search(stripped)
    return word is not None and keyword.iskeyword(word.group())


def _a_message_to_a_number(msg: str, before: str, at: str) -> str | None:
    # `1.print()`: CPython reads `1.` as the start of a float and stops at the
    # name. The offset is at the dot.
    if msg != "invalid decimal literal":
        return None
    selector = _DOT_THEN_NAME.prefixmatch(at)
    literal = _DECIMAL_LITERAL.search(before)
    if selector is None or literal is None:
        return None
    number = literal.group()
    preceding = before[: literal.start()]
    if preceding.endswith("-") and _is_a_sign(preceding[:-1]):
        number = f"-{number}"
    return (
        f"{msg} — a number takes a message in parentheses: "
        f"({number}).{selector.group(1)}(…)"
    )


# `Missing parentheses in call to 'print'. Did you mean print(...)?` — what
# CPython says for the two statements Python 2 had, `print` and `exec`.
_LEGACY_STATEMENT = re.compile(r"^Missing parentheses in call to '(\w+)'\.")


def _a_legacy_statement(msg: str, explain: Explain | None) -> str | None:
    # CPython recommends the call, which a validator refuses: the reader
    # would add the parentheses and be told no a second time. Answered with
    # what that second refusal says.
    statement = _LEGACY_STATEMENT.prefixmatch(msg)
    if statement is None or explain is None:
        return None
    return explain(statement.group(1))


_OPENING, _CLOSING = "([{", ")]}"


def _outline(text: str) -> tuple[str, list[int]]:
    """`text` with its string literals blanked, and each character's depth.

    What the families read a line's shape off: a bracket or an operator
    inside a string is neither, and a comma inside a call's own parentheses
    is not at the level of the code around the call. The depth of a bracket
    is the depth outside it. A string left open at the end of the line is
    blanked to the end, which is all a one-line reading can know of it.
    """
    blanked: list[str] = []
    depths: list[int] = []
    depth = 0
    quote = ""
    escaped = False
    for char in text:
        if quote:
            closes = char == quote and not escaped
            escaped = char == "\\" and not escaped
            blanked.append(char if closes else " ")
            depths.append(depth)
            if closes:
                quote = ""
            continue
        if char in "\"'":
            quote = char
        if char in _CLOSING:
            depth -= 1
        blanked.append(char)
        depths.append(depth)
        if char in _OPENING:
            depth += 1
    return "".join(blanked), depths


# What CPython says for an assignment whose target is a call: plain,
# augmented, and spelled `:=`. "Function call" is its name for a message
# send, and its `==` is no help to someone who meant to store.
_ASSIGNED_TO_A_CALL = frozenset(
    {
        "cannot assign to function call here. Maybe you meant '==' instead of '='?",
        "'function call' is an illegal expression for augmented assignment",
        "cannot use assignment expressions with function call",
    }
)
# An assignment operator, `:=`, augmented or plain, and no comparison.
_ASSIGNMENT = re.compile(r":=|(?:\*\*|//|>>|<<|[-+*/%@&|^])=|(?<![=!<>])=(?!=)")
_SENDS_AT = re.compile(r"\.\s*at\s*$")


def _sends_at(target: str) -> bool:
    """Whether the call `target` ends in is a send of `at`."""
    blanked, depths = _outline(target.rstrip())
    if not blanked.endswith(")"):
        return False
    # The parenthesis that opens the last call: the nearest one before the
    # end at the closing parenthesis's own depth.
    opening = max(
        index
        for index, char in enumerate(blanked)
        if char == "(" and depths[index] == depths[-1]
    )
    return _SENDS_AT.search(blanked[:opening]) is not None


def _an_assignment_to_an_answer(msg: str, at: str) -> str | None:
    # `x.at(0) = 3`: the offset is at the start of the target.
    if msg not in _ASSIGNED_TO_A_CALL:
        return None
    blanked, depths = _outline(at)
    operator = next(
        (
            found
            for found in _ASSIGNMENT.finditer(blanked)
            if depths[found.start()] == 0
        ),
        None,
    )
    target = at if operator is None else at[: operator.start()]
    if _sends_at(target):
        remedy = "to change an element, write obj.at_put(key, value)"
    else:
        remedy = "assign to a name, or send a message that changes the object"
    return f"cannot assign to the answer of a message — {remedy}"


_ONE_EXPRESSION = "a block holds one expression, not a statement"
_CANNOT_ASSIGN = (
    "it cannot assign — send a message that changes an object, "
    "such as obj.set_attr(name, value)"
)

# The statements a validator forbids, each with the `:explain` topic whose
# sentence says what to write instead. `from` opens an import.
FORBIDDEN_STATEMENTS: dict[str, str] = {
    "raise": "raise",
    "assert": "assert",
    "import": "import",
    "from": "import",
    "if": "if",
    "for": "for",
    "while": "while",
    "try": "try",
    "with": "with",
    "global": "global",
    "def": "def",
}
# The statements with a remedy of the hint's own: no validator refuses them,
# since outside a block each is legal.
_OWN_REMEDY = {
    "return": "a block answers its expression — drop the return",
    "pass": "a block that does nothing is lambda: None",
    "del": "it cannot delete — write del on a line of its own, or send obj.del_attr(name)",
    "yield": "it yields in parentheses, as in lambda x: (yield x)",
}
# Smalltalk's `^`, which is `return` spelled with an operator.
_DROP_THE_CARET = "a block answers its expression — drop the ^"
# What CPython says when the block itself is the assignment's target: the
# line opens with the `lambda`, and `=` or `:=` follows its expression.
_ASSIGNED_TO_A_BLOCK = frozenset(
    {"cannot assign to lambda", "cannot use assignment expressions with lambda"}
)
# The rest of what can open a statement and not an expression.
_OTHER_STATEMENTS = frozenset({"break", "continue", "nonlocal", "class", "async"})

# A `lambda`, its parameters and its colon. Read off a line whose strings are
# blanked, so a colon in a default that is a string is not the block's.
_BLOCK_OPENING = re.compile(r"\blambda\b[^:]*:")
_FIRST_WORD = re.compile(r"[a-z]+\b")
# The operators CPython stops at inside a block's expression: an augmented
# assignment, and `:=` with no parentheses around it.
_ASSIGNS_IN_A_BLOCK = re.compile(r":=|(?:\*\*|//|>>|<<|[-+*/%@&|^])=")


def _a_statement_keyword(at: str, explain: Explain | None) -> str | None:
    """What to say of the statement keyword `at` begins with, if it is one."""
    word = _FIRST_WORD.prefixmatch(at)
    if word is None:
        return None
    keyword_ = word.group()
    if keyword_ in _OWN_REMEDY:
        return _OWN_REMEDY[keyword_]
    if keyword_ in FORBIDDEN_STATEMENTS:
        quoted = explain(FORBIDDEN_STATEMENTS[keyword_]) if explain else None
        return quoted or f"{keyword_} is one"
    return f"{keyword_} is one" if keyword_ in _OTHER_STATEMENTS else None


def _still_in_the_block(blanked: str, depths: list[int], colon: int) -> bool:
    """Whether the end of `blanked` is inside the expression after `colon`.

    A block's expression ends at a comma or a semicolon at its own level, or
    at the bracket that closes what the block was written in:
    `f(lambda: 1, x += 1)` has left its block before the `+=`, and
    `f(lambda: g(a, b) += 1)` has not.
    """
    level = depths[colon]
    return all(
        depths[index] > level or (depths[index] == level and blanked[index] not in ",;")
        for index in range(colon + 1, len(blanked))
    )


def _a_statement_in_a_block(
    msg: str, before: str, at: str, explain: Explain | None
) -> str | None:
    # CPython reports an assignment in a block three ways and any other
    # statement one: a sentence that names the `lambda` as the target and
    # `expression cannot contain assignment`, both at the `lambda`; `invalid
    # syntax` at an augmented operator or a `:=`; and `invalid syntax` at the
    # keyword, or at the `^` Smalltalk answers with.
    if msg in _ASSIGNED_TO_A_BLOCK or (
        msg.startswith("expression cannot contain assignment")
        and at.startswith("lambda")
    ):
        return f"{_ONE_EXPRESSION}; {_CANNOT_ASSIGN}"
    if msg != "invalid syntax":
        return None
    blanked, depths = _outline(before)
    openings = list(_BLOCK_OPENING.finditer(blanked))
    if not openings:
        return None
    colon = openings[-1].end() - 1
    if not blanked[colon + 1 :].strip():
        # Directly after the colon: only a keyword or a caret there is a
        # statement.
        remedy = (
            _DROP_THE_CARET if at.startswith("^") else _a_statement_keyword(at, explain)
        )
        return None if remedy is None else f"{_ONE_EXPRESSION}; {remedy}"
    if _ASSIGNS_IN_A_BLOCK.prefixmatch(at) and _still_in_the_block(
        blanked, depths, colon
    ):
        return f"{_ONE_EXPRESSION}; {_CANNOT_ASSIGN}"
    return None


# `cannot use assignment expressions with attribute`, `… with subscript`: what
# CPython says for `:=` after a target that is no name.
_WALRUS_TARGET = "cannot use assignment expressions with "
_WITH_EQUALS = "an assignment is written with =, not :="


def _depth_after(text: str) -> int:
    """How many brackets `text` leaves open."""
    # A character's depth is the depth before it, so one more is asked for.
    return _outline(f"{text} ")[1][-1]


def _an_assignment_with_a_colon(msg: str, before: str, at: str) -> str | None:
    # `x := 1`, Smalltalk's assignment. CPython takes `:=` only inside an
    # expression: as a statement it is `invalid syntax` at the operator, and
    # after a target that is no name it has a sentence of its own, at the
    # start of the target. A call as the target and a `:=` in a block were
    # answered by the families above.
    if msg.startswith(_WALRUS_TARGET):
        return f"{msg} — {_WITH_EQUALS}"
    if msg != "invalid syntax" or not at.startswith(":="):
        return None
    # Inside a call's parentheses `=` would name an argument, not assign.
    return None if _depth_after(before) else f"{msg} — {_WITH_EQUALS}"


def _a_caret(msg: str, before: str, at: str) -> str | None:
    # `^ x`, Smalltalk's return, where a statement begins. `^` is a binary
    # operator in Python, so anywhere else it is one missing its left operand.
    if msg != "invalid syntax" or not at.startswith("^") or before.strip():
        return None
    return f"{msg} — a method answers with return, not ^"


_NAME = re.compile(r"[^\W\d]\w*")
# `:a :b |`, the parameters and the bar that open a Smalltalk block.
_BLOCK_PARAMETERS = re.compile(r"((?:\s*:\s*[^\W\d]\w*)+)\s*\|")


def _a_block_in_brackets(msg: str, before: str, at: str) -> str | None:
    # `[ :x | x + 1 ]`: CPython reads a list and stops at the first colon.
    # A block with no parameters is not told apart: `[ 1 ]` is a list.
    if msg != "invalid syntax" or not _outline(before)[0].rstrip().endswith("["):
        return None
    parameters = _BLOCK_PARAMETERS.prefixmatch(at)
    if parameters is None:
        return None
    names = ", ".join(_NAME.findall(parameters.group(1)))
    return f"{msg} — a block is written lambda {names}: …"


def _a_character(msg: str, at: str) -> str | None:
    # `$a`, Smalltalk's character. `$` is no token of Python's, so CPython
    # stops at it whatever follows.
    if msg != "invalid syntax" or not at.startswith("$"):
        return None
    character = at[1:2]
    # A quote after the `$` opens a string of its own, and is no character.
    if not character or character.isspace() or character in "'\"":
        return None
    return f"{msg} — a character is a string of one: '{character}'"


def _a_closing_period(msg: str, before: str, at: str) -> str | None:
    # `x.print().`: Smalltalk closes a statement with a period. CPython reads
    # the dot of an attribute and stops where the line ends with no name.
    if msg != "invalid syntax" or at.strip() or not before.rstrip().endswith("."):
        return None
    return f"{msg} — a statement ends with its line; drop the period"


# A name, a literal or a closing bracket, and the space that parts it from
# the selector. Read off a blanked line, where a quote is a string's own.
_A_VALUE_AND_A_SPACE = re.compile(r"""[\w)\]}'"]\s+$""")
# The keywords a line can open with and still be an expression a message is
# sent in. Any other keyword opens a statement with a grammar of its own,
# where two names in a row are not a message: `import os sys`.
_OPENS_AN_EXPRESSION = frozenset(
    {"return", "lambda", "not", "await", "yield", "None", "True", "False"}
)
# One part of a keyword selector: `at:` and `put:` in `x at: 0 put: 3`.
_SELECTOR_PART = re.compile(r"(?<![\w.])([^\W\d]\w*)\s*:(?!=)")
_LAMBDA = re.compile(r"\blambda\b")
# What follows a name that opens a statement of its own on the same line: an
# assignment to it, or a dot and a message to it.
_OPENS_A_STATEMENT = re.compile(r"\s*(?::=|=(?!=))|\.[^\W\d]")
# Where camel case breaks into words: between `f` and `T` in `ifTrue`.
_HUMP = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def _follows_a_receiver(before: str) -> bool:
    """Whether a name written after `before` could be a message to a value."""
    blanked, _ = _outline(before)
    if _A_VALUE_AND_A_SPACE.search(blanked) is None:
        return False
    last = _LAST_WORD.search(blanked.rstrip())
    if last is not None and keyword.iskeyword(last.group()):
        return False
    first = _NAME.prefixmatch(blanked.lstrip())
    return (
        first is None
        or not keyword.iskeyword(first.group())
        or first.group() in _OPENS_AN_EXPRESSION
    )


def _keyword_parts(at: str) -> list[str]:
    """The parts of the keyword selector `at` begins with, colons dropped.

    A part is at the level of the selector's own: a block's parameters, in
    brackets or after a `lambda`, are not parts. `xs do: [ :x | x ]` has one.
    The selector ends at a comma or a semicolon at that level, where the next
    argument or statement begins: `f(x at: 0, y at: 1)` has one part.
    """
    blanked, depths = _outline(at)
    end = next(
        (
            index
            for index, char in enumerate(blanked)
            if char in ",;" and depths[index] == 0
        ),
        len(blanked),
    )
    block = _LAMBDA.search(blanked, 0, end)
    if block is not None:
        end = block.start()
    return [
        part.group(1)
        for part in _SELECTOR_PART.finditer(blanked, 0, end)
        if depths[part.start()] == 0
    ]


def _in_poop(parts: list[str], *, takes_arguments: bool) -> str:
    """How POOP writes a send of the Smalltalk selector made of `parts`.

    The table `does not understand` answers a Smalltalk selector from is
    asked first, under the key a call site gives it: the parts joined in
    camel case, `ifTrueIfFalse`. A selector it lacks is spelled the way POOP
    spells its own, `at:put:` as `at_put`, whether or not any object
    understands that.
    """
    key = parts[0] + "".join(part[:1].upper() + part[1:] for part in parts[1:])
    row = SMALLTALK_SELECTORS.get(key)
    if isinstance(row, tuple):
        # No single message answers it; the row is the code to write.
        spelling = row[0]
        return f"obj{spelling}" if spelling.startswith(".") else spelling
    name = row or "_".join(_HUMP.sub("_", part).lower() for part in parts)
    return f"obj.{name}({'…' if takes_arguments else ''})"


def _as_a_message(before: str, at: str) -> tuple[str, str] | None:
    """The selector `at` begins with and how POOP writes its send, if any.

    `before` and `at` are a line split at a name. The name is read as a
    message when it follows a receiver and opens no statement of its own on
    the line. A colon after it makes it the first part of a keyword selector.
    The selector is answered as the reader wrote it: `at:put:`.
    """
    selector = _NAME.prefixmatch(at)
    if selector is None or keyword.iskeyword(selector.group()):
        return None
    if not _follows_a_receiver(before):
        return None
    rest = at[selector.end() :]
    following = rest.lstrip()
    if following.startswith(":") and not following.startswith(":="):
        parts = _keyword_parts(at)
        name = "".join(f"{part}:" for part in parts)
        return name, _in_poop(parts, takes_arguments=True)
    if _OPENS_A_STATEMENT.prefixmatch(rest):
        return None
    name = selector.group()
    return name, _in_poop([name], takes_arguments=False)


def _a_message_without_its_dot(msg: str, before: str, at: str) -> str | None:
    # `x print`, `x at: 0`: Smalltalk parts a receiver from its message with
    # a space. CPython reports `invalid syntax` at the second name, and only
    # outside brackets; inside them it reports a missing comma at the first,
    # which `_a_message_in_brackets` reads.
    # A slip such as `x = y z` has the same report, so the hint says "if".
    if msg != "invalid syntax":
        return None
    message = _as_a_message(before, at)
    if message is None:
        return None
    selector, spelling = message
    return f"{msg} — if {selector} is a message, write {spelling}"


_A_MISSING_COMMA = "invalid syntax. Perhaps you forgot a comma?"
_A_NAME_AT_THE_END = re.compile(r"[^\W\d]\w*$")
# What holds a `name:` that is no keyword message: a slice's bound in
# `xs[a b: c]`, a dict's key in `{k: 1 j: 2}`.
_HOLDS_A_PAIR = frozenset("[{")


def _innermost_bracket(text: str) -> str:
    """The bracket `text` leaves open last, or `""` when it leaves none.

    A bracket closed with none open belongs to an earlier line and is passed
    over: `) + f(x` leaves `(` open.
    """
    still_open: list[str] = []
    for char in _outline(text)[0]:
        if char in _OPENING:
            still_open.append(char)
        elif char in _CLOSING and still_open:
            still_open.pop()
    return still_open[-1] if still_open else ""


def _a_message_in_brackets(
    msg: str, before: str, at: str, covered: str | None
) -> str | None:
    # `f(x print)`, `xs.do(lambda x: x at: 0)`: inside brackets CPython asks
    # about a comma, and its range covers the two expressions it found side by
    # side. When the second is a name alone, the line is read again from that
    # name, as `_a_message_without_its_dot` reads it from CPython's offset.
    # `f(a b)` has the same report, so CPython's question stays and the hint
    # says "or, if".
    if msg != _A_MISSING_COMMA or covered is None:
        return None
    selector = _A_NAME_AT_THE_END.search(_outline(covered)[0])
    if selector is None:
        return None
    receiver = before + covered[: selector.start()]
    message = _as_a_message(receiver, at[selector.start() :])
    if message is None:
        return None
    name, spelling = message
    # A line whose bracket opened on an earlier line shows none, and is read
    # as a parenthesis would be: a block is often on a line of its own.
    if name.endswith(":") and _innermost_bracket(receiver) in _HOLDS_A_PAIR:
        return None
    return f"{msg} — or, if {name} is a message, write {spelling}"


def hinted(exc: SyntaxError, explain: Explain | None = None) -> str | None:
    """The sentence to show for `exc`, or `None` to keep CPython's."""
    # Offset 0 points nowhere: `codeop` gives it to a mistake at the end of an
    # input compiled with no newline, and the REPL reports that text as a
    # file's parser does.
    if exc.text is None or exc.offset is None or exc.offset < 1:
        return None
    before, at = exc.text[: exc.offset - 1], exc.text[exc.offset - 1 :]
    # What CPython's range covers of the line, when the range ends on it.
    end = exc.end_offset if exc.end_lineno == exc.lineno else None
    covered = None if end is None else at[: end - exc.offset]
    return (
        _a_message_to_a_number(exc.msg, before, at)
        or _a_legacy_statement(exc.msg, explain)
        or _an_assignment_to_an_answer(exc.msg, at)
        or _a_statement_in_a_block(exc.msg, before, at, explain)
        or _an_assignment_with_a_colon(exc.msg, before, at)
        or _a_caret(exc.msg, before, at)
        or _a_block_in_brackets(exc.msg, before, at)
        or _a_character(exc.msg, at)
        or _a_closing_period(exc.msg, before, at)
        # Last: the widest matches, and the ones that guess.
        or _a_message_without_its_dot(exc.msg, before, at)
        or _a_message_in_brackets(exc.msg, before, at, covered)
    )
