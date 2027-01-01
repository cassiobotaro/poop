# 364. Urllib.request holds openers a program extends

Date: 2026-12-31

## Status

Accepted

Amends [139. Urllib.request reaches the network as Python does](0139-urllib-request-reaches-the-network-as-python-does.md)

## Context

ADR 139 left the openers out. A program that needed a password, a cookie, a proxy of its own or a rule for redirections had no way to say so to `urlopen`. The ADR gave two reasons: Python programs subclass a handler and override hooks such as `http_error_302`, which it judged unfit for POOP's naming rules, and an installed opener replaces `urlopen` for the whole process.

ADR 317 has since settled how Python's own object sends a program's object what it overrides, and `Http.server` already dispatches on `do_GET`. The project owner asked for the openers.

## Decision

`Urllib.request` answers every name of `urllib.request.__all__`: `build_opener`, `install_opener`, `OpenerDirector`, the handlers and the password managers.

- Python's opener and handlers do the work. A program extends a handler and writes `http_request`, `http_open`, `http_response`, `http_error_404` or `foo_open`, for any scheme, and Python's opener finds it by its name.
- A handler with an `__init__` of its own sends no `super()`, as in Python, where `BaseHandler` has none.
- A handler is sent the `Request`, the response and the `HTTPMessage` that `Urllib.request` already answers. It may answer an object of the program's, with the messages Python asks a response for.
- `build_opener` takes handlers and classes of handlers. What extends none of them is refused, where Python takes anything with an `add_parent`.
- `install_opener(None)` goes back to Python's own opener.
- `HTTPHandler.do_open` takes a class of `Http.client`'s connections, or one that extends it.

Left out are `rx`, `get_algorithm_impls`, `get_entity_digest`, `connect_ftp` and `FileHandler.names`. Each hands out part of Python's machinery: an expression, digest functions, a connection of `ftplib`'s, a cache.

## Consequences

A program can log in, keep cookies (ADR 365), choose a proxy and follow a redirection by its own rule.

An installed opener changes `urlopen` for the whole program, `Urllib.robotparser` included, as in Python.

A name a later Python adds fails `tests/test_types/test_urllib_openers.py` until POOP answers it or lists it as left out.
