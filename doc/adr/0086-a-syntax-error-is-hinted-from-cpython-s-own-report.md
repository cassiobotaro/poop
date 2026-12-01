# 86. A syntax error is hinted from CPython's own report

Date: 2026-12-01

## Status

Accepted

Amended by [87. A Smalltalk spelling is hinted, and a guess says if](0087-a-smalltalk-spelling-is-hinted-and-a-guess-says-if.md)

## Context

POOP parses with CPython's parser. A program is read in two places, `parse` for a file, `-c` and standard input, and the REPL through `codeop`, and both turned a `SyntaxError` into a `ParseError` that carried CPython's sentence unchanged.

For four mistakes POOP itself invites, that sentence does not help. `1.print()`, the first line many readers try, answers `invalid decimal literal`. `print "hi"` answers `Missing parentheses in call to 'print'. Did you mean print(...)?`, which recommends the call `no_print` refuses. `x.at(0) = 3`, written by a reader `no_subscript` has just sent to `at`, answers `cannot assign to function call here. Maybe you meant '==' instead of '='?`. A statement written as the body of a `lambda`, where every branch and loop body in POOP lives, answers `invalid syntax`.

A `SyntaxError` carries its sentence, the offending line and an offset into it. For each of the four, CPython's sentence is fixed and the offset lands on the token that identifies the mistake: the dot after the number, the statement keyword, the start of the assignment's target.

The REPL's `:explain` already answers a construct with its validators' own sentence, by running a minimal program that uses the construct through them. A sentence written by hand does not follow the code it describes: `no_import`'s went on listing two injected names after there were four.

## Decision

We will add a hint to a syntax error by reading the `SyntaxError` CPython raises: its sentence, its line and its offset. One function decides, and both places a program is read call it.

We will keep CPython's sentence and put the hint after an em dash, as a validator's refusal reads. Where CPython's sentence names a call or recommends a construct POOP bans, POOP's sentence replaces it. The position is always CPython's.

We will have a hint that speaks for a validator quote that validator, through the table `:explain` uses. `print "hi"` answers what `print("hi")` would.

We considered scanning the source before parsing, with `tokenize` or patterns over the text. It would be a second reading of the program that can disagree with the first: a `1.print()` inside a string is not an error. We considered writing each hint as a fixed sentence, which goes stale when the validator it copies changes. We considered leaving CPython's sentences, two of which recommend what POOP forbids.

## Consequences

A mistake is hinted only when CPython's report locates it. Two expressions in one block answer `invalid syntax. Perhaps you forgot a comma?`, and nothing in the report tells that from a missing comma, so it keeps CPython's sentence. So do the Smalltalk spellings `x print` and `x at: 0`.

A sentence CPython rewords in a later version stops matching, and the reader sees CPython's new sentence with no hint. `tests/test_syntax_hints.py` pins each sentence against the real parser and fails on that upgrade.

The same test module holds the mistakes that must be hinted and the syntax errors that must not, so a hint that spreads to an error it does not belong to fails there.

An interpreter built with other validators hints with its own. With the validator for a construct removed, the hint for that construct has nothing to quote and CPython's sentence stays.

An error `compile` raises after a successful parse, such as a `return` outside a method, is not a `ParseError` and is not hinted.
