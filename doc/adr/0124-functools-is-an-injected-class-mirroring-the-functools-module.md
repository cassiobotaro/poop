# 124. Functools is an injected class mirroring the functools module

Date: 2026-12-08

## Status

Accepted

Amended by [206. A refusal spells none, a file opened as text or bytes, and a list of strs](0206-a-refusal-spells-none-a-file-opened-as-text-or-bytes-and-a-list-of-strs.md)

Amended by [259. A decorator is any expression, as in Python](0259-a-decorator-is-any-expression-as-in-python.md)

Amended by [293. Register reads the class off an annotation](0293-register-reads-the-class-off-an-annotation.md)

Amended by [345. What Python prints of a callable or a counter is printed in POOP](0345-what-python-prints-of-a-callable-or-a-counter-is-printed-in-poop.md)

## Context

A POOP program cannot reach `functools`. `import functools` is refused (ADR 9). ADRs 94 to 123 mirror other modules and leave every other module to its own decision.

The project owner asked for `functools` under the rules set for those modules. A module's constants are attributes, as in Python. A POOP type answers a message only if Python's own type has the equivalent builtin or method. A data attribute in Python is an attribute in POOP (ADR 114).

The collection protocol already covers `reduce`: `xs.reduce(start, lambda a, b: …)` takes the start first and requires it. `functools.reduce(function, iterable, initial)` takes the function first and the start last, and may leave it out.

Most of `functools` is meant to be applied with `@`, and `no_decorator` admits `@property`, `@classmethod` and `@staticmethod` alone (ADR 18): a bare name is definition, a called or dotted one is a run-time operation. Every `functools` decorator is also a plain function in Python, and `cache(f)` is how `@cache` is defined. They fall into three groups:

- `cache`, `lru_cache` and `singledispatch` take a function and answer a callable. A call reaches them as well as `@` does: `fib = Functools.cache(lambda n: …)`.
- `cached_property`, `partialmethod`, `singledispatchmethod` and `total_ordering` work on a class body or a class. Written as a call, each needs class machinery that POOP refuses or does not offer: `cached_property` writes to an instance `__dict__` that POOP's values do not have (ADR 11), and `total_ordering` derives comparison dunders a program cannot define.
- `wraps`, `update_wrapper`, `WRAPPER_ASSIGNMENTS` and `WRAPPER_UPDATES` copy `__name__`, `__doc__` and the other dunders from one function to another. A block has none a program can read (ADRs 15 and 33).

The call form reaches the first group without changing ADR 18.

## Decision

`Functools` is injected into every program beside the other mirrored modules. It has no instances.

- `reduce(function, iterable, initial)` is a message with Python's parameters. Without `initial`, an empty collection is refused: `#reduce of an empty collection needs an initial value`.
- `partial` is an attribute holding a POOP class cloaked as `partial`, as in Python. `Functools.partial(block, 1)` answers a callable that goes wherever a block goes, with `func`, `args` and `keywords` as attributes. `Functools.Placeholder` is the singleton of a class `PlaceholderType`, printing `Placeholder`, and leaves a hole in a `partial`'s arguments as `functools.Placeholder` does.
- `cmp_to_key(block)` answers a block that wraps an element in a `KeyWrapper`, whose `obj` attribute is the element and which compares by the block's answer against 0.
- `cache(block)` and `lru_cache(block)` answer a `lru_cache_wrapper`: a callable that keeps its answers, with `cache_info()`, `cache_clear()` and `cache_parameters()`. `lru_cache(maxsize, typed)` answers a block that takes the block to cache, as Python's answers a decorator. `cache_info()` answers a `CacheInfo` whose `hits`, `misses`, `maxsize` and `currsize` are attributes.
- `singledispatch(block)` answers a `singledispatch` callable that runs the block registered for its first argument's class. `register(cls, block)` adds one and answers the block, `register(cls)` answers a block that takes it, `dispatch(cls)` answers the block a class gets, and `registry` is an attribute holding a `dict` of every registration. A bare `int`, `str` and the rest name the wrapper class, as in `is_instance` (ADR 51).
- `cached_property`, `partialmethod`, `singledispatchmethod`, `total_ordering`, `wraps`, `update_wrapper`, `WRAPPER_ASSIGNMENTS` and `WRAPPER_UPDATES` are not mirrored.
- The collections keep `reduce` as it is. `Functools.reduce` is the spelling for a fold without a start.

CPython names the cache's class `_lru_cache_wrapper` and the key's class `functools.KeyWrapper`. POOP drops the underscore, as `Itertools`' `grouper` does (ADR 105), because no class a program can hold answers a private name (ADR 15). None of `lru_cache_wrapper`, `singledispatch` and `KeyWrapper` can be built by the program.

Refusals follow ADR 38. A wrong kind is refused in POOP's words: `#cache expects a block, got an int`, `#lru_cache's maxsize must be an int, None or a block, got a str`, `#register expects a class, got an int`, `#cmp_to_key's block must answer an int, got a str`. A cached block's argument that cannot be hashed is refused as everywhere else: `list cannot be hashed — …`. `trailing Placeholders are not allowed` names nothing POOP forbids and is kept.

## Consequences

- `import functools` is answered with `import is forbidden — functools is already in scope as Functools, as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])`. The general sentence lists `Functools` among the injected names.
- A program's own class named `Functools` is refused as a shadow of an injected name.
- A name a later Python adds to `functools` fails `tests/test_types/test_functools.py` until `Functools` answers it or the test lists it as left out.
- A cached method is written as a cached block over its arguments, not as `@cache` on a `def`. A program that wants `@Functools.cache` needs a new decision that supersedes part of ADR 18.
- POOP has two spellings for a fold: `xs.reduce(start, block)` and `Functools.reduce(block, xs, start)`.
