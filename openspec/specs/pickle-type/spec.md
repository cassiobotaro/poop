# pickle-type Specification

## Purpose

`Pickle`, the injected class that mirrors Python's `pickle` module: what it answers and what it refuses.

## Requirements

### Requirement: Pickle is reachable and has no instances
`Pickle` SHALL be in scope in every program with no import, SHALL answer
`Pickle` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Pickle.name().print()`
- **THEN** it prints `Pickle`

#### Scenario: Instantiating it
- **WHEN** a program runs `Pickle()`
- **THEN** a `TypeError` is raised reading `Pickle has no instances — send its functions to the class, as in Pickle.dumps(xs)`

### Requirement: Values and program instances round-trip
`Pickle.loads` SHALL rebuild what `Pickle.dumps` wrote: POOP's values, with
cycles and shared parts kept, and instances of the program's own classes.

#### Scenario: A program instance
- **WHEN** a program defining `class Point(object)` with `x` and `y` runs `Pickle.loads(Pickle.dumps(Point(1, 2))).x.print()`
- **THEN** it prints `1`

#### Scenario: A list holding itself
- **WHEN** a program runs `xs = [1]`, `xs.append(xs)` and `ys = Pickle.loads(Pickle.dumps(xs))`, then `ys.at(1).is_identical(ys).print()`
- **THEN** it prints `True`

### Requirement: Loading finds any global, as Python's does
`Pickle.loads` SHALL find every global the data names as Python's
`Unpickler.find_class` finds it, and run what the data calls; a name under
`__main__` SHALL be found among the running program's top-level classes. Data
that names a global other than the natives POOP's values are written as SHALL
be read in a Python process of its own, so what it calls never reaches the
interpreter that runs the program. A program class SHALL be handed POOP values
only. What was read SHALL come back as POOP values, and a value no POOP type
twins SHALL be refused with `Pickle.UnpicklingError`.

#### Scenario: os.system
- **WHEN** a program runs `Pickle.loads(b"cos\nsystem\n(S'echo hi'\ntR.").print()`
- **THEN** the command runs, printing `hi`, and `0` is printed

#### Scenario: A Python function
- **WHEN** a program runs `Pickle.loads(b"cbuiltins\nprint\n.")`
- **THEN** a `Pickle.UnpicklingError` is raised reading `cannot load a builtin_function_or_method — only POOP's values and the program's own classes are loaded`

#### Scenario: Data that changes the interpreter
- **WHEN** a program runs `Pickle.loads(b"cbuiltins\nexec\n(S'import poop.types.int as m; m.Int.__add__ = lambda a, b: m.Int(42)'\n(dtR.")`, then `(1 + 1).print()`
- **THEN** it prints `2`

#### Scenario: A value of the interpreter's own
- **WHEN** a program runs `Pickle.loads(b"cbuiltins\n__import__\n(S'sys'\ntR.")`
- **THEN** a `Pickle.UnpicklingError` is raised reading `cannot load a module — only POOP's values and the program's own classes are loaded`

#### Scenario: A module no one has
- **WHEN** a program runs `Pickle.loads(b"cnope\nx\n.")`
- **THEN** a `ModuleNotFoundError` is raised reading `No module named 'nope'`

### Requirement: Dumping refuses what is no POOP value
`Pickle.dumps` SHALL refuse a value that no POOP type twins.

#### Scenario: A block
- **WHEN** a program runs `Pickle.dumps(lambda: 1)`
- **THEN** a `Pickle.PicklingError` is raised reading `cannot pickle a block — only POOP's values and the program's own classes are pickled`

### Requirement: A program's find_class is asked about every global
A program's subclass of `Pickle.Unpickler` that overrides `find_class` SHALL
be asked about each global the data names before any global it lets through
is read, and SHALL let one through only by answering what
`super().find_class(module, name)` answers or one of the program's classes.

#### Scenario: A refused global
- **WHEN** a program's `find_class` raises `Pickle.UnpicklingError` for `os.system` and loads data that calls `os.getcwd` and then `os.system`
- **THEN** the error is raised and neither global runs

#### Scenario: A wrong answer
- **WHEN** a program's `find_class` answers `5`
- **THEN** a `TypeError` is raised reading `#find_class must answer what the mirror's own #find_class answers or one of the program's classes, got an int`

### Requirement: Enum members and named tuples are written by their class
`Pickle.dumps` SHALL write a member of a program's enum and an instance of a
class `namedtuple` built as their class, by its name, called with the value
or the items, and `Pickle.loads` SHALL answer the running program's member or
an instance of its class.

#### Scenario: An enum member
- **WHEN** a program defines `class Color(Enum)` with `RED = 1` and runs `Pickle.loads(Pickle.dumps(Color.RED)).is_identical(Color.RED)`
- **THEN** it answers `True`

#### Scenario: A named tuple
- **WHEN** a program runs `P = namedtuple("P", ["x", "y"])` and `Pickle.loads(Pickle.dumps(P(1, 2))).is_instance(P)`
- **THEN** it answers `True`

### Requirement: A program class is named as Python names it
`Pickle.dumps` SHALL write a program class as the global `__main__` and its
name, so that the Python program that defines the same class reads it.

#### Scenario: Python reads it
- **WHEN** a POOP program writes `Pickle.dumps(Point(1, 2))` and a Python script that defines `class Point` reads the bytes with `pickle.loads`
- **THEN** it answers a `Point` whose `x` is `1`

### Requirement: A LogRecord is written as Python writes one
`Pickle.dumps` SHALL write a `Logging.LogRecord` as the `logging.LogRecord`
Python writes, and `Pickle.loads` SHALL answer a `Logging.LogRecord` for one.

#### Scenario: A round trip
- **WHEN** a program runs `Pickle.loads(Pickle.dumps(Logging.makeLogRecord({"msg": "m %d", "args": (1,)}))).getMessage().print()`
- **THEN** it prints `m 1`
