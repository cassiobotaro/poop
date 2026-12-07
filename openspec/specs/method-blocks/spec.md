# method-blocks Specification

## Purpose

What a method read off a POOP object or class answers: a block that prints,
compares and calls, whichever kind of method it is and whichever side it is
read from, so a reader never meets CPython's `function` or `method`.

## Requirements

### Requirement: A static method read off an instance or its class is a block
A `staticmethod` of a wrapper (`maketrans` on `str`, `bytes`, `bytearray`)
SHALL answer a block when read off an instance or off the class, never
CPython's raw function.

#### Scenario: Read off the class
- **WHEN** a program sends `str.maketrans.print()`
- **THEN** the output is `<block>`

#### Scenario: Read off an instance
- **WHEN** a program sends `"".maketrans.print()`
- **THEN** the output is `<block>`

#### Scenario: Read off a byte class
- **WHEN** a program sends `bytes.maketrans.callable().print()`
- **THEN** the output is `True`

### Requirement: A class method read off the class is a block
A `classmethod` of a wrapper (`from_bytes`, `fromhex`, `fromkeys`,
`from_number`, `is_subclass`) SHALL answer a block when read off the class, as
it already does when read off an instance.

#### Scenario: Read off the class
- **WHEN** a program sends `int.from_bytes.print()`
- **THEN** the output is `<block>`

#### Scenario: Read off an instance still answers a block
- **WHEN** a program sends `(5).from_bytes.print()`
- **THEN** the output is `<block>`

### Requirement: Two reads of one static or class method are equal
Reading the same `staticmethod` or `classmethod` twice SHALL answer blocks
that compare equal and hash alike, as two reads of an instance method do.

#### Scenario: A static method read twice
- **WHEN** a program sends `(str.maketrans == str.maketrans).print()`
- **THEN** the output is `True`

#### Scenario: A class method read twice
- **WHEN** a program sends `(int.from_bytes == int.from_bytes).print()`
- **THEN** the output is `True`

#### Scenario: Two different methods are not equal
- **WHEN** a program sends `(str.maketrans == bytes.maketrans).print()`
- **THEN** the output is `False`

### Requirement: The block calls as the method did, with the method's arity wording
The block answered for a static or class method SHALL call exactly as the
method does and SHALL keep CPython's cloaked arity sentence for a wrong call,
as a block made from an instance method does.

#### Scenario: A static method call
- **WHEN** a program sends `str.maketrans("a", "b").print()`
- **THEN** the output is `{97: 98}`

#### Scenario: A class method call
- **WHEN** a program sends `int.from_bytes(b"\x05").print()`
- **THEN** the output is `5`

#### Scenario: A wrong-arity call keeps the method's sentence
- **WHEN** a program sends `str.maketrans()`
- **THEN** a `TypeError` is raised whose message reads `str.maketrans() missing 1 required positional argument: 'x'`

### Requirement: An instance method read off the class is still refused
Reading a plain instance method off the class SHALL keep answering the
class-side refusal, never a block.

#### Scenario: The refusal is unchanged
- **WHEN** a program sends `str.upper()`
- **THEN** an `AttributeError` is raised whose message reads `str does not understand #upper — #upper asks an instance; send it to one`

### Requirement: A property read off the class is refused as an instance message
A `@property` read off its class SHALL be refused with the sentence an
instance method read off the class is refused with, on the class and on its
subclasses, and SHALL NOT be listed among the messages the class understands.
The reflective read SHALL answer a block that takes the receiver.

#### Scenario: The written read is refused
- **WHEN** a class `A` defines `@property` over `def p(self): return 1` and a program runs `A.p`
- **THEN** an `AttributeError` is raised reading `A does not understand #p — #p asks an instance; send it to one`

#### Scenario: A subclass is refused under its own name
- **WHEN** `class B(A): pass` is defined over the same class and a program runs `B.p`
- **THEN** an `AttributeError` is raised reading `B does not understand #p — #p asks an instance; send it to one`

#### Scenario: An instance still answers it
- **WHEN** a program runs `A().p.print()` on the same class
- **THEN** the output is `1`

#### Scenario: The reflective read answers a block over the receiver
- **WHEN** a program runs `A.get_attr("p")(A()).print()` on the same class
- **THEN** the output is `1`

#### Scenario: The class does not list it and the instance does
- **WHEN** a program runs `A.dir().includes("p").print()` and then `A().dir().includes("p").print()` on the same class
- **THEN** the output is `False`, then `True`

#### Scenario: The class can still rebind the name
- **WHEN** a program runs `A.p = 5` and then `A.p.print()` on the same class
- **THEN** the output is `5`

### Requirement: A block answers block as its class name
A block literal and a method read off an object without a call SHALL answer
`block` to `class_name()`, and a message neither understands SHALL be refused
naming `block`.

#### Scenario: A block literal
- **WHEN** a program runs `(lambda: 1).class_name().print()`
- **THEN** the output is `block`

#### Scenario: A method read without a call
- **WHEN** a program runs `"abc".get_attr("upper").class_name().print()`
- **THEN** the output is `block`

#### Scenario: A message a block does not understand
- **WHEN** a program runs `(lambda: 1).foo()`
- **THEN** an `AttributeError` is raised reading `block does not understand #foo — try :methods to list its messages`
