# syntax-error-hints Specification

## Purpose

Which syntax errors POOP adds a hint to, the sentence a reader gets for each,
and that every other syntax error keeps the sentence CPython wrote.

## Requirements

### Requirement: A message sent to a number literal is hinted
A syntax error caused by a name written straight after a decimal integer
literal and a dot SHALL keep CPython's sentence and add how the message is
sent, quoting the reader's own literal and selector.

#### Scenario: The first line a reader tries
- **WHEN** a program contains `1.print()`
- **THEN** the syntax error reads `invalid decimal literal — a number takes a message in parentheses: (1).print(…)`

#### Scenario: A literal with digit separators
- **WHEN** a program contains `1_000.print()`
- **THEN** the syntax error reads `invalid decimal literal — a number takes a message in parentheses: (1_000).print(…)`

#### Scenario: A negative literal keeps its sign
- **WHEN** a program contains `x = -1.abs()`
- **THEN** the syntax error reads `invalid decimal literal — a number takes a message in parentheses: (-1).abs(…)`

#### Scenario: A subtraction does not lend its sign
- **WHEN** a program contains `y = a - 1.abs()`
- **THEN** the syntax error reads `invalid decimal literal — a number takes a message in parentheses: (1).abs(…)`

#### Scenario: Another invalid literal is left alone
- **WHEN** a program contains `x = 1abc`
- **THEN** the syntax error reads `invalid decimal literal`

### Requirement: print and exec written as statements answer their validator's sentence
A syntax error for which CPython recommends calling `print` or `exec` SHALL
read as the sentence the validator answers for that call.

#### Scenario: print as a statement
- **WHEN** a program contains `print "hi"`
- **THEN** the syntax error reads `print() is forbidden — use obj.print() instead`

#### Scenario: exec as a statement
- **WHEN** a program contains `exec "x"`
- **THEN** the syntax error reads `exec() is forbidden — metaprogramming is not allowed`

### Requirement: An assignment to the answer of a message is hinted
A syntax error caused by assigning to a call, plainly or with an augmented
operator, SHALL say that the answer of a message cannot be assigned, and SHALL
name `at_put` when the message is `at`.

#### Scenario: Assigning to at
- **WHEN** a program contains `x.at(0) = 3`
- **THEN** the syntax error reads `cannot assign to the answer of a message — to change an element, write obj.at_put(key, value)`

#### Scenario: An augmented assignment to at
- **WHEN** a program contains `x.at(0) += 1`
- **THEN** the syntax error reads `cannot assign to the answer of a message — to change an element, write obj.at_put(key, value)`

#### Scenario: Assigning to another message
- **WHEN** a program contains `x.len() = 3`
- **THEN** the syntax error reads `cannot assign to the answer of a message — assign to a name, or send a message that changes the object`

### Requirement: A statement inside a block is named as one
A syntax error caused by a statement written as the body of a `lambda` SHALL
say that a block holds one expression, followed by what to write: the
validator's sentence for a statement a validator forbids, and POOP's own for
`return`, `pass` and an assignment.

#### Scenario: return
- **WHEN** a program contains `f = lambda: return 1`
- **THEN** the syntax error reads `a block holds one expression, not a statement; a block answers its expression — drop the return`

#### Scenario: pass
- **WHEN** a program contains `f = lambda: pass`
- **THEN** the syntax error reads `a block holds one expression, not a statement; a block that does nothing is lambda: None`

#### Scenario: A statement a validator forbids
- **WHEN** a program contains `f = lambda: raise ValueError`
- **THEN** the syntax error reads `a block holds one expression, not a statement; raise is forbidden — use ExcType.raise_('msg') instead`

#### Scenario: An assignment
- **WHEN** a program contains `f = lambda: x = 1` or `xs.do(lambda x: y = x)`
- **THEN** the syntax error reads `a block holds one expression, not a statement; it cannot assign — send a message that changes an object, such as obj.set_attr(name, value)`

#### Scenario: An augmented assignment
- **WHEN** a program contains `c.if_true(lambda: x += 1)`
- **THEN** the syntax error reads `a block holds one expression, not a statement; it cannot assign — send a message that changes an object, such as obj.set_attr(name, value)`

#### Scenario: A block that is an argument among others
- **WHEN** a program contains `c.if_true_if_false(lambda: return 1, lambda: 2)`
- **THEN** the syntax error reads `a block holds one expression, not a statement; a block answers its expression — drop the return`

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

#### Scenario: A keyword selector ends at a comma
- **WHEN** a program contains `x at: 0, y at: 1`
- **THEN** the syntax error reads `invalid syntax — if at: is a message, write obj.at(…)`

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

### Requirement: A hint keeps the position and reads the same however the program is run
A hinted syntax error SHALL point where CPython pointed, and SHALL read the
same from a file, from `-c`, from standard input and at the REPL's prompt.

#### Scenario: The caret is CPython's
- **WHEN** `poop -c '1.print()'` is run
- **THEN** standard error shows the hinted sentence, the line `1.print()` and a caret under the dot, and the command exits with code 2

#### Scenario: At the prompt
- **WHEN** `1.print()` is entered at the REPL's prompt
- **THEN** the REPL reports `invalid decimal literal — a number takes a message in parentheses: (1).print(…)` and the session goes on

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
