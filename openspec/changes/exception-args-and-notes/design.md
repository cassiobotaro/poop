# Design

The decision and its consequences are ADR 328
(`doc/adr/0328-an-exception-answers-args-and-add-note.md`). This file keeps what
is specific to the change.

## 1. One implementation, two receivers

`arguments_of`, `set_arguments` and `add_note` in `poop/types/exceptions.py`
take the exception. The root mirror's instance side and `Error` both call them.
`_PYTHON_ATTRIBUTES` points `args` and `add_note` at themselves, which
`refused_on_instance` already reads as "refused on the class alone".

## 2. Raw arguments inside POOP

A mirror's `args` now crosses to POOP values, so POOP's own code reads the raw
ones off `BaseException`'s descriptor. `_error_fields.filled` and `copied` did
not: handed a mirror, as when `getfloat` calls `get`, they failed.

## 3. Notes

`with_notes` adds them to a sentence. `describe` stays without them, since
`print` and `repr` use it. `describe_uncaught`, `Traceback` and `Logging` call
`with_notes`.
