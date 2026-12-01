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
A syntax error outside the four families SHALL read as CPython wrote it.

#### Scenario: An unclosed bracket
- **WHEN** a program contains `x = (1`
- **THEN** the syntax error reads `'(' was never closed`

#### Scenario: An assignment inside a call that is no block
- **WHEN** a program contains `f(x.y = 1)`
- **THEN** the syntax error reads `expression cannot contain assignment, perhaps you meant "=="?`

#### Scenario: Two expressions in one block
- **WHEN** a program contains `c.if_true(lambda: a.print() b.print())`
- **THEN** the syntax error reads `invalid syntax. Perhaps you forgot a comma?`
