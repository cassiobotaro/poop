# Spec Delta

## ADDED Requirements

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
