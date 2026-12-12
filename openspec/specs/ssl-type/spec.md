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
values. `Ssl.SSLContext` SHALL take every `Ssl.PROTOCOL_` constant Python
has, and none, as Python does.

#### Scenario: A default context
- **WHEN** a program runs `(Ssl.create_default_context().verify_mode == Ssl.CERT_REQUIRED).print()`
- **THEN** it prints `True`

#### Scenario: A private authority
- **WHEN** a program runs `Ssl.create_default_context(cafile="ca.pem").get_ca_certs().len().print()` with one certificate in `ca.pem`
- **THEN** it prints `1`

#### Scenario: A protocol left out
- **WHEN** a program runs `Ssl.SSLContext().protocol.name.print()`
- **THEN** it prints `PROTOCOL_TLS`

### Requirement: A context is configured as Python's is
`check_hostname` and `verify_mode` SHALL be assigned as Python's are, so a
program MAY turn verification off; `minimum_version` and `maximum_version`
SHALL take every member of `Ssl.TLSVersion`, and `set_ciphers` any string
`ssl` accepts (ADR 303).

#### Scenario: Turning verification off
- **WHEN** a program runs `c = Ssl.create_default_context()`, then `c.check_hostname = False` and `c.verify_mode = Ssl.CERT_NONE`
- **THEN** `c.verify_mode.name.print()` prints `CERT_NONE`

#### Scenario: CERT_NONE while check_hostname is on
- **WHEN** a program runs `Ssl.create_default_context().verify_mode = Ssl.CERT_NONE`
- **THEN** a `ValueError` is raised reading `Cannot set verify_mode to CERT_NONE when check_hostname is enabled.`

#### Scenario: An old TLS version
- **WHEN** a program runs `c = Ssl.create_default_context()` then `c.minimum_version = Ssl.TLSVersion.TLSv1`
- **THEN** `c.minimum_version.name.print()` prints `TLSv1`

#### Scenario: A server asking for a client certificate
- **WHEN** a program runs `s = Ssl.SSLContext(Ssl.PROTOCOL_TLS_SERVER)` then `s.verify_mode = Ssl.CERT_OPTIONAL`
- **THEN** `(s.verify_mode == Ssl.CERT_OPTIONAL).print()` prints `True`

### Requirement: ssl's failures are its mirrors
A failure `ssl` raises SHALL be raised as its mirror under `Ssl`, with
`ssl`'s sentence.

#### Scenario: A file that holds no certificate
- **WHEN** a program runs `Ssl.create_default_context(cadata="junk")`
- **THEN** an `Ssl.SSLError` is raised whose sentence begins `no start line`

### Requirement: A TLS client given no context uses its module's default
`Poplib.POP3_SSL`, `Smtplib.SMTP_SSL`, `Imaplib.IMAP4_SSL`, `Ftplib.FTP_TLS`
and their `stls` and `starttls`, `Http.client.HTTPSConnection`,
`Urllib.request.urlopen` and `Xmlrpc.client.ServerProxy` SHALL take an
`SSLContext` or none as `context` (`ssl_context` for `Imaplib`), and none
SHALL mean the default their Python module uses (ADR 304): one that checks
no certificate for `poplib`, `smtplib`, `imaplib` and `ftplib`, and a
verifying one for `http.client`, `urllib` and `xmlrpc`.

#### Scenario: A mail client and a server the system does not trust
- **WHEN** a program runs `Poplib.POP3_SSL("localhost", port)` against a server whose certificate a private authority signed
- **THEN** `getwelcome()` answers the server's greeting

#### Scenario: An HTTPS client and a server the system does not trust
- **WHEN** a program runs `Http.client.HTTPSConnection("localhost", port).request("GET", "/")` against the same kind of server
- **THEN** an `Ssl.SSLCertVerificationError` is raised whose sentence holds `certificate verify failed`

#### Scenario: A verifying context
- **WHEN** a program runs `Poplib.POP3_SSL("localhost", port, context=Ssl.create_default_context())` against that server
- **THEN** an `Ssl.SSLCertVerificationError` is raised whose sentence holds `certificate verify failed`

#### Scenario: A context trusting the authority
- **WHEN** a program runs `Poplib.POP3_SSL("localhost", port, context=Ssl.create_default_context(cafile="ca.pem"))` against the same server
- **THEN** `getwelcome()` answers the server's greeting

#### Scenario: A wrong kind of context
- **WHEN** a program runs `Poplib.POP3_SSL("h", context=1)`
- **THEN** a `TypeError` is raised whose sentence begins `#POP3_SSL's context must be an SSLContext or none, got an int`
