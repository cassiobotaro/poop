# Design

The decision, its alternatives and its consequences are ADR 357.

`_module_message` and `_module_attribute` are class-side descriptors that only
`Enum` answers. `UNIQUE` is checked here, because `enum` compares a native name
with `member.name`, which is POOP's. The other two checks run in `enum`, over an
enum of the native values.
