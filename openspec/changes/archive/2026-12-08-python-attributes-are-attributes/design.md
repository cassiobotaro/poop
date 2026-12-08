# Design

The decision is ADR 115 (`doc/adr/0115-a-python-attribute-is-an-attribute.md`).
This file keeps only what is specific to the change.

1. **A getter becomes a `@property`.** The machinery already handles one: a
   property is not wrapped in a `message` descriptor (`messages_in`),
   `get_attr` answers its getter as a block, and an assignment to a read-only
   one is reworded by `is_computed`. No transformer or validator changes.
2. **`TextWrapper`'s settings** are built by `_setting(name)`, a read/write
   property over the native wrapper, as `Decimal.Context`'s settings are.
   The setter guards the value as the constructor does: a text setting takes
   a `str`, `width` and `tabsize` an `int`, a flag any value read as a
   `Boolean`. `none` restores a text or flag default and clears `max_lines`;
   `width` and `tabsize` refuse it.
3. **The structural test** pairs each POOP type with a native instance and
   checks every public name both answer, minus `object`'s own messages: a
   non-callable native value must not be a message (`message`, function,
   `classmethod`, `staticmethod`), and a native method must be one. A class
   attribute such as `Template.delimiter` is a plain value and passes.
