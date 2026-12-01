# Spec Delta

## ADDED Requirements

### Requirement: A message written without its dot inside brackets is hinted after CPython's sentence
A syntax error CPython reports as `invalid syntax. Perhaps you forgot a
comma?` over two expressions on one line, the second of them a name, SHALL
keep CPython's sentence and add, opening with `or, if`, how that name is sent
as a message. The spelling it proposes SHALL be the one the hint outside
brackets proposes for the same selector.

#### Scenario: A unary message in a block
- **WHEN** a program contains `xs.do(lambda x: x print)`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if print is a message, write obj.print()`

#### Scenario: A selector POOP spells differently
- **WHEN** a program contains `f(xs size)`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if size is a message, write obj.len()`

#### Scenario: A block on a line of its own
- **WHEN** a program contains `c.if_true(`, on the next line `    lambda: x print`, and `)` on the one after
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if print is a message, write obj.print()`

#### Scenario: A unary message in a list
- **WHEN** a program contains `[x print]`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if print is a message, write obj.print()`

#### Scenario: A missing comma with the same report
- **WHEN** a program contains `f(a b)`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if b is a message, write obj.b()`

#### Scenario: The caret stays under the receiver
- **WHEN** `poop -c 'f(x print)'` is run
- **THEN** standard error shows the hinted sentence, the line `f(x print)` and a caret under the `x`

### Requirement: A name followed by a colon inside brackets is read as a keyword message
Where the name CPython's report ends in is followed by a colon, the hint
SHALL read a keyword message, its selector ending at a comma. Where the line
shows that name directly inside square brackets or braces, the syntax error
SHALL read as CPython wrote it.

#### Scenario: A keyword message in a block
- **WHEN** a program contains `xs.do(lambda x: x at: 0 put: 1)`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if at:put: is a message, write obj.at_put(…)`

#### Scenario: A keyword selector POOP spells differently
- **WHEN** a program contains `f(xs collect: [ :e | e ])`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if collect: is a message, write obj.map(…)`

#### Scenario: A keyword message on a line of its own
- **WHEN** a program contains `c.if_true(`, on the next line `    lambda: x at: 0`, and `)` on the one after
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if at: is a message, write obj.at(…)`

#### Scenario: Two arguments, each a keyword message
- **WHEN** a program contains `f(x at: 0, y at: 1)`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if at: is a message, write obj.at(…)`

#### Scenario: A keyword message in a parenthesis inside a list
- **WHEN** a program contains `[f(x at: 0)]`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma? — or, if at: is a message, write obj.at(…)`

#### Scenario: Two pairs of a dict
- **WHEN** a program contains `{k: 1 j: 2}`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`

#### Scenario: Two names in a slice
- **WHEN** a program contains `xs[a b: c]`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`

#### Scenario: A keyword message written directly in a list
- **WHEN** a program contains `[x at: 0]`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`

## MODIFIED Requirements

### Requirement: A message written without its dot is hinted, conditionally
A syntax error CPython reports as `invalid syntax` at a name that follows a
value and a space SHALL keep CPython's sentence and add, opening with `if`,
how that name is sent as a message. The spelling it proposes SHALL be the one
`does not understand` answers a Smalltalk selector with, where it has one, and
otherwise the selector in POOP's own spelling, its parts joined by
underscores.

#### Scenario: A unary message
- **WHEN** a program contains `x print`
- **THEN** the syntax error reads `invalid syntax — if print is a message, write obj.print()`

#### Scenario: A message to a literal
- **WHEN** a program contains `3 factorial`
- **THEN** the syntax error reads `invalid syntax — if factorial is a message, write obj.factorial()`

#### Scenario: A keyword message
- **WHEN** a program contains `x at: 0`
- **THEN** the syntax error reads `invalid syntax — if at: is a message, write obj.at(…)`

#### Scenario: A keyword message in two parts
- **WHEN** a program contains `x at: 0 put: 3`
- **THEN** the syntax error reads `invalid syntax — if at:put: is a message, write obj.at_put(…)`

#### Scenario: A selector in camel case
- **WHEN** a program contains `(x > 3) ifTrue: [1] ifFalse: [2]`
- **THEN** the syntax error reads `invalid syntax — if ifTrue:ifFalse: is a message, write obj.if_true_if_false(…)`

#### Scenario: A selector POOP spells differently
- **WHEN** a program contains `xs size`
- **THEN** the syntax error reads `invalid syntax — if size is a message, write obj.len()`

#### Scenario: A keyword selector POOP spells differently
- **WHEN** a program contains `xs collect: [ :e | e ]`
- **THEN** the syntax error reads `invalid syntax — if collect: is a message, write obj.map(…)`

#### Scenario: A selector that is no single message here
- **WHEN** a program contains `xs first`
- **THEN** the syntax error reads `invalid syntax — if first is a message, write obj.at(0)`

#### Scenario: A message in a block that is not inside brackets
- **WHEN** a program contains `f = lambda x: x print`
- **THEN** the syntax error reads `invalid syntax — if print is a message, write obj.print()`

#### Scenario: A slip with the same report
- **WHEN** a program contains `x = y z`
- **THEN** the syntax error reads `invalid syntax — if z is a message, write obj.z()`

#### Scenario: A keyword selector ends at a comma
- **WHEN** a program contains `x at: 0, y at: 1`
- **THEN** the syntax error reads `invalid syntax — if at: is a message, write obj.at(…)`

### Requirement: Every other syntax error keeps CPython's sentence
A syntax error that no requirement of this capability hints SHALL read as
CPython wrote it.

#### Scenario: An unclosed bracket
- **WHEN** a program contains `x = (1`
- **THEN** the syntax error reads `'(' was never closed`

#### Scenario: An assignment inside a call that is no block
- **WHEN** a program contains `f(x.y = 1)`
- **THEN** the syntax error reads `expression cannot contain assignment, perhaps you meant "=="?`

#### Scenario: Two expressions in one block
- **WHEN** a program contains `c.if_true(lambda: a.print() b.print())`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`

#### Scenario: A message without its dot inside brackets
- **WHEN** a program contains `f(x` and, on the next line, `  print)`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`

#### Scenario: A keyword where a selector would be
- **WHEN** a program contains `x class`
- **THEN** the syntax error reads `invalid syntax`

#### Scenario: Two statements on one line
- **WHEN** a program contains `x = 1 y = 2`
- **THEN** the syntax error reads `invalid syntax`

#### Scenario: A statement that opens with a keyword
- **WHEN** a program contains `import os sys`
- **THEN** the syntax error reads `invalid syntax`

#### Scenario: Two literals in a list
- **WHEN** a program contains `[1 2 3]`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`

#### Scenario: Two named arguments
- **WHEN** a program contains `f(x=1 y=2)`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`

#### Scenario: Two names in the brackets of a statement that opens with a keyword
- **WHEN** a program contains `class A(B C):` over a `pass` body
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`
