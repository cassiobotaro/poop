# json-type Specification

## Purpose

`Json`, the injected class that mirrors Python's `json` module: `dumps` and
`loads` as class-side messages, what each answers and what each refuses.

## Requirements

### Requirement: Json is reachable and has no instances
`Json` SHALL be in scope in every program with no import, SHALL answer `Json`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Json.name().print()`
- **THEN** it prints `Json`

#### Scenario: Instantiating it
- **WHEN** a program runs `Json()`
- **THEN** a `TypeError` is raised reading `Json has no instances — send its functions to the class, as in Json.dumps([1, 2])`

#### Scenario: Shadowing it
- **WHEN** a program contains `Json = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: dumps encodes POOP values as json.dumps does
`Json.dumps(obj)` SHALL answer the `str` that `json.dumps` answers for the
same value, and SHALL take `json.dumps`'s keyword parameters but `cls` and
`**kw`.

#### Scenario: A nested value
- **WHEN** a program runs `Json.dumps({"a": [1, 2.5, True, None], "b": "ç"}).print()`
- **THEN** it prints `{"a": [1, 2.5, true, null], "b": "ç"}`

#### Scenario: Keyword parameters
- **WHEN** a program runs `Json.dumps({"b": 1, "a": (2,)}, sort_keys=True, indent=2, ensure_ascii=False)`
- **THEN** the answer is `json.dumps`'s for the same arguments

#### Scenario: A value json cannot encode
- **WHEN** a program runs `Json.dumps({1, 2})`
- **THEN** a `TypeError` is raised reading `Object of type set is not JSON serializable`

#### Scenario: A default block
- **WHEN** a program runs `Json.dumps({1, 2}, default=lambda o: o.sorted()).print()`
- **THEN** it prints `[1, 2]`

#### Scenario: A list that holds itself
- **WHEN** a program builds `xs = [1]`, runs `xs.append(xs)` and `Json.dumps(xs)`
- **THEN** a `ValueError` is raised reading `Circular reference detected`

#### Scenario: A wrong kind of indent
- **WHEN** a program runs `Json.dumps([1], indent=1.5)`
- **THEN** a `TypeError` is raised reading `#dumps's indent must be none, an int or a str, got a float`

### Requirement: loads decodes a JSON text into POOP values
`Json.loads(s)` SHALL take a `str`, a `bytes` or a `bytearray` and SHALL
answer `json.loads`'s value as POOP values.

#### Scenario: A nested text
- **WHEN** a program runs `Json.loads('{"a": [1, 2.5, true, null]}').at("a").print()`
- **THEN** it prints `1 2.5 True None`, a POOP `list` whose elements answer POOP messages

#### Scenario: A hook
- **WHEN** a program runs `Json.loads('[1.5]', parse_float=lambda s: s + "!")`
- **THEN** the answer is `['1.5!']`

#### Scenario: A malformed text
- **WHEN** a program runs `Json.loads("{")`
- **THEN** a `Json.JSONDecodeError` is raised with `json`'s sentence, `Expecting property name enclosed in double quotes: line 1 column 2 (char 1)`, and `except_(ValueError, …)` catches it

#### Scenario: A wrong kind of text
- **WHEN** a program runs `Json.loads(5)`
- **THEN** a `TypeError` is raised reading `#loads expects a str, a bytes or a bytearray, got an int`

### Requirement: Json mirrors every name of json
`Json` SHALL answer `dumps`, `dump`, `loads`, `load` and the attributes
`JSONDecodeError`, `JSONEncoder` and `JSONDecoder`, every name of
`json.__all__`.

#### Scenario: dump writes to a file
- **WHEN** a program runs `f = Io.StringIO()`, `Json.dump({"a": 1}, f)` and `f.getvalue().print()`
- **THEN** it prints `{"a": 1}`, each piece of text sent to `f` as `write`

#### Scenario: load reads a file
- **WHEN** a program runs `Json.load(Io.StringIO("[1, 2]")).print()`
- **THEN** it prints `1 2`

### Requirement: A program's encoder and decoder are used through cls
`dumps`, `dump`, `loads` and `load` SHALL take `cls` and `**kw`, build
`cls(**options)` with the options as POOP values, and send it `encode`,
`iterencode` or `decode`, as Python does.

#### Scenario: An encoder that answers default
- **WHEN** a program subclasses `Json.JSONEncoder` with a `default` that answers `o.cents` for its `Money` and runs `Json.dumps({"price": Money(250)}, cls=Encoder).print()`
- **THEN** it prints `{"price": 250}`

#### Scenario: A decoder subclass
- **WHEN** a program subclasses `Json.JSONDecoder` with a `decode` that answers `("tagged", super().decode(s))` and runs `Json.loads("[1]", cls=Tagged).print()`
- **THEN** it prints `tagged [1]`

#### Scenario: An unknown option
- **WHEN** a program runs `Json.dumps(1, loud=True)`
- **THEN** a `TypeError` is raised reading `JSONEncoder.__init__() got an unexpected keyword argument 'loud'`
