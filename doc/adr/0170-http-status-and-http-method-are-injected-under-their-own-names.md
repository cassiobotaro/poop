# 170. HTTPStatus and HTTPMethod are injected under their own names

Date: 2026-12-08

## Status

Accepted

Amended by [173. Http is an injected class holding client and cookies](0173-http-is-an-injected-class-holding-client-and-cookies.md)

## Context

A POOP program that names an HTTP status or method writes the number or the text by hand, and `import http` is refused (ADR 9). The project owner asked for Python's `http` and `urllib` packages.

`http` holds two kinds of thing. Its package holds two enums, `HTTPStatus` and `HTTPMethod`, which compute nothing and reach nothing. Its submodules `http.client`, `http.server` and `http.cookies` open connections and serve requests, and would be POOP's first access to the network; that is its own decision.

ADR 103 settled the shape for a module a program uses by its classes: the names a Python program imports from it are injected under Python's spelling. A Python program writes `from http import HTTPStatus`, and reads `HTTPStatus.NOT_FOUND`, never `http.HTTPStatus`.

## Decision

`HTTPStatus` and `HTTPMethod` are injected into every program, under Python's spelling.

`HTTPStatus` is a POOP `IntEnum` and `HTTPMethod` a POOP `StrEnum` (ADR 103), so a member is an `int` or a `str` and answers every message of one, and the class answers every class-side message of an enum (`len`, `members`, `contains`, `at`). Their members are read off CPython's enums when POOP starts, with every name, value and alias, so a status a later Python adds is a member without a change to POOP.

What Python reads as an attribute is an attribute (ADR 115): a status's `phrase`, `description`, `is_informational`, `is_success`, `is_redirection`, `is_client_error` and `is_server_error`, and a method's `description`. Each answers what CPython's member of the same value answers, as a POOP value, and is read-only.

`import http`, and an import of any of its submodules, is answered with `import is forbidden — http is already in scope as HTTPStatus and HTTPMethod, as in HTTPStatus.NOT_FOUND`.

## Consequences

- A program can no longer bind `HTTPStatus` or `HTTPMethod` (`no_namespace_shadow`), including a class of its own with either name.
- `http.client`, `http.server` and `http.cookies` are not mirrored by this decision. A later ADR that mirrors any of them changes the sentence for `import http`.
- `tests/test_types/test_http.py` holds both enums to CPython's members: a member a later Python adds is checked there.
