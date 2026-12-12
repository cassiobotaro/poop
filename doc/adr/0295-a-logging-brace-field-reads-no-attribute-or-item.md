# 295. A Logging brace field reads no attribute or item

Date: 2026-12-12

## Status

Accepted

Amends [181. Logging is an injected class mirroring the logging module](0181-logging-is-an-injected-class-mirroring-the-logging-module.md)

## Context

`Logging.Formatter` takes the three styles of Python's `logging` (ADR 181). The `{` style formats each record with `str.format` over the record's fields, and `str.format` walks `.` and `[` at runtime. `Logging.Formatter("{msg.__init__.__globals__[logging]}", style="{")`, with a handler as the logged message, printed `<module 'logging' from '…'>`: a dunder read from inside a string literal, which `no_dunder_attribute` cannot see.

`Str.format` refuses the same spelling for the same reason (ADR 22), and `String.Formatter` refuses it in `get_field`. The `%` style reads `%(name)s` keys only, and the `$` style's `Template` refuses a dotted name, so neither reaches an attribute.

## Decision

A `{`-style template whose field names an attribute or an item is refused when the formatter is built, in `Logging.Formatter` and in `Logging.basicConfig(format=…, style="{")`, with `Str.format`'s sentence: `{msg.__class__} is forbidden — a format field reaching an attribute or an item bypasses obj.get_attr(...) / obj.at(...); send the message and format the answer`.

- The check is `Str.format`'s own, so a field nested in a format spec (`{message:{msg.__class__}}`) is refused too, and a dot in a spec (`{message:.5}`) is kept.
- A template `str.format` cannot read is left to `logging`'s own check, whose sentence names the fault in the template.

## Consequences

- A record's fields are still reached by name (`{levelname}`, `{message}`); what a field holds is formatted, never walked.
- The `%` and `$` styles are unchanged.
