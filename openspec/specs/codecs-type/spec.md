# codecs-type Specification

## Purpose

`Codecs`, the injected class that mirrors part of Python's `codecs` module: what it answers and what it refuses.

## Requirements

### Requirement: Codecs is reachable and has no instances
`Codecs` SHALL be in scope in every program with no import, SHALL answer
`Codecs` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Codecs.name().print()`
- **THEN** it prints `Codecs`

#### Scenario: Instantiating it
- **WHEN** a program runs `Codecs()`
- **THEN** a `TypeError` is raised reading `Codecs has no instances — send its functions to the class, as in Codecs.encode("olá", "utf-8")`

### Requirement: Text is coded with every codec Python has
`Codecs` SHALL encode and decode with every codec in Python's registry,
whole or in pieces, and SHALL refuse an unknown one as Python does.

#### Scenario: Decoding in pieces
- **WHEN** a program runs `d = Codecs.getincrementaldecoder("utf-8")()`, `d.decode(b"\xc3").repr().print()` and `d.decode(b"\xa9").print()`
- **THEN** it prints `''` and then `é`

#### Scenario: A codec that is not a text encoding
- **WHEN** a program runs `Codecs.encode("a", "rot13").print()`
- **THEN** it prints `n`

#### Scenario: An unknown encoding
- **WHEN** a program runs `Codecs.encode("a", "nope")`
- **THEN** a `LookupError` is raised reading `unknown encoding: nope`

### Requirement: A program registers its own codec
`Codecs.CodecInfo` SHALL build a codec over a program's `encode` and `decode`
blocks, `Codecs.register` SHALL add a search block to Python's registry so
every later lookup finds the codec, and `Codecs.unregister` SHALL remove it.
A codec block SHALL be handed the error handler only when the caller named
one.

#### Scenario: Encoding with a registered codec
- **WHEN** a program registers `search`, a block answering `Codecs.CodecInfo(lambda text: (text.upper().encode(), text.len()), lambda data: (data.decode().lower(), data.len()), name="shout")` for `"shout"` and `None` otherwise, and runs `"abc".encode("shout").print()`
- **THEN** it prints `b'ABC'`

#### Scenario: After unregistering
- **WHEN** the same program runs `Codecs.unregister(search)` and then `"abc".encode("shout")`
- **THEN** a `LookupError` is raised reading `unknown encoding: shout`

#### Scenario: A search block that answers neither
- **WHEN** a program registers `lambda name: 5` and runs `"ab".encode("anything")`
- **THEN** a `TypeError` is raised reading `a search block Codecs.register was handed must answer a CodecInfo or None, got an int`

#### Scenario: A stream reader
- **WHEN** a program runs `Codecs.CodecInfo(lambda t: t, lambda d: d, 5)`
- **THEN** a `TypeError` is raised reading `#CodecInfo takes no stream reader or writer — Path.open reads and writes a file in any codec`

### Requirement: A program adds and reads error handlers
`Codecs.register_error` SHALL add a block to Python's error-handler registry,
handing it the caught `Unicode*` error and taking its `(replacement,
position)` answer; `Codecs.lookup_error` SHALL answer a handler as a block;
and the six `*_errors` functions SHALL answer what Python's do.

#### Scenario: Encoding with a program's handler
- **WHEN** a program runs `Codecs.register_error("mark", lambda e: ("<{}>".format(e.end), e.end))` and `"aé".encode("ascii", "mark").print()`
- **THEN** it prints `b'a<2>'`

#### Scenario: One of Python's handlers
- **WHEN** a program runs `Codecs.xmlcharrefreplace_errors(UnicodeEncodeError("ascii", "aé", 1, 2, "bad")).repr().print()`
- **THEN** it prints `('&#233;', 2)`

#### Scenario: Something that is no error
- **WHEN** a program runs `Codecs.replace_errors(5)`
- **THEN** a `TypeError` is raised reading `#replace_errors expects a UnicodeError, got an int`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int to encode
- **WHEN** a program runs `Codecs.encode(5)`
- **THEN** a `TypeError` is raised reading `#encode expects a str or bytes, got an int`
