# 299. An f-string formats each field before it evaluates the next

Date: 2026-12-24

## Status

Accepted

Amends [263. An f-string is a template sent `format`, and unary minus and plus are messages](0263-an-f-string-is-a-template-sent-format-and-unary-minus-and-plus-are-messages.md)

## Context

ADR 263 rewrites an f-string into one template sent `format`, with every field's value as an argument. Python evaluates every argument before it calls, so `f"{xs} -> {xs.pop()}"` printed the list as the `pop` had left it. Python's f-string formats a field and then evaluates the next, and prints it whole.

## Decision

Each field gets a template of its own, and the texts are added: `f"{a} and {b}."` runs as `"{} and ".format(a) + "{}.".format(b)`. A spec that holds fields is a text built the same way, after the value it formats: `f"{x:>{w}}"` runs as `"{:{}}".format(x, ">{}".format(w))`.

## Consequences

- An f-string whose fields change what an earlier one shows prints what Python prints.
- An f-string of one field, with no field in its spec, is the single send it was.
