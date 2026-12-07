# does-not-understand Specification

## Purpose
The hint a `does not understand` refusal carries: the POOP spelling of a
Smalltalk selector, the substitute for a foreign-language name, or the
nearest message.

## Requirements

### Requirement: Common Smalltalk collection selectors are mapped
A refusal of `first`, `last`, `isEmpty`, `notEmpty`, `removeFirst`,
`removeLast`, `copyFrom`, `atIfAbsent`, `atIfAbsentPut`, `removeKey`,
`keysAndValuesDo`, `anySatisfy`, `allSatisfy`, `detectIfNone`, `asArray`,
`asSet`, `timesRepeat`, `toDo` or `ifNilIfNotNil` SHALL name the POOP
message or spelling that answers it.

#### Scenario: A selector whose twin is a spelling
- **WHEN** a program sends `first()` to `[1]`
- **THEN** an `AttributeError` is raised reading `list does not understand #first — Smalltalk's #first is .at(0) here`

#### Scenario: A selector whose twin is a message
- **WHEN** a program sends `isEmpty()` to `[1]`
- **THEN** an `AttributeError` is raised reading `list does not understand #isEmpty — Smalltalk's #isEmpty is #len here`

#### Scenario: A loop selector on an int
- **WHEN** a program sends `timesRepeat(lambda: 1)` to `(3)`
- **THEN** an `AttributeError` is raised reading `int does not understand #timesRepeat — Smalltalk's #timesRepeat is range(n).do(lambda item: …) here`

#### Scenario: A range selector with bounds
- **WHEN** a program sends `toDo(3, lambda i: i)` to `(1)`
- **THEN** an `AttributeError` is raised reading `int does not understand #toDo — Smalltalk's #toDo is range(a, b).do(lambda item: …) here`

#### Scenario: A search selector
- **WHEN** a program sends `detectIfNone(1, 2)` to `[1]`
- **THEN** an `AttributeError` is raised reading `list does not understand #detectIfNone — Smalltalk's #detectIfNone is .find(lambda item: …, default=…) here`

#### Scenario: A dict selector
- **WHEN** a program sends `atIfAbsent(1, 2)` to `{}`
- **THEN** an `AttributeError` is raised reading `dict does not understand #atIfAbsent — Smalltalk's #atIfAbsent is #get here`

### Requirement: Smalltalk's enumeration and sequence selectors are mapped
A refusal of `injectInto`, `reject`, `copyFromTo`, `indexOf`, `occurrencesOf`,
`addFirst`, `addLast`, `second`, `allButFirst`, `allButLast`, `doWithIndex`,
`withIndexDo`, `reverseDo`, `withDo`, `withCollect`, `detectMax`, `detectMin`
or `asOrderedCollection` SHALL name the POOP message or spelling that answers
it, when the receiver answers that message.

#### Scenario: A fold
- **WHEN** a program sends `injectInto(0, lambda a, b: a + b)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #injectInto — Smalltalk's #injectInto is #reduce here`

#### Scenario: The inverse of a filter
- **WHEN** a program sends `reject(lambda x: x > 1)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #reject — Smalltalk's #reject is #filter_false here`

#### Scenario: A selector whose twin is a spelling
- **WHEN** a program sends `addFirst(0)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #addFirst — Smalltalk's #addFirst is .insert(0, item) here`

#### Scenario: A loop with the index
- **WHEN** a program sends `doWithIndex(lambda e, i: e)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #doWithIndex — Smalltalk's #doWithIndex is .enumerate().do(lambda index, item: …) here`

#### Scenario: Two collections walked together
- **WHEN** a program sends `withDo([3, 4], lambda a, b: a)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #withDo — Smalltalk's #withDo is .zip(other).do(lambda a, b: …) here`

### Requirement: Smalltalk's dictionary selectors are mapped
A refusal of `includesKey`, `associations`, `keysDo`, `valuesDo` or
`asDictionary` SHALL name the POOP message or spelling that answers it, when
the receiver answers that message.

#### Scenario: A key test
- **WHEN** a program sends `includesKey(1)` to `{1: 2}`
- **THEN** an `AttributeError` is raised reading `dict does not understand #includesKey — Smalltalk's #includesKey is #includes here`

#### Scenario: A loop over the keys
- **WHEN** a program sends `keysDo(lambda k: k)` to `{1: 2}`
- **THEN** an `AttributeError` is raised reading `dict does not understand #keysDo — Smalltalk's #keysDo is .keys().do(lambda item: …) here`

### Requirement: Smalltalk's string selectors are mapped
A refusal of `asUppercase`, `asLowercase`, `trimSeparators`, `beginsWith`,
`startsWith`, `endsWith`, `includesSubstring`, `substrings`, `lines`,
`isLetter`, `isDigit`, `isUppercase`, `isLowercase`, `copyReplaceAllWith`,
`asciiValue`, `asString`, `displayString`, `asInteger` or `asFloat` SHALL name
the POOP message or spelling that answers it, when the receiver answers that
message.

#### Scenario: A case conversion
- **WHEN** a program sends `asUppercase()` to `'ab'`
- **THEN** an `AttributeError` is raised reading `str does not understand #asUppercase — Smalltalk's #asUppercase is #upper here`

#### Scenario: A prefix test
- **WHEN** a program sends `beginsWith('a')` to `'ab'`
- **THEN** an `AttributeError` is raised reading `str does not understand #beginsWith — Smalltalk's #beginsWith is #startswith here`

#### Scenario: A conversion to a string
- **WHEN** a program sends `asString()` to `(3)`
- **THEN** an `AttributeError` is raised reading `int does not understand #asString — Smalltalk's #asString is str(...) here`

#### Scenario: A string selector sent to a number
- **WHEN** a program sends `asUppercase()` to `(3)`
- **THEN** an `AttributeError` is raised reading `int does not understand #asUppercase — try :methods to list its messages`

### Requirement: Smalltalk's number selectors are mapped
A refusal of `rounded`, `truncated`, `ceiling`, `asCharacter`, `betweenAnd`,
`to` or `toByDo` SHALL name the POOP message or spelling that answers it, when
the receiver answers that message.

#### Scenario: A rounding
- **WHEN** a program sends `rounded()` to `(2.6)`
- **THEN** an `AttributeError` is raised reading `float does not understand #rounded — Smalltalk's #rounded is #round here`

#### Scenario: A range test
- **WHEN** a program sends `betweenAnd(1, 5)` to `(3)`
- **THEN** an `AttributeError` is raised reading `int does not understand #betweenAnd — Smalltalk's #betweenAnd is a <= x <= b here`

#### Scenario: A loop with a step
- **WHEN** a program sends `toByDo(9, 2, lambda i: i)` to `(1)`
- **THEN** an `AttributeError` is raised reading `int does not understand #toByDo — Smalltalk's #toByDo is range(a, b, step).do(lambda item: …) here`

### Requirement: Smalltalk's reversed two-branch selector is mapped
A refusal of `ifFalseIfTrue` SHALL name the POOP message that answers it.

#### Scenario: Both branches, false first
- **WHEN** a program sends `ifFalseIfTrue(lambda: 1, lambda: 2)` to `True`
- **THEN** an `AttributeError` is raised reading `bool does not understand #ifFalseIfTrue — Smalltalk's #ifFalseIfTrue is #if_false_if_true here`

### Requirement: Smalltalk's object and class selectors are mapped
A refusal of `respondsTo`, `printString`, `perform`, `isKindOf`, `new` or
`subclass` SHALL name the POOP message or spelling that answers it.

#### Scenario: A printed form
- **WHEN** a program sends `printString()` to `(3)`
- **THEN** an `AttributeError` is raised reading `int does not understand #printString — Smalltalk's #printString is #repr here`

#### Scenario: A message sent by name
- **WHEN** a program sends `perform('abs')` to `(3)`
- **THEN** an `AttributeError` is raised reading `int does not understand #perform — Smalltalk's #perform is #get_attr here`

#### Scenario: An instance asked of its class
- **WHEN** a program defines `class P` and sends `new()` to `P`
- **THEN** an `AttributeError` is raised reading `P does not understand #new — Smalltalk's #new is Foo(…) here`

#### Scenario: A subclass asked of its parent
- **WHEN** a program defines `class P` and sends `subclass('Q')` to `P`
- **THEN** an `AttributeError` is raised reading `P does not understand #subclass — Smalltalk's #subclass is class Foo(Parent): … here`

### Requirement: Smalltalk's block and exception selectors are mapped
A refusal of `value`, `valueValue`, `onDo` or `ensure` SHALL name the POOP
spelling that answers it when the receiver is a block, and no other receiver
SHALL be answered with it. A refusal of `signal` or `messageText` SHALL name
the POOP message that answers it, when the receiver answers that message.

#### Scenario: A block asked for its value
- **WHEN** a program sends `value()` to `(lambda: 1)`
- **THEN** an `AttributeError` is raised reading `block does not understand #value — Smalltalk's #value is block(…) here`

#### Scenario: A value asked of what is no block
- **WHEN** a program sends `value()` to `(3)`
- **THEN** an `AttributeError` is raised reading `int does not understand #value — try :methods to list its messages`

#### Scenario: A handler
- **WHEN** a program sends `onDo(ValueError, lambda e: e)` to `(lambda: 1)`
- **THEN** an `AttributeError` is raised reading `block does not understand #onDo — Smalltalk's #onDo is Try(block).except_(ExcType, lambda e: …).run() here`

#### Scenario: An exception signalled
- **WHEN** a program sends `signal('boom')` to `ValueError`
- **THEN** an `AttributeError` is raised reading `ValueError does not understand #signal — Smalltalk's #signal is #raise_ here`

#### Scenario: A caught error asked for its text
- **WHEN** a handler sends `messageText()` to the `ValueError` it caught
- **THEN** an `AttributeError` is raised reading `ValueError does not understand #messageText — Smalltalk's #messageText is #message here`

### Requirement: A lazy view says how to materialise
A refusal of `len`, `at`, `reversed`, `includes`, `count` or `index` on a `map`,
`filter`, `zip` or `enumerate` SHALL say the view is lazy and name
`list(...)`.

#### Scenario: len on a map
- **WHEN** a program sends `len()` to `[1, 2].map(lambda x: x)`
- **THEN** an `AttributeError` is raised reading `map does not understand #len — a map is lazy; materialize it with list(...) first`

#### Scenario: at on a filter
- **WHEN** a program sends `at(0)` to `[1, 2].filter(lambda x: x)`
- **THEN** an `AttributeError` is raised reading `filter does not understand #at — a filter is lazy; materialize it with list(...) first`

### Requirement: A message that moved to Math names its Math spelling
A refusal of `isqrt`, `factorial`, `gcd`, `lcm`, `comb` or `perm` sent to an
`int` or a `bool`, or of `isnan`, `isinf`, `isfinite`, `isnormal`,
`issubnormal` or `signbit` sent to a `float`, SHALL name the `Math` function
that answers it, with the receiver as its first argument.

#### Scenario: factorial on an int
- **WHEN** a program sends `factorial()` to `(5)`
- **THEN** an `AttributeError` is raised reading `int does not understand #factorial — it is a Math function: Math.factorial(5)`

#### Scenario: gcd on an int
- **WHEN** a program sends `gcd(6)` to `(4)`
- **THEN** an `AttributeError` is raised reading `int does not understand #gcd — it is a Math function: Math.gcd(4, …)`

#### Scenario: isnan on a float
- **WHEN** a program sends `isnan()` to `(2.5)`
- **THEN** an `AttributeError` is raised reading `float does not understand #isnan — it is a Math function: Math.isnan(2.5)`
