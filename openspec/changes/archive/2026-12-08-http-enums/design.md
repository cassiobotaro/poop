# Design

The decision, its alternatives and its consequences are ADR 170
(`doc/adr/0170-http-status-and-http-method-are-injected-under-their-own-names.md`).
This file keeps what is specific to the change.

## 1. The members are CPython's

`poop/types/http_.py` declares `_HTTPStatus(IntEnum)` and
`_HTTPMethod(StrEnum)` with no members and the attributes as properties, then
builds `HTTPStatus` and `HTTPMethod` by calling `EnumType` as a class
statement does, with one member per entry of CPython's `__members__`: an `Int`
or a `Str` of the native value. Aliases come out as aliases because their
values repeat.

## 2. Attributes

Each property finds CPython's member of the same value and answers its
attribute as a POOP value (`Str` or `Boolean`). They are read-only.

## 3. Namespace and import

`poop/transformers/http_.py` holds both names, added to `_BINDING_SOURCES`.
`no_import`'s table gains `http`; a submodule (`http.client`) is answered by
the same sentence, as for every mirrored package.
