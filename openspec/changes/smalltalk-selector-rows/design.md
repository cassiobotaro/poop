# Design

## Context

See `proposal.md`, *Why*. What shapes the change:

- ADR 36 decides what a row of `SMALLTALK_SELECTORS` is. A string names the
  POOP message that answers the selector and is shown as `#name`, only when
  the receiver has that message. A `(spelling, needs)` pair is shown as
  written when the receiver answers `needs`, or always when `needs` is
  `None`. The table is consulted before the foreign-language table and before
  the close match.
- A key is the selector as a call site spells it: colons dropped, the parts
  joined in camel case. `detect:ifNone:` is `detectIfNone`.
- A hint names a block's argument by its role, as the archived change
  `hint-placeholders-by-role` settled: `item` for an element of a collection,
  `e` for a caught error, `a, b` for `reduce`. A converter is written
  `list(...)`.
- The syntax hints (`poop/syntax_hints.py`) read the same table without a
  receiver. A string row is proposed as `obj.name()`, a spelling that opens
  with a dot goes after `obj`, and any other spelling is quoted as it is.
- `test_smalltalk_selector_table_only_maps_to_messages_that_exist`
  (`tests/test_types/test_does_not_understand.py`) asserts that the message
  each row needs is answered by one of six probes: a list, an int, a str,
  `true`, `none` and a dict.

## Goals / Non-Goals

**Goals:**

- Every row added was run before it was written down, and can be run again
  from the table below.
- No row teaches a name that fails on the next line.

**Non-Goals:**

- Changing how a row is shown, the order of the layers or the close match's
  cutoff.
- A row for every selector of Smalltalk. `proposal.md`, *Out of scope*, says
  which kinds stay out.

## Decisions

### 1. Which selectors get a row

A selector gets a row when three things hold. It belongs to a protocol a
Smalltalk reader is taught first: Object, Number, String, Collection,
Dictionary, Block or Exception. POOP answers it, with one message or one short
expression that is right for every receiver the row is shown to. And the POOP
spelling is not the selector itself in snake case, which the syntax hint
computes and the close match finds.

Nine rows are kept although the close match already names the right message
at run time: `indexOf`, `includesKey`, `startsWith`, `endsWith`, `isDigit`,
`rounded`, `truncated`, `ceiling` and `messageText`. The syntax hint has no
close match, and would propose `obj.index_of(…)` and `obj.ends_with(…)`.

`ifFalseIfTrue` has a row although in snake case it is the POOP message.
The syntax hint computes `if_false_if_true`, but at run time
the close match does not reach it from `ifFalseIfTrue`, and the refusal read
`try :methods`. It was found in the integration of this change and added
then; its sibling `ifTrueIfFalse` already had a row.

Alternative considered: *a row only where the runtime answers `try :methods`
today.* It leaves the syntax hint proposing names no object understands for
the nine above.

### 2. The rows

Each line was run on the branch this change is proposed from: the program in
*Run* printed what *Prints* shows, and the receiver the row is meant for
answered `has_attr` of the message the row needs.

#### Enumeration and sequences

| Key | Row | Run | Prints |
|---|---|---|---|
| `reject` | `"filter_false"` | `list([1, 2, 3].filter_false(lambda x: x > 1)).print()` | `1` |
| `injectInto` | `"reduce"` | `[1, 2, 3].reduce(10, lambda acc, item: acc + item).print()` | `16` |
| `copyFromTo` | `"slice"` | `'abcdef'.slice(1, 3).print()` | `bc` |
| `indexOf` | `"index"` | `[5, 6].index(6).print()` | `1` |
| `occurrencesOf` | `"count"` | `[1, 2, 2].count(2).print()` | `2` |
| `addLast` | `"append"` | `xs = [1]; xs.append(9); xs.print()` | `1 9` |
| `addFirst` | `(".insert(0, item)", "insert")` | `xs = [1]; xs.insert(0, 9); xs.print()` | `9 1` |
| `second` | `(".at(1)", "at")` | `[1, 2, 3].at(1).print()` | `2` |
| `allButFirst` | `(".slice(1)", "slice")` | `[1, 2, 3].slice(1).print()` | `2 3` |
| `allButLast` | `(".slice(0, -1)", "slice")` | `[1, 2, 3].slice(0, -1).print()` | `1 2` |
| `doWithIndex` | `(".enumerate().do(lambda item: …)", "enumerate")` | `['a'].enumerate().do(lambda pair: pair.print())` | `0 a` |
| `withIndexDo` | `(".enumerate().do(lambda item: …)", "enumerate")` | `['a'].enumerate().do(lambda pair: pair.print())` | `0 a` |
| `reverseDo` | `(".reversed().do(lambda item: …)", "reversed")` | `[1, 2].reversed().do(lambda item: item.print())` | `2, 1` |
| `withDo` | `(".zip(other).do(lambda item: …)", "zip")` | `[1].zip([3]).do(lambda pair: pair.print())` | `1 3` |
| `withCollect` | `(".zip(other).map(lambda item: …)", "zip")` | `list([1].zip([3]).map(lambda pair: pair.at(0) + pair.at(1))).print()` | `4` |
| `detectMax` | `(".max(key=lambda item: …)", "max")` | `['aa', 'b'].max(key=lambda item: item.len()).print()` | `aa` |
| `detectMin` | `(".min(key=lambda item: …)", "min")` | `['aa', 'b'].min(key=lambda item: item.len()).print()` | `b` |
| `asOrderedCollection` | `("list(...)", None)` | `list((1, 2)).print()` | `1 2` |

#### Dictionaries

| Key | Row | Run | Prints |
|---|---|---|---|
| `includesKey` | `"includes"` | `{1: 2}.includes(1).print()` | `True` |
| `associations` | `"items"` | `list({1: 2}.items()).print()` | `(1, 2)` |
| `keysDo` | `(".keys().do(lambda item: …)", "keys")` | `{1: 2}.keys().do(lambda key: key.print())` | `1` |
| `valuesDo` | `(".values().do(lambda item: …)", "values")` | `{1: 2}.values().do(lambda value: value.print())` | `2` |
| `asDictionary` | `("dict(...)", None)` | `dict([(1, 2)]).print()` | `{1: 2}` |

#### Strings

| Key | Row | Run | Prints |
|---|---|---|---|
| `asUppercase` | `"upper"` | `'abc'.upper().print()` | `ABC` |
| `asLowercase` | `"lower"` | `'ABC'.lower().print()` | `abc` |
| `trimSeparators` | `"strip"` | `'  a '.strip().print()` | `a` |
| `beginsWith` | `"startswith"` | `'abc'.startswith('a').print()` | `True` |
| `startsWith` | `"startswith"` | `'abc'.startswith('a').print()` | `True` |
| `endsWith` | `"endswith"` | `'abc'.endswith('c').print()` | `True` |
| `includesSubstring` | `"includes"` | `'abc'.includes('bc').print()` | `True` |
| `substrings` | `"split"` | `'a b'.split().print()` | `a b` |
| `lines` | `"splitlines"` | `'a\nb'.splitlines().print()` | `a b` |
| `isLetter` | `"isalpha"` | `'a'.isalpha().print()` | `True` |
| `isDigit` | `"isdigit"` | `'1'.isdigit().print()` | `True` |
| `isUppercase` | `"isupper"` | `'A'.isupper().print()` | `True` |
| `isLowercase` | `"islower"` | `'a'.islower().print()` | `True` |
| `copyReplaceAllWith` | `"replace"` | `'aXa'.replace('X', 'b').print()` | `aba` |
| `asciiValue` | `"ord"` | `'a'.ord().print()` | `97` |
| `asString` | `("str(...)", None)` | `str(3).print()` | `3` |
| `displayString` | `("str(...)", None)` | `str(3).print()` | `3` |
| `asInteger` | `("int(...)", None)` | `int('3').print()` | `3` |
| `asFloat` | `("float(...)", None)` | `float(3).print()` | `3.0` |

#### Numbers

| Key | Row | Run | Prints |
|---|---|---|---|
| `rounded` | `"round"` | `(2.6).round().print()` | `3` |
| `truncated` | `"trunc"` | `(2.6).trunc().print()` | `2` |
| `ceiling` | `"ceil"` | `(2.1).ceil().print()` | `3` |
| `asCharacter` | `"chr"` | `(97).chr().print()` | `a` |
| `betweenAnd` | `("a <= x <= b", None)` | `x = 3; (1 <= x <= 5).print()` | `True` |
| `to` | `("range(a, b)", None)` | `list(range(1, 4)).print()` | `1 2 3` |
| `toByDo` | `("range(a, b, step).do(lambda item: …)", None)` | `range(1, 6, 2).do(lambda item: item.print())` | `1, 3, 5` |

#### Booleans

| Key | Row | Run | Prints |
|---|---|---|---|
| `ifFalseIfTrue` | `"if_false_if_true"` | `True.if_false_if_true(lambda: 'f'.print(), lambda: 't'.print())` | `t` |

#### Every object, and classes

| Key | Row | Run | Prints |
|---|---|---|---|
| `respondsTo` | `"has_attr"` | `(3).has_attr('abs').print()` | `True` |
| `printString` | `"repr"` | `'a'.repr().print()` | `'a'` |
| `perform` | `"get_attr"` | `(3).get_attr('abs')().print()` | `3` |
| `isKindOf` | `"is_instance"` | `(3).is_instance(int).print()` | `True` |
| `new` | `("Foo(…)", None)` | the program below | `P` |
| `subclass` | `("class Foo(Parent): …", None)` | the program below | `A` |

The program for `new`:

```python
class P:
    pass


P().class_name().print()
```

The program for `subclass`:

```python
class A:
    pass


class B(A):
    pass


B.superclass().name().print()
```

#### Blocks and exceptions

| Key | Row | Run | Prints |
|---|---|---|---|
| `value` | `("block(…)", "while_true")` | `(lambda a: a + 1)(1).print()` | `2` |
| `valueValue` | `("block(…)", "while_true")` | `(lambda a, b: a + b)(1, 2).print()` | `3` |
| `onDo` | `("Try(block).except_(ExcType, lambda e: …).run()", "while_true")` | `Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: 'caught'.print()).run()` | `caught` |
| `ensure` | `("Try(block).finally_(lambda: …)", "while_true")` | `Try(lambda: 1).finally_(lambda: 'done'.print())` | `done` |
| `signal` | `"raise_"` | `Try(lambda: ValueError.raise_('boom')).except_(ValueError, lambda e: e.message().print()).run()` | `boom` |
| `messageText` | `"message"` | `Try(lambda: ValueError.raise_('boom')).except_(ValueError, lambda e: e.message().print()).run()` | `boom` |

`reject` is the one row that exists today, as `"filter"`. The other sixty-one
are new, and the table goes from 39 rows to 100.

### 3. A block's rows need `while_true`

`value`, `valueValue`, `onDo` and `ensure` are spellings that are right only
for a block: `block(…)` and `Try(block)…`. Their `needs` is `while_true`,
which a block answers and no other POOP value does, so `(3).value()` and
`{1: 2}.value()` fall through to the layers below as they do today.

This uses `needs` to say what the receiver is, where every other pair uses it
to say what the spelling sends. ADR 36 words the rule as "shown as written
when the receiver answers `needs`", which this satisfies.

Alternatives considered:

- *`None`, shown to every receiver.* A number would be told `Smalltalk's
  #value is block(…) here`.
- *A third field for the receiver's kind.* A change to what a row is, for
  four rows.

### 4. The placeholders

`item` for an element, a pair of `enumerate` or `zip` included, since a hint
names the role and not the shape. `Foo` and `Parent` for a class, as
`MIGRATION.md`'s class-side table writes them. `block` for the receiver of a
block's selector. `a`, `b`, `x` and `step` in the two rows that are
expressions and not sends.

### 5. The tests

The parametrised list of `(receiver, name, hint)` in
`tests/test_types/test_does_not_understand.py` gains one entry per row. The
probes of the existence test gain a block, an exception class and a caught
error, since `while_true`, `raise_` and `message` are answered by none of the
six.

`tests/test_syntax_hints.py` has `xs inject: 0 into: lambda a, b: a + b` in
its hinted list as `obj.inject_into(…)`. It becomes `obj.reduce(…)` in the
commit that adds the row.

### 6. The documents

`MIGRATION.md`, *Coming from Smalltalk*, gains one paragraph after its table:
a selector POOP spells differently is answered with POOP's spelling by the
hint and by `does not understand`, with three examples. It is written in the
commit of group 2, the first that adds rows.

## Risks / Trade-offs

- [A row preempts the foreign-language table] → The Smalltalk table is asked
  first, so a Java reader who sends `startsWith` or `indexOf` reads
  `Smalltalk's #startsWith is #startswith here`. The message named is the
  right one. ADR 36 already accepts this for `add`.
- [A spelling with `None` is shown to every receiver] → `asString`, `new`,
  `subclass`, `betweenAnd`, `to` and `toByDo` are. Each is an expression that
  does not depend on the receiver's type, and a row is read only when the
  receiver has already refused the name.
- [A row goes stale when a message is renamed] → The existence test fails for
  a row whose message no probe answers.
- [Smalltalk's indices are 1-based and inclusive] → `copyFromTo` names
  `#slice` and `second` names `.at(1)`. A row names the message; `MIGRATION.md`
  is where the bounds are explained. The existing `copyFrom` row is the same.
