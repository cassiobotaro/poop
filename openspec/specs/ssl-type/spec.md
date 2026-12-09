# ssl-type Specification

## Purpose

`Ssl`, the injected class that mirrors the part of Python's `ssl` module that builds a context, and the TLS clients and servers that take one.

## Requirements

### Requirement: Ssl is reachable and has no instances
`Ssl` SHALL be in scope in every program with no import, SHALL answer `Ssl`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Ssl.name().print()`
- **THEN** it prints `Ssl`

#### Scenario: Instantiating it
- **WHEN** a program runs `Ssl()`
- **THEN** a `TypeError` is raised reading `Ssl has no instances — send its functions to the class, as in Ssl.create_default_context()`

### Requirement: A context is built and configured as ssl does it
`Ssl.create_default_context` and `Ssl.SSLContext` SHALL answer an
`SSLContext` that answers the methods and attributes ADR 276 lists, as POOP
values.

#### Scenario: A default context
- **WHEN** a program runs `(Ssl.create_default_context().verify_mode == Ssl.CERT_REQUIRED).print()`
- **THEN** it prints `True`

#### Scenario: A private authority
- **WHEN** a program runs `Ssl.create_default_context(cafile="ca.pem").get_ca_certs().len().print()` with one certificate in `ca.pem`
- **THEN** it prints `1`

#### Scenario: A protocol left out
- **WHEN** a program runs `Ssl.SSLContext()`
- **THEN** a `TypeError` is raised whose sentence begins `#SSLContext's protocol is required`

### Requirement: A client context always verifies
A client context's `verify_mode` SHALL stay `CERT_REQUIRED` and its
`check_hostname` SHALL stay true. A server context MAY set `verify_mode`.

#### Scenario: Turning verification off
- **WHEN** a program runs `Ssl.create_default_context().verify_mode = Ssl.CERT_NONE`
- **THEN** a `ValueError` is raised whose sentence begins `a client context always verifies the server`

#### Scenario: A server asking for a client certificate
- **WHEN** a program runs `s = Ssl.SSLContext(Ssl.PROTOCOL_TLS_SERVER)` then `s.verify_mode = Ssl.CERT_OPTIONAL`
- **THEN** `(s.verify_mode == Ssl.CERT_OPTIONAL).print()` prints `True`

### Requirement: ssl's failures are its mirrors
A failure `ssl` raises SHALL be raised as its mirror under `Ssl`, with
`ssl`'s sentence.

#### Scenario: A file that holds no certificate
- **WHEN** a program runs `Ssl.create_default_context(cadata="junk")`
- **THEN** an `Ssl.SSLError` is raised whose sentence begins `no start line`

### Requirement: The TLS clients verify the server
`Poplib.POP3_SSL`, `Smtplib.SMTP_SSL`, `Imaplib.IMAP4_SSL`, `Ftplib.FTP_TLS`
and their `stls` and `starttls` SHALL take an `SSLContext` or none as
`context` (`ssl_context` for `Imaplib`), and none SHALL mean
`Ssl.create_default_context()`, so the server's certificate is verified.

#### Scenario: A server the system does not trust
- **WHEN** a program runs `Poplib.POP3_SSL("localhost", port)` against a server whose certificate a private authority signed
- **THEN** an `Ssl.SSLCertVerificationError` is raised whose sentence holds `certificate verify failed`

#### Scenario: A context trusting the authority
- **WHEN** a program runs `Poplib.POP3_SSL("localhost", port, context=Ssl.create_default_context(cafile="ca.pem"))` against the same server
- **THEN** `getwelcome()` answers the server's greeting

#### Scenario: A wrong kind of context
- **WHEN** a program runs `Poplib.POP3_SSL("h", context=1)`
- **THEN** a `TypeError` is raised whose sentence begins `#POP3_SSL's context must be an SSLContext or none, got an int`
