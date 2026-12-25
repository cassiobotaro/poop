# protocol-slots Specification

## Purpose

What a program's class and CPython hand each other through the protocol slots
the class defines, and how a failure in that exchange is worded.

## Requirements

### Requirement: A class's format slot receives and answers POOP strings
A class that defines `__format__` SHALL receive the spec as a POOP `str` and
answer a POOP `str`, through `obj.format(spec)` and through a template field
alike. An answer that is not a `str` SHALL be refused by role, and a failure
the method raises itself SHALL reach the program as raised.

#### Scenario: The format message reaches the class's own formatting
- **WHEN** a class `A` defines `def __format__(self, spec): return "F" + spec.upper()` and a program runs `A().format("z").print()`
- **THEN** the output is `FZ`

#### Scenario: A template field reaches it too
- **WHEN** the same class is formatted with `"{:ab}".format(A()).print()`
- **THEN** the output is `FAB`

#### Scenario: An answer that is not a str
- **WHEN** a class `A` defines `def __format__(self, spec): return 5` and a program runs `A().format("z")`
- **THEN** a `TypeError` is raised reading `A's format must be a str, got an int`

#### Scenario: The same refusal from a template
- **WHEN** the same class is formatted with `"{:z}".format(A())`
- **THEN** a `TypeError` is raised reading `A's format must be a str, got an int`

#### Scenario: The method's own failure is not hidden
- **WHEN** a class `A` defines `def __format__(self, spec): return TypeError.raise_("mine")` and a program runs `A().format("z")`
- **THEN** a `TypeError` is raised reading `mine`

#### Scenario: A class without the slot keeps its refusal
- **WHEN** a class `A` defines no `__format__` and a program runs `A().format("z")`
- **THEN** a `TypeError` is raised reading `A takes no format spec — only a number, a string or bytes does`

### Requirement: A class's index slot answers a POOP integer
A class that defines `__index__` SHALL answer an `int` or a `bool` from it,
and every message that takes an integer SHALL read the object through that
answer. An answer of any other kind SHALL be refused by role.

#### Scenario: The object stands where an integer is expected
- **WHEN** a class `A` defines `def __index__(self): return 2` and a program runs `range(A()).print()`, `[1, 2, 3].at(A()).print()` and `("ab" * A()).print()`
- **THEN** the output is `range(0, 2)`, then `3`, then `abab`

#### Scenario: A bool answers its int side
- **WHEN** a class `A` defines `def __index__(self): return True` and a program runs `[1, 2, 3].at(A()).print()`
- **THEN** the output is `2`

#### Scenario: An answer that is not an integer
- **WHEN** a class `A` defines `def __index__(self): return "x"` and a program runs `range(A())`
- **THEN** a `TypeError` is raised reading `A's index must be an int, got a str`

#### Scenario: at reports the same refusal
- **WHEN** the same class is used in `[1, 2, 3].at(A())`
- **THEN** a `TypeError` is raised reading `A's index must be an int, got a str`

### Requirement: A wrong iterator is refused by role
A class whose `__iter__` answers a value that is not an iterator SHALL be
refused with a sentence naming the class and what it answered. When the answer
is a collection, the sentence SHALL say how to get an iterator from it.

#### Scenario: The collection itself, not its iterator
- **WHEN** a class `A` defines `def __iter__(self): return [1, 2]` and a program runs `list(A())`
- **THEN** a `TypeError` is raised reading `A's iteration must be an iterator, got a list — send it #iter`

#### Scenario: A value that is no collection
- **WHEN** a class `A` defines `def __iter__(self): return 5` and a program runs `list(A())`
- **THEN** a `TypeError` is raised reading `A's iteration must be an iterator, got an int`

#### Scenario: An iterator passes
- **WHEN** a class `A` defines `def __iter__(self): return [1, 2].iter()` and a program runs `list(A()).print()`
- **THEN** the output is `1 2`

### Requirement: A negative length is refused by role
A class whose `__len__` answers a negative `int` SHALL be refused with a
sentence naming the class and the value.

#### Scenario: A length below zero
- **WHEN** a class `A` defines `def __len__(self): return -1` and a program runs `A().len()`
- **THEN** a `ValueError` is raised reading `A's length must not be negative, got -1`

### Requirement: A refusal names a program's class as POOP names it
A sentence CPython composes about a program's class SHALL name the class by
its own name, without a module in front of it and without the path of the
classes and methods it was defined in.

#### Scenario: An unhashable object as a set element
- **WHEN** a class `A` defines `def __eq__(self, other): return True` and a program runs `{A()}`
- **THEN** a `TypeError` is raised reading `cannot use 'A' as a set element (unhashable type: 'A')`

#### Scenario: An unhashable object as a dict key
- **WHEN** the same class is used in `{A(): 1}`
- **THEN** a `TypeError` is raised reading `cannot use 'A' as a dict key (unhashable type: 'A')`

#### Scenario: A class defined inside a method
- **WHEN** a method `m` of a class `A` defines a class `B` with `def __eq__(self, other): return True` and runs `{B()}`
- **THEN** a `TypeError` is raised reading `cannot use 'B' as a set element (unhashable type: 'B')`

#### Scenario: A program's class still holds its own state
- **WHEN** a program defines `class A: pass` and runs `A.count = 5` and then `A.count.print()`
- **THEN** the output is `5`

### Requirement: A class's int slot converts it to an int
`int(obj)` SHALL answer what the `__int__` of the object's class answers, and
what its `__index__` answers when the class defines no `__int__`. An answer
that is neither an `int` nor a `bool` SHALL be refused by role, and a failure
the method raises itself SHALL reach the program as raised.

#### Scenario: The class converts itself
- **WHEN** a class `A` defines `def __int__(self): return 3` and a program runs `int(A()).print()`
- **THEN** the output is `3`

#### Scenario: The index slot stands in
- **WHEN** a class `A` defines only `def __index__(self): return 2` and a program runs `int(A()).print()`
- **THEN** the output is `2`

#### Scenario: A bool answers its int side
- **WHEN** a class `A` defines `def __int__(self): return True` and a program runs `int(A()).print()`
- **THEN** the output is `1`

#### Scenario: A subclass's override is read
- **WHEN** a class `N` extends `int` and defines `def __int__(self): return 9`, and a program runs `int(N(1)).print()`
- **THEN** the output is `9`

#### Scenario: An answer that is not an int
- **WHEN** a class `A` defines `def __int__(self): return "x"` and a program runs `int(A())`
- **THEN** a `TypeError` is raised reading `A's int value must be an int, got a str`

#### Scenario: The method's own failure is not hidden
- **WHEN** a class `A` defines `def __int__(self): return ValueError.raise_("mine")` and a program runs `int(A())`
- **THEN** a `ValueError` is raised reading `mine`

#### Scenario: A float slot does not make an int
- **WHEN** a class `F` defines only `def __float__(self): return 2.5` and a program runs `int(F())`
- **THEN** a `TypeError` is raised reading `cannot convert F to int`

### Requirement: A class's float slot converts it to a float
`float(obj)` SHALL answer what the `__float__` of the object's class answers,
and the float of what its `__index__` answers when the class defines no
`__float__`. An answer that is not a `float` SHALL be refused by role.

#### Scenario: The class converts itself
- **WHEN** a class `A` defines `def __float__(self): return 1.5` and a program runs `float(A()).print()`
- **THEN** the output is `1.5`

#### Scenario: The index slot stands in
- **WHEN** a class `A` defines only `def __index__(self): return 2` and a program runs `float(A()).print()`
- **THEN** the output is `2.0`

#### Scenario: A subclass's override is read
- **WHEN** a class `N` extends `int` and defines `def __float__(self): return 9.5`, and a program runs `float(N(1)).print()`
- **THEN** the output is `9.5`

#### Scenario: An int is not a float
- **WHEN** a class `A` defines `def __float__(self): return 1` and a program runs `float(A())`
- **THEN** a `TypeError` is raised reading `A's float value must be a float, got an int`

### Requirement: A class's complex slot converts it to a complex
`complex(obj)` SHALL answer what the `__complex__` of the object's class
answers, else the complex of its float value, else that of its index. The
imaginary part SHALL be read from `__float__` or `__index__` and never from
`__complex__`. A subclass of `float` or `Decimal` SHALL be asked for its
`__complex__` alone, as in Python. An answer of `__complex__` that is not a `complex` SHALL be
refused by role.

#### Scenario: The class converts itself
- **WHEN** a class `A` defines `def __complex__(self): return 1j` and a program runs `complex(A()).print()`
- **THEN** the output is `1j`

#### Scenario: The float slot stands in
- **WHEN** a class `F` defines only `def __float__(self): return 2.25` and a program runs `complex(F()).print()` and `complex(1, F()).print()`
- **THEN** the output is `(2.25+0j)`, then `(1+2.25j)`

#### Scenario: The index slot stands in
- **WHEN** a class `A` defines only `def __index__(self): return 2` and a program runs `complex(A()).print()`
- **THEN** the output is `(2+0j)`

#### Scenario: A Decimal and a Fraction convert
- **WHEN** a program runs `complex(Decimal("2")).print()` and `complex(Fraction(1, 2)).print()`
- **THEN** the output is `(2+0j)`, then `(0.5+0j)`

#### Scenario: A float is not a complex
- **WHEN** a class `A` defines `def __complex__(self): return 1.0` and a program runs `complex(A())`
- **THEN** a `TypeError` is raised reading `A's complex value must be a complex, got a float`

### Requirement: A class's bytes slot converts it to bytes
`bytes(obj)` SHALL answer what the `__bytes__` of the object's class answers,
before it reads the object as a text, a size or a collection. An answer that is
not a `bytes` SHALL be refused by role. `bytearray(obj)` SHALL NOT read the
slot.

#### Scenario: The class converts itself
- **WHEN** a class `A` defines `def __bytes__(self): return b"q"` and a program runs `bytes(A()).print()`
- **THEN** the output is `b'q'`

#### Scenario: A collection's override is read
- **WHEN** a class `L` extends `list` and defines `def __bytes__(self): return b"l"`, and a program runs `bytes(L([1])).print()`
- **THEN** the output is `b'l'`

#### Scenario: An answer that is not bytes
- **WHEN** a class `A` defines `def __bytes__(self): return "x"` and a program runs `bytes(A())`
- **THEN** a `TypeError` is raised reading `A's bytes value must be a bytes, got a str`

#### Scenario: A bytearray does not ask
- **WHEN** a class `A` defines only `def __bytes__(self): return b"q"` and a program runs `bytearray(A())`
- **THEN** a `TypeError` is raised

### Requirement: The percent operator reads the conversion slots
The `%d`, `%i` and `%u` codes SHALL print the int value of an object whose
class defines `__int__`, the `%e`, `%f` and `%g` codes the float value of one
that defines `__float__` or `__index__`, and the `%b` code of a `bytes`
template the bytes value of one that defines `__bytes__`. The `%x` and `%o`
codes SHALL keep reading `__index__` alone. A subclass of `int` SHALL print its
own value under `%d`, whatever its `__int__` answers, as in Python.

#### Scenario: Each code reads its slot
- **WHEN** a class `A` defines `__int__` answering `3`, `__float__` answering `1.5` and `__bytes__` answering `b"q"`, and a program runs `("%d" % A()).print()`, `("%f" % A()).print()` and `(b"%b" % A()).print()`
- **THEN** the output is `3`, then `1.500000`, then `b'q'`

#### Scenario: A subclass of int is already an int
- **WHEN** a class `N` extends `int` and defines `def __int__(self): return 9`, and a program runs `("%d" % N(1)).print()`
- **THEN** the output is `1`

#### Scenario: A hexadecimal needs an index
- **WHEN** the same class is used in `"%x" % A()`
- **THEN** a `TypeError` is raised reading `format argument: %x requires an integer, not A`

### Requirement: Math and Cmath read the conversion slots
A message of `Math` that takes a real number SHALL take an object whose class
defines `__float__` or `__index__`. A message of `Cmath` that takes a number
SHALL take those and one whose class defines `__complex__`, which it reads
first. A number SHALL be read as it is wherever Python reads it so: a subclass
of `float` keeps its own value under `Math.sqrt`.

#### Scenario: Math reads the float slot
- **WHEN** a class `F` defines `def __float__(self): return 2.25` and a program runs `Math.sqrt(F()).print()` and `Math.floor(F()).print()`
- **THEN** the output is `1.5`, then `2`

#### Scenario: Cmath reads the complex slot
- **WHEN** a class `A` defines `def __complex__(self): return -1+0j` and a program runs `Cmath.sqrt(A()).print()`
- **THEN** the output is `1j`

#### Scenario: An object with no slot keeps its refusal
- **WHEN** a class `C` defines none of the slots and a program runs `Math.sqrt(C())`
- **THEN** a `TypeError` is raised reading `#sqrt expects a real number, got a C`
