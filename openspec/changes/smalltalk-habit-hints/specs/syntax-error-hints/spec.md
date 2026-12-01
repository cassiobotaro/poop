# Spec Delta

## ADDED Requirements

### Requirement: An assignment spelled with := is hinted
A syntax error caused by `:=` written where a statement assigns SHALL keep
CPython's sentence and add that an assignment is written with `=`. Where the
target is the answer of a message, or the `:=` is inside a block, it SHALL
read as the same mistake written with `=` reads.

#### Scenario: A name
- **WHEN** a program contains `x := 1`
- **THEN** the syntax error reads `invalid syntax — an assignment is written with =, not :=`

#### Scenario: An attribute
- **WHEN** a program contains `self.x := 1`
- **THEN** the syntax error reads `cannot use assignment expressions with attribute — an assignment is written with =, not :=`

#### Scenario: The answer of a message
- **WHEN** a program contains `x.at(0) := 3`
- **THEN** the syntax error reads `cannot assign to the answer of a message — to change an element, write obj.at_put(key, value)`

#### Scenario: Inside a block
- **WHEN** a program contains `f = lambda: x := 1`
- **THEN** the syntax error reads `a block holds one expression, not a statement; it cannot assign — send a message that changes an object, such as obj.set_attr(name, value)`

#### Scenario: Inside the parentheses of a call
- **WHEN** a program contains `f(x.at(0) := 3)`
- **THEN** the syntax error reads `invalid syntax`

### Requirement: A caret that answers is hinted
A syntax error caused by `^` written where a statement or a block's
expression begins SHALL say what answers there.

#### Scenario: In a method
- **WHEN** a method's body contains the line `^ self.x`
- **THEN** the syntax error reads `invalid syntax — a method answers with return, not ^`

#### Scenario: In a block
- **WHEN** a program contains `c.if_true(lambda: ^ x)`
- **THEN** the syntax error reads `a block holds one expression, not a statement; a block answers its expression — drop the ^`

#### Scenario: A caret with no left operand
- **WHEN** a program contains `x = ^ y`
- **THEN** the syntax error reads `invalid syntax`

### Requirement: A block written in brackets is hinted
A syntax error caused by a bracket opened on `:name` parameters and a bar
SHALL keep CPython's sentence and add how a block is written, quoting the
reader's own parameters.

#### Scenario: One parameter
- **WHEN** a program contains `[ :x | x + 1 ]`
- **THEN** the syntax error reads `invalid syntax — a block is written lambda x: …`

#### Scenario: Two parameters
- **WHEN** a program contains `[ :a :b | a + b ]`
- **THEN** the syntax error reads `invalid syntax — a block is written lambda a, b: …`

#### Scenario: A block that is an argument
- **WHEN** a program contains `xs.do([ :x | x.print() ])`
- **THEN** the syntax error reads `invalid syntax — a block is written lambda x: …`

#### Scenario: A colon with no parameter
- **WHEN** a program contains `f([ : ])`
- **THEN** the syntax error reads `invalid syntax`

### Requirement: A character literal is hinted
A syntax error caused by `$` followed by a character SHALL keep CPython's
sentence and add the string that character is.

#### Scenario: A letter
- **WHEN** a program contains `x = $a`
- **THEN** the syntax error reads `invalid syntax — a character is a string of one: 'a'`

#### Scenario: A dollar sign alone
- **WHEN** a program contains `x = $ `
- **THEN** the syntax error reads `invalid syntax`

### Requirement: A period that closes a statement is hinted
A syntax error at the end of a line that ends in a period SHALL keep CPython's
sentence and add that the period goes.

#### Scenario: After a message
- **WHEN** a program contains `x.print().`
- **THEN** the syntax error reads `invalid syntax — a statement ends with its line; drop the period`

#### Scenario: After a name
- **WHEN** a program contains `x = y.`
- **THEN** the syntax error reads `invalid syntax — a statement ends with its line; drop the period`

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

## MODIFIED Requirements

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
- **WHEN** a program contains `xs.do(lambda x: x print)`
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
