# 334. Every mirror's object sends itself what a program overrides

Date: 2026-12-26

## Status

Accepted

Amends [111. Path is pathlib's Path and reaches the disk as Python does](0111-path-is-pathlib-s-path-and-reaches-the-disk-as-python-does.md)

Amends [135. Pprint is an injected class mirroring the pprint module](0135-pprint-is-an-injected-class-mirroring-the-pprint-module.md)

Amends [142. Logging is an injected class mirroring the logging module](0142-logging-is-an-injected-class-mirroring-the-logging-module.md)

Amends [145. Email is an injected class mirroring the email package](0145-email-is-an-injected-class-mirroring-the-email-package.md)

Amends [157. Configparser is an injected class mirroring the configparser module](0157-configparser-is-an-injected-class-mirroring-the-configparser-module.md)

Amends [175. Socketserver serves through a program's handler class](0175-socketserver-serves-through-a-program-s-handler-class.md)

Amends [176. Xmlrpc is an injected class holding client and server](0176-xmlrpc-is-an-injected-class-holding-client-and-server.md)

Amends [183. Mailbox is an injected class mirroring the mailbox module](0183-mailbox-is-an-injected-class-mirroring-the-mailbox-module.md)

Amends [196. Unittest runs a program's test cases](0196-unittest-runs-a-program-s-test-cases.md)

Amends [197. Cmd builds a line-oriented shell from a program's class](0197-cmd-builds-a-line-oriented-shell-from-a-program-s-class.md)

Amends [240. A server's hooks reach the program's overrides](0240-a-server-s-hooks-reach-the-program-s-overrides.md)

Amends [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

Amends [332. A session sends itself what a program's class overrides](0332-a-session-sends-itself-what-a-program-s-class-overrides.md)

Amended by [336. An override may be set on the object](0336-an-override-may-be-set-on-the-object.md)

## Context

Many classes of the standard library work by sending messages to themselves: `ZipFile.write` sends `open`, `ConfigParser.getint` sends `get`, `TextWrapper.fill` sends `wrap`, `scheduler.enter` sends `enterabs`. In Python a subclass that overrides one of these changes what the others do. A mirror holds a native object that does the work, and the native object sends its messages to itself, so a program's override was accepted and never ran.

ADR 317 gave five modules a native object that asks the program's, ADR 332 the network clients, and ADR 240 and ADR 316 the servers. Each named its classes, and a class nobody had named kept the fault without a word. We wrote a program for each class of the injected modules, in both languages, and about sixty classes still missed at least one message: archives, parsers of settings, mail and mailboxes, queues, locks, tests, paths, text wrapping, shells, and more.

## Decision

- Every mirror whose Python class sends itself a message a program can override asks the program's object for it, through `poop/types/_hooked.py`: the native object is of a class made for the program's, with one method for each message that class overrides. A mirror written in POOP sends itself the messages Python's class does.
- What the native object hands an override is a POOP value, and its answer goes back as Python's. An exception the override raises reaches the program as raised. `super()` reaches Python's method.
- Where Python's method answers another object of the receiver's class, as `Path.with_suffix`, `IPv4Network.subnets` and `ExitStack.pop_all` do, a program's class is kept.
- A message Python's class sends itself is one the mirror answers, so that an override can send it to `super()`. This brings in some that earlier ADRs left out: `Path.with_segments`; `PrettyPrinter.format`; `Cmd.completenames`, `complete_help`, `get_names` and `print_topics`; a policy's `header_source_parse`, `header_store_parse`, `header_fetch_parse`, `header_max_count`, `fold`, `fold_binary`, `handle_defect` and `register_defect`; a handler's `createLock`, `acquire` and `release`; a logger's `callHandlers`, `findCaller` and `makeRecord`; the `system_` methods of an XML-RPC server; `Repr.repr_str` and the rest of its `repr_` methods; `TestCase.id`, `shortDescription`, `countTestCases` and `failureException`.
- `tests/test_overrides_reach.py` holds this for every injected class, and for the ones a later change adds. It reads what each Python class sends itself from Python's own source, makes a subclass that overrides all of it, and checks that the native object asks for each. A class that cannot be made in a test, or that a mirror implements itself, is named there with the reason.

We considered overriding only on demand, module by module, as before. Each round of comparison found more classes, and nothing told a program that its override was dead.

What is still not asked:

- A message the mirror does not answer: `FTP.ntransfercmd`, `makepasv` and `open` on an `IMAP4` (ADR 332), `Calendar.itermonthdates`, `TarFile.makefile` and the rest of the extraction steps, `TestCase.run`.
- A native class a program names inside its class: `response_class`, `MessageClass`, `sslsocket_class`, `TarFile.tarinfo`.

## Consequences

- An override that never ran now does. A program that carries one, and worked without it, changes what it does.
- A class that overrides nothing builds Python's own class, as before, and pays nothing.
- A mailbox's `factory` may be a program's own message class, and is what `at` answers too.
- `With` on a lock, a condition or a semaphore takes and leaves it as Python's `with` does: a `Semaphore` leaves by `release`, and none enters by an overridden `acquire`.
- The verbose report of `Unittest.main` shows the first line of a test's docstring, as Python's does.
