# 332. A session sends itself what a program's class overrides

Date: 2026-12-26

## Status

Accepted

Amends [140. Http is an injected class holding client and cookies](0140-http-is-an-injected-class-holding-client-and-cookies.md)

Amends [171. Poplib is an injected class mirroring the poplib module](0171-poplib-is-an-injected-class-mirroring-the-poplib-module.md)

Amends [172. Smtplib is an injected class mirroring the smtplib module](0172-smtplib-is-an-injected-class-mirroring-the-smtplib-module.md)

Amends [173. Imaplib is an injected class mirroring the imaplib module](0173-imaplib-is-an-injected-class-mirroring-the-imaplib-module.md)

Amends [174. Ftplib is an injected class mirroring the ftplib module](0174-ftplib-is-an-injected-class-mirroring-the-ftplib-module.md)

Amends [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

Amended by [336. An override may be set on the object](0336-an-override-may-be-set-on-the-object.md)

Amended by [339. A class body and a record hold what Python lets them hold](0339-a-class-body-and-a-record-hold-what-python-lets-them-hold.md)

## Context

ADR 317 made the objects of five modules send a program's class the messages it overrides, and said nothing of the network clients. A session of `smtplib`, `ftplib`, `imaplib`, `poplib` or `http.client` is a class that works by sending messages to itself, and its mirror handed the work to a native object that sent them to itself too. A program's override was accepted and never ran:

- `sendmail` on an `SMTP`, written to send nothing in a rehearsal: `send_message` went past it, and the mail was sent. An `rcpt` that refuses an address was asked nothing.
- `voidcmd`, `getline` and `login` on an `FTP`, `send` and `logout` on an `IMAP4`, `close` on a `POP3`, `putheader` and `connect` on an `HTTPConnection`.
- `port` in the body of an `FTP`'s class, `default_port` in an `SMTP`'s or an `HTTPConnection`'s: the session connected to Python's own port.

The mirrors' attributes were read only, or missing, where Python lets a program assign them: `encoding` and `passiveserver` on an `FTP`, `local_hostname` and `timeout` on an `SMTP`.

A session's constructor differs from those of ADR 317: it connects, and may log in, before it ends, so an override can run, and send `super()` the same message, while the object is being built.

## Decision

- `SMTP`, `SMTP_SSL`, `FTP`, `FTP_TLS`, `IMAP4`, `IMAP4_SSL`, `IMAP4_stream`, `POP3`, `POP3_SSL`, `HTTPConnection` and `HTTPSConnection` send the program's object every message their class overrides, through `poop/types/_hooked.py`. `poop/types/_session.py` holds the native session before its constructor runs.
- What the native session hands an override is a POOP value, and a callback is a block, so an override may send both to `super()`.
- An exception an override raises reaches the program as it was raised. Where the native session reads one, as `FTP.cwd` reads the code off a refusal, it is given a native twin.
- What Python keeps as an attribute with a default on the class is a `Setting`: read and assigned on the session, read on the class, and written in the body of a program's class. An `SMTP` has `debuglevel`, `default_port`, `ehlo_msg` and `does_esmtp`, and `local_hostname` and `timeout` on the session alone; an `FTP` has `host`, `port`, `debugging`, `maxline`, `passiveserver` and `trust_server_pasv_ipv4_address`, and `encoding` and `timeout`; an `HTTPConnection` has `default_port` and `debuglevel`, and `timeout`; a `POP3` has `encoding`; an `IMAP4` has `debug`.

The messages that hand out a socket stay unmirrored (ADR 173, ADR 174), so an override of `ntransfercmd`, `makepasv` or `open` is still not one the session asks for.

## Consequences

- An override that never ran now does. A program that carries one, and worked without it, changes what it does.
- A class that overrides nothing and sets nothing builds Python's own class, as before.
- `Smtplib.SMTP.default_port` answers `25`, where it was refused.
