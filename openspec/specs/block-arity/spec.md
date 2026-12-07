# block-arity Specification

## Purpose

How a block refuses a call that hands it the wrong arguments: the sentence is
always POOP's, names the block and the counts, and never a Python name, a
Python calling convention or an internal of the interpreter.

## Requirements

### Requirement: A block made from a builtin's method refuses wrong arity in POOP's wording
A block answered by `get_attr` for a method or classmethod of a builtin
wrapper SHALL refuse a call with the wrong number of arguments with POOP's
arity sentence, exactly as a block literal does, regardless of how the
method's parameters are annotated in the interpreter's own source.

#### Scenario: A classmethod fetched by name and called with nothing
- **WHEN** a program runs `f = int.get_attr("from_bytes")` and then `f()`
- **THEN** a `TypeError` is raised whose message reads `block expects 1 to 2 arguments, got 0`

#### Scenario: A classmethod with an optional parameter
- **WHEN** a program runs `f = dict.get_attr("fromkeys")` and then `f()`
- **THEN** a `TypeError` is raised whose message reads `block expects 1 to 2 arguments, got 0`

#### Scenario: No interpreter name reaches the program
- **WHEN** a program calls any block made by `get_attr` from a builtin wrapper's method with the wrong number of arguments
- **THEN** the error is a `TypeError`, not a `NameError`, and its message contains none of the interpreter's own class names (`Bytes`, `Iterable`, `NoneClass`, `Callable`)

### Requirement: A block made from a builtin's method refuses an unknown keyword in POOP's wording
Such a block SHALL refuse a keyword argument it does not take with POOP's
keyword sentence, naming the keyword the program wrote.

#### Scenario: An unexpected keyword
- **WHEN** a program runs `f = int.get_attr("from_bytes")` and then `f(b"\x01", nope=1)`
- **THEN** a `TypeError` is raised whose message names `nope` and begins with `block`

### Requirement: A call on a value that is no block is refused in POOP's words
Calling a value that is neither a block, a class nor an object whose class
defines its own call SHALL be refused with a sentence that names the value's
class and says it is no block.

#### Scenario: A number
- **WHEN** a program runs `(1)()`
- **THEN** a `TypeError` is raised reading `an int cannot be called — it is not a block`

#### Scenario: The answer of print
- **WHEN** a program runs `"a".print()()`
- **THEN** the output is `a`, and a `TypeError` is raised reading `a NoneType cannot be called — it is not a block`

#### Scenario: An object of a class that defines no call
- **WHEN** a program defines `class A: pass` and runs `A()()`
- **THEN** a `TypeError` is raised reading `an A cannot be called — it is not a block`

#### Scenario: An object of a class that defines its own call still answers
- **WHEN** a class `A` defines `def __call__(self, x): return x` and a program runs `A()(3).print()`
- **THEN** the output is `3`

### Requirement: A block of N parameters receives the elements of one N-tuple
When a block is called with one positional argument and no keyword, the
argument is a `tuple` of n elements with n ≥ 2, and the block cannot take one
argument but takes exactly n, the block SHALL be called with the n elements.
A block that can take one argument SHALL receive the tuple itself.

#### Scenario: The pairs of a dict
- **WHEN** a program runs `{"a": 1, "b": 2}.items().do(lambda k, v: (k + "=" + str(v)).print())`
- **THEN** the output is `a=1` then `b=2`

#### Scenario: An index and its element
- **WHEN** a program runs `["x", "y"].enumerate().do(lambda i, s: (str(i) + s).print())`
- **THEN** the output is `0x` then `1y`

#### Scenario: Zipped values through map
- **WHEN** a program runs `list([1, 2].zip([10, 20]).map(lambda a, b: a + b)).repr().print()`
- **THEN** the output is `[11, 22]`

#### Scenario: A one-parameter block still receives the tuple
- **WHEN** a program runs `{"a": 1}.items().do(lambda kv: kv.repr().print())`
- **THEN** the output is `('a', 1)`

#### Scenario: A count that does not match is refused as before
- **WHEN** a program runs `[(1, 2, 3)].do(lambda a, b: a)`
- **THEN** a `TypeError` is raised reading `block expects 2 arguments, got 1`

#### Scenario: A list is not spread
- **WHEN** a program runs `[[1, 2]].do(lambda a, b: a)`
- **THEN** a `TypeError` is raised reading `block expects 2 arguments, got 1`

#### Scenario: A failure inside the spread block is reported alone
- **WHEN** a program runs `{"a": 1}.items().do(lambda k, v: v / 0)`
- **THEN** a `ZeroDivisionError` is raised reading `division by zero`, with no exception chained to it
