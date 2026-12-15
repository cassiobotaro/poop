# 215. A program registers its own codec

Date: 2026-12-12

## Status

Accepted

Amends [167. Codecs is an injected class mirroring part of the codecs module](0167-codecs-is-an-injected-class-mirroring-part-of-the-codecs-module.md)

Amends [214. Text is coded in every encoding Python has](0214-text-is-coded-in-every-encoding-python-has.md)

## Context

ADR 167 left `register` out of `Codecs`, since it added encodings past the four ADR 46 allowed, and left `CodecInfo` without a constructor. ADR 214 opened every encoding Python's registry holds, and left `register` for a later decision. A Python program builds a codec with `codecs.CodecInfo(encode, decode, name=...)`, adds a search function with `codecs.register`, and from then on `str.encode`, `bytes.decode`, `open` and `codecs.encode` find it by name. A POOP program could not.

POOP's one legitimate limit is introspection and the interpreter's internals. A codec a program writes is neither: it is two functions from text to bytes and back.

## Decision

`Codecs.CodecInfo(encode, decode, streamreader, streamwriter, incrementalencoder, incrementaldecoder, name)` builds a codec, with Python's arguments in Python's order.

- `encode` and `decode` are blocks. Each is handed the text or bytes, and the error handler only when the caller named one, as Python hands its codec functions, and answers a `(result, length consumed)` tuple. What goes in is a POOP value, and bytes handed as a `memoryview` arrive as `bytes`; what comes back crosses as the natives it holds, so CPython checks it as it checks a Python codec's answer.
- `incrementalencoder` and `incrementaldecoder` are blocks, or classes, called with the error handler, answering an object that answers `encode(input, final)` or `decode(input, final)`. `reset`, `getstate` and `setstate` are optional; when the object does not answer one, the coder does what Python's base class does. With them, `iterencode`, `iterdecode` and `Path.open(encoding=...)` take the program's codec.
- `streamreader` and `streamwriter` take a subclass of `codecs.StreamReader` or `StreamWriter`, which POOP does not mirror. Anything but `None` is refused: `#CodecInfo takes no stream reader or writer — Path.open reads and writes a file in any codec`.
- `name` is a `str` or `None`. `CodecInfo.name` answers `None` for a codec built without one, as Python's does.

`Codecs.register(search_function)` takes a block over an encoding's name, normalised as Python normalises it, that answers a `CodecInfo` or `None`. It is added to Python's process-wide registry, as Python's is, so every later lookup in the process finds the codec. `Codecs.unregister(search_function)` removes it, and does nothing for a block that was not registered, as Python's does. A search block that answers anything else is refused when the lookup runs: `a search block Codecs.register was handed must answer a CodecInfo or None, got an int`.

`str.encode`, `bytes.decode`, `bytearray.decode`, `Codecs.encode`, `Codecs.decode` and `CodecInfo`'s `encode` and `decode` hand a codec the error handler only when the program named one, as Python does. A failure raised inside a program's codec block reaches the program as it was raised. CPython's refusal of a codec that answered the wrong kind to `str.encode` advises `codecs.encode()`, a call, and is reworded: `'odd' encoder returned 'str' instead of 'bytes' — the Codecs message encode answers what the codec answers`.

## Consequences

- A POOP program writes, registers and uses a codec as a Python program does, and reads and writes a file in it through `Path`.
- A codec a program registers stays registered for the rest of the process unless it unregisters it, as in Python. Tests that register one unregister it.
- `Codec`, `IncrementalEncoder`, `IncrementalDecoder` and the stream classes are still not mirrored as classes to extend; a program's coder is any object that answers their messages.
- `register_error`, `lookup_error` and the `*_errors` functions are still left out by this decision.
