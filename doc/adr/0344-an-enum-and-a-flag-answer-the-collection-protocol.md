# 344. An enum and a flag answer the collection protocol

Date: 2026-12-27

## Status

Accepted

Amends [103. Enum is injected as the six names a program imports from it](0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md)

Amends [341. What Python walks is walked in POOP too](0341-what-python-walks-is-walked-in-poop-too.md)

## Context

Python walks an enum class and a flag value: `[c.name for c in Color]`, `sorted(Color, key=…)`, `any(… for p in flags)`. ADR 103 gave them `do`, `list`, `len` and `iter` alone, and ADR 341 kept the short list, because a member may have the name of any other message. `Color.map(…)` was refused, and the program had to write `list(Color).map(…)`.

A member's name does not stand in the way. An attribute a program's class body writes as a plain value is read before a class-side message (ADR 277), so in an enum with a member `find`, `Color.find` is the member and every other message is still answered, as `Color.len` already was. No enum of the mirrored modules has a member under one of these names.

The project owner chose to answer the whole protocol.

## Decision

- An enum class answers, over its canonical members in the order they are defined, `map`, `filter`, `filter_false`, `find`, `reduce`, `sum`, `min`, `max`, `sorted`, `all`, `any`, `enumerate` and `zip`, and `reversed`, which Python's class has too.
- A flag value answers the same but `reversed`, which Python's has not, and `iter`, over the members it combines.
- A member under one of these names stands in front of the message, on the class.

## Consequences

- An enum of a mirrored module, such as `HTTPStatus`, answers them too: `HTTPStatus.filter(lambda s: s.is_success)`.
- In a `Flag` with a member named as one of these messages, the member is read off the class, `Perm.map`, and not off another member.
