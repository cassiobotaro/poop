# Design

The decision is ADR 191
(`doc/adr/0191-email-is-an-injected-class-mirroring-the-email-package.md`).

## 1. Submodules as classes

Each submodule is a `@final` class with no instances, named after the
module (`email.utils`), holding Python's names as class attributes or
static methods. `Email` holds them as attributes.

## 2. Messages wrap the native

`Message`, `MIMEPart(Message)` and `EmailMessage(MIMEPart)` hold a native
message; `Message._of` picks the POOP class from the native's class, so a
parser answers the type Python's would. Equality and hashing follow the
native.

## 3. Arguments and answers

`_native` turns a POOP argument into Python's (a message, a policy, a
`DateTime`, a collection, a scalar); `_poop` turns an answer back, a header
object into its text.

## 4. Policies

`Policy` holds a native policy; its eight settings are read-only properties.
`EmailPolicy` and `Compat32` are constructible, as in Python.

## 5. Failures

`email.errors`' exceptions become module mirrors; any defect becomes
`MessageDefect`; native `KeyError`, `IndexError`, `TypeError` and
`ValueError` become their mirrors with their sentences.
