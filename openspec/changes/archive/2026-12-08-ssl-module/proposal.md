# Proposal

## Why

The TLS clients POOP mirrors (`Urllib.request.urlopen`, `Http.client.HTTPSConnection`,
`Poplib.POP3_SSL`, `Smtplib.SMTP_SSL`, `Imaplib.IMAP4_SSL`, `Ftplib.FTP_TLS`,
`Xmlrpc.client.ServerProxy`) refuse any `context` but none, since POOP has no
`ssl`. A program cannot trust a private certificate authority, present a client
certificate or raise the TLS version, and `Http.server` has no `HTTPSServer`.
Reading Python 3.15's sources also shows that `poplib`, `smtplib`, `imaplib` and
`ftplib` verify nothing when given no context, though POOP's docs said they
used the system's certificates. The project owner asked for a minimal `ssl`,
with verification.

## What Changes

- **`Ssl` is injected into every program**, with no instances, holding
  `create_default_context`, `SSLContext`, its enums and constants, and `ssl`'s
  exceptions, as ADR 276 lists.
- **A client context always verifies**: its `verify_mode` stays
  `CERT_REQUIRED` and its `check_hostname` true. A server context may ask for
  a client certificate.
- **Every client takes an `SSLContext` or none**, and none means
  `Ssl.create_default_context()`, so the mail and file transfer clients now
  verify the server.
- **`Http.server` gains `HTTPSServer` and `ThreadingHTTPSServer`.**
- **`ssl`'s failures are raised as their mirrors** wherever they happen.
- **`import ssl` is told where ssl is**, and every other import's sentence
  lists `Ssl`.
- **New ADR 276**, amending ADRs 173 and 200.
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `ssl-type`: the injected `Ssl` class, its context, and the clients that take one.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Ssl`, and `import ssl` names `Ssl`.
- `http-package-type`: `HTTPSConnection` takes an `SSLContext`.
- `http-server-type`: `HTTPSServer` and `ThreadingHTTPSServer`.

## Impact

- Code: `poop/types/ssl_.py`, `poop/transformers/ssl_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`,
  `poop/types/_network.py`, `poop/types/urllib_request.py`,
  `poop/types/http_client.py`, `poop/types/http_server.py`,
  `poop/types/poplib_.py`, `poop/types/smtplib_.py`, `poop/types/imaplib_.py`,
  `poop/types/ftplib_.py`, `poop/types/xmlrpc_client.py`.
- Tests: `tests/test_types/test_ssl.py`, `tests/_servers.py`, `tests/_tls/`,
  and the context refusals in the client tests, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADR 276.

## Out of scope

- **Wrapping a socket**: `wrap_socket`, `wrap_bio`, `SSLSocket`, `SSLObject`,
  `MemoryBIO`. POOP has no raw sockets.
- **Turning verification off** on a client, and `_create_unverified_context`.
- **`Options`, `VerifyFlags`, sessions, `keylog_filename`, callbacks.**
