# 286. Webbrowser is an injected class mirroring the webbrowser module

Date: 2026-12-09

## Status

Accepted

## Context

A program that serves a page with `Http.server`, or writes a report as HTML, shows it by handing its URL to the user's browser. Python's `webbrowser` finds the browser and hands the URL over. `import webbrowser` is refused (ADR 9).

The project owner asked for the standard library modules that fit POOP and were still left out, `webbrowser` among them, under the rules set for `Math` (ADR 94). `webbrowser.__all__` holds six names:

- `open(url, new=0, autoraise=True)`, `open_new(url)` and `open_new_tab(url)` hand the URL to the first browser that takes it and answer whether one did.
- `get(using=None)` answers a controller, an instance of a subclass of `BaseBrowser`, for the browser named, or the default one, and raises `Error` when none is found. A controller answers `open`, `open_new` and `open_new_tab`, and holds its `name`.
- `register(name, klass, instance=None, *, preferred=False)` records a browser under a name, built from `klass` when it is first asked for, or the `instance` given.
- `Error` is the exception `get` raises.

A POOP program cannot subclass `BaseBrowser` with a class Python would run: the controller's methods are called by `webbrowser` itself, as a `Cmd`'s are by `cmd` (ADR 280), and `register` builds `klass` with no arguments.

## Decision

`Webbrowser` is injected into every program beside the other injected classes. It has no instances. It is built as `Netrc` is (ADR 265): the module's functions are messages of the class and `Error` is a mirror, an attribute of the class.

- `open`, `open_new` and `open_new_tab` answer a `bool`.
- `get(using=None)` answers a `BaseBrowser`, a POOP type that wraps Python's controller and answers `open`, `open_new`, `open_new_tab` and `name`. It has no constructor.
- `register(name, klass, instance=None, *, preferred=False)` takes a `BaseBrowser` `get` answered as its `instance`, and `klass` must be none. A program can give a browser a second name, or make it the preferred one; it cannot add a browser Python does not know. A program that needs one runs it with `Subprocess`.

A URL is handed to the browser with no sandbox, as `Subprocess` runs a program (ADR 277): POOP does not check where it points. A value of the wrong kind is refused in POOP's words, naming the message (ADR 38). `Error` keeps `webbrowser`'s sentence, `could not locate runnable browser`.

## Consequences

- `import webbrowser` is answered with `import is forbidden — webbrowser is already in scope as Webbrowser, as in Webbrowser.open("https://python.org")`. The general sentence lists `Webbrowser`.
- A program's own class named `Webbrowser` is refused as a shadow of an injected name.
- The wording sweep sends no message to `Webbrowser` or a `BaseBrowser`, which would open the user's browser; `tests/test_types/test_webbrowser.py` drives both through a browser that opens nothing, and holds `Webbrowser` to `webbrowser.__all__`.
