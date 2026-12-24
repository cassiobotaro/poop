"""`template % values`, printf-style formatting, shared by `str`, `bytes` and
`bytearray` (`doc/adr/0262-printf-style-formatting-and-format-fields-run-as-in-python.md`)."""

from poop.types._raised import reraise_programs_own
lazy from poop.types import mirrors
lazy from poop.types._lookup import Lookup, is_lookup
lazy from poop.types._template_field import as_field, as_fields


def printf[T: (str, bytes, bytearray)](template: T, values: object) -> T:
    """`template % values` with the values handed over as Python's own.

    A `tuple` fills the fields in order and a mapping fills `%(name)s`, as in
    Python. CPython's refusals pass as their mirrors, with `format string`
    called a template, as `Str.format` calls it (ADR 22). A missing name is
    reworded whole: CPython reports it as a bare repr with nothing to say a
    lookup failed, the shape `_at.py` closes for a missing dict key.
    """
    # A `%(name)s` asks the mapping for each name as it meets it (ADR 301); a
    # template with none takes the value itself.
    opening = "%(" if isinstance(template, str) else b"%("
    named = opening in template and is_lookup(values)  # ty: ignore[unsupported-operator] — `opening` is the template's own kind
    try:
        return template % (Lookup(values, as_field) if named else as_fields(values))
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(
            f"the template asks for {exc.args[0]!r}, which the mapping does not hold"
        ) from None
    except (TypeError, ValueError) as exc:
        reraise_programs_own(exc)
        text = str(exc)
        worded = text.replace("format string", "template").replace(
            "string formatting", "formatting the template"
        )
        if worded == text:
            raise
        mirror = mirrors.TypeError if isinstance(exc, TypeError) else mirrors.ValueError
        raise mirror(worded) from None
