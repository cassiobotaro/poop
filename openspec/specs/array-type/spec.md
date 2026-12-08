# array-type Specification

## Purpose

`Array`, the injected type that is Python's `array.array` and carries the
`array` module on its class side: an array's methods and attributes, its
collection messages, `Array.typecodes` and `Array.ArrayType`, and the
refusals.

## Requirements

### Requirement: Array is reachable and builds an array
`Array` SHALL be in scope in every program with no import, SHALL answer
`array` to `name()`, and SHALL build an array from a type code and what
Python's `array` constructor takes.

#### Scenario: Its name
- **WHEN** a program runs `Array.name().print()`
- **THEN** it prints `array`

#### Scenario: Building one
- **WHEN** a program runs `Array("i", [1, 2, 3]).print()`
- **THEN** it prints `array('i', [1, 2, 3])`

#### Scenario: From bytes
- **WHEN** a program runs `Array("B", b"ab").print()`
- **THEN** it prints `array('B', [97, 98])`

#### Scenario: Shadowing it
- **WHEN** a program contains `Array = 1`
- **THEN** validation fails as it does for `Math = 1`

#### Scenario: A typecode of the wrong kind
- **WHEN** a program runs `Array(5)`
- **THEN** a `TypeError` is raised reading `#Array expects a typecode as a str, got an int`

### Requirement: An array answers Python's methods and attributes
An array SHALL answer every public method of Python 3.15's `array.array`
under its name and parameters, and SHALL have `typecode` and `itemsize` as
read-only attributes. Its elements SHALL be answered as POOP values.

#### Scenario: Appending
- **WHEN** a program runs `a = Array("i", [1])`, `a.append(2)` and `a.print()`
- **THEN** it prints `array('i', [1, 2])`

#### Scenario: The attributes
- **WHEN** a program runs `Array("h").typecode.print()` and `Array("h").itemsize.print()`
- **THEN** it prints `h` and `2`

#### Scenario: Bytes out and in
- **WHEN** a program runs `d = Array("d")`, `d.frombytes(Array("d", [0.5]).tobytes())` and `d.tolist().repr().print()`
- **THEN** it prints `[0.5]`

#### Scenario: Through a binary file
- **WHEN** a program writes `Array("h", [1, 2])` with `tofile` to a `File` opened with `"wb"` and reads it back with `fromfile(f, 2)` into `Array("h")`
- **THEN** the second array prints `array('h', [1, 2])`

### Requirement: An array is a collection
An array SHALL answer the sequence messages `list` answers (`len`, `at`,
`at_put`, `slice`, `includes`, `reversed`, `iter`) and the operators `+`,
`*`, `+=`, `*=`, `==` and `<`, and SHALL answer every collection message over
its elements.

#### Scenario: Summing
- **WHEN** a program runs `Array("i", [1, 2, 3]).sum().print()`
- **THEN** it prints `6`

#### Scenario: Mapping
- **WHEN** a program runs `list(Array("i", [1, 2]).map(lambda x: x * 2)).repr().print()`
- **THEN** it prints `[2, 4]`

#### Scenario: Reading an element
- **WHEN** a program runs `Array("d", [0.5, 1.5]).at(1).print()`
- **THEN** it prints `1.5`

### Requirement: The class holds the array module
`Array` SHALL hold `typecodes` as a `tuple` of `str` and `ArrayType` as
`Array` itself.

#### Scenario: The type codes
- **WHEN** a program runs `Array.typecodes.at(0).print()`
- **THEN** it prints `b`

#### Scenario: The alias
- **WHEN** a program runs `Array.ArrayType.is_identical(Array).print()`
- **THEN** it prints `True`

### Requirement: A wrong element is refused naming the message and the type code
An element of the wrong kind SHALL raise a `TypeError` naming the message and
the array's type code; a value out of range SHALL keep CPython's sentence.

#### Scenario: A str in an int array
- **WHEN** a program runs `Array("i").append("x")`
- **THEN** a `TypeError` is raised reading `#append expects an int for an array of typecode 'i', got a str`

#### Scenario: Out of range
- **WHEN** a program runs `Array("b", [300])`
- **THEN** an `OverflowError` is raised reading `signed char is greater than maximum`

#### Scenario: Text from a number array
- **WHEN** a program runs `Array("i").tounicode()`
- **THEN** a `ValueError` is raised reading `#tounicode is answered by an array of typecode 'u' or 'w' only, got typecode 'i'`
