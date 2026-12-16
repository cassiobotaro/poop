# 193. Ssl is an injected class mirroring the verifying part of ssl

Date: 2026-12-08

## Status

Accepted

Amends [140. Http is an injected class holding client and cookies](0140-http-is-an-injected-class-holding-client-and-cookies.md)

Amends [146. Http.server serves requests through a program's handler class](0146-http-server-serves-requests-through-a-program-s-handler-class.md)

Amended by [220. An Ssl context is configured as Python's is](0220-an-ssl-context-is-configured-as-python-s-is.md)

Amended by [221. A TLS client given no context uses its module's default](0221-a-tls-client-given-no-context-uses-its-module-s-default.md)

## Context

A POOP program reaches TLS through `Urllib.request.urlopen`, `Http.client.HTTPSConnection`, `Poplib.POP3_SSL`, `Smtplib.SMTP_SSL`, `Imaplib.IMAP4_SSL`, `Ftplib.FTP_TLS` and `Xmlrpc.client.ServerProxy` (ADRs 139, 140, 171, 172, 173, 174 and 176). Each takes Python's `context` (`ssl_context` for `imaplib`), and each refused anything but none, since `import ssl` is refused (ADR 9) and POOP had no context to hand them. A program could not trust a private certificate authority, present a client certificate, or raise the minimum TLS version. `Http.server`'s `HTTPSServer` and `ThreadingHTTPSServer` were left out for the same reason (ADR 146). The project owner asked for a minimal `ssl`, with verification, to open these.

Python's `ssl` is large. Most of it wraps a socket a program opened itself (`wrap_socket`, `SSLSocket`, `SSLObject`, `MemoryBIO`), which POOP has no form for, or configures what a program reaching TLS through those clients rarely touches (`Options`, `VerifyFlags`, session tickets, `keylog_filename`). The part a client needs is a context: built by `create_default_context` or `SSLContext`, then told which authorities to trust and which certificate to present.

Python lets a program turn verification off: `verify_mode = CERT_NONE`, `check_hostname = False`, or `_create_unverified_context`. Reading Python 3.15's sources also shows that `poplib`, `smtplib`, `imaplib` and `ftplib`, given no context, fall back on `ssl._create_stdlib_context`, which is `_create_unverified_context`: they check no certificate at all. POOP's documentation said those clients were "verified with the system's certificates"; they were not. `http.client` and `urllib.request` do verify when given none.

`ssl` has no `__all__`. `SSLCertVerificationError` is both an `SSLError` and a `ValueError` in Python; a POOP mirror has one parent (ADR 140).

## Decision

`Ssl` is injected into every program beside the other mirrored modules. It has no instances, and `import ssl` is refused with a sentence naming `Ssl`.

`Ssl` holds:

- `create_default_context(purpose, *, cafile, capath, cadata)` and `get_default_verify_paths()`, `DER_cert_to_PEM_cert` and `PEM_cert_to_DER_cert` as messages;
- `SSLContext`, a POOP type named as Python's;
- the enums `Purpose`, `VerifyMode` and `TLSVersion`, and the constants `PROTOCOL_TLS_CLIENT`, `PROTOCOL_TLS_SERVER`, `CERT_NONE`, `CERT_OPTIONAL` and `CERT_REQUIRED`;
- `SSLError` and its subclasses `SSLZeroReturnError`, `SSLWantReadError`, `SSLWantWriteError`, `SSLSyscallError`, `SSLEOFError` and `SSLCertVerificationError`, with `CertificateError` naming the last, mirrored under `OSError` with their fields (`library`, `reason`, `verify_code`, `verify_message`) as attributes;
- `HAS_SNI`, `HAS_ALPN`, `HAS_TLSv1_3`, `OPENSSL_VERSION`, `OPENSSL_VERSION_NUMBER`, `OPENSSL_VERSION_INFO`, `PEM_HEADER` and `PEM_FOOTER`.

`TLSVersion` holds `MINIMUM_SUPPORTED`, `TLSv1_2`, `TLSv1_3` and `MAXIMUM_SUPPORTED`; the versions Python deprecates are not mirrored. A `Purpose` member's value is its short name (`serverAuth`), where Python's is an ASN.1 object. The two protocol constants are members of `SSLMethod`, Python's `_SSLMethod` under a public name, reached only through the constants.

`SSLContext(protocol)` takes one of the two protocol constants, and requires it, as Python 3.15 deprecates leaving it out. A context answers `load_verify_locations`, `load_cert_chain`, `load_default_certs`, `set_default_verify_paths`, `set_ciphers`, `set_alpn_protocols`, `get_ciphers`, `get_ca_certs` and `cert_store_stats`. `protocol`, `verify_mode`, `check_hostname`, `minimum_version`, `maximum_version` and `security_level` are attributes (ADR 114); `verify_mode`, `minimum_version` and `maximum_version` are assigned a member of their enum. A file is a `str` or a `Path`, `cadata` a `str` of PEM or a `bytes` of DER, and a `password` a `str` or a `bytes`, never a block.

A client context always verifies. `check_hostname` has no setter, and assigning a client context any `verify_mode` but `CERT_REQUIRED` is a `ValueError` that names `load_verify_locations`, which is how a program trusts a private authority. A server context may set `verify_mode`, to ask a client for its certificate. `_create_unverified_context` is not mirrored.

Every client that takes a context takes an `SSLContext` or none. None means `ssl.create_default_context()` for every one of them, so `Poplib`, `Smtplib`, `Imaplib` and `Ftplib` verify the server where Python's would not. Anything else is refused in POOP's words: `#POP3_SSL's context must be an SSLContext or none, got an int`.

`Http.server` gains `HTTPSServer` and `ThreadingHTTPSServer`, with Python's parameters: the server's certificate is `certfile`, with `keyfile`, `password` and `alpn_protocols`. Python's takes no context, and neither does POOP's.

A failure `ssl` raises, on a context or on the network, is raised as its mirror before any other `OSError` is: a handler catches `Ssl.SSLCertVerificationError`, as in Python. Its sentence is `ssl`'s own.

No `wrap_socket`, `wrap_bio`, `SSLSocket`, `SSLObject`, `MemoryBIO`, `SSLSession`, `Options`, `VerifyFlags`, `AlertDescription`, `SSLErrorNumber`, `RAND_*`, `get_server_certificate`, `cert_time_to_seconds`, `keylog_filename`, `sni_callback`, `set_servername_callback`, `load_dh_params` or `set_ecdh_curve`.

## Consequences

- A program trusts a private authority with `Ssl.create_default_context(cafile="ca.pem")` and hands it to any client, and serves HTTPS with `Http.server.HTTPSServer(address, Handler, certfile="cert.pem")`.
- `POP3_SSL`, `SMTP_SSL`, `IMAP4_SSL`, `FTP_TLS` and their `starttls` and `stls` now refuse a server whose certificate the system does not trust, where Python's accept it. A program talking to such a server loads its authority.
- A program cannot talk to a server it does not verify, which some test setups in Python do.
- `except ValueError` does not catch `SSLCertVerificationError`, which it does in Python.
- `Ssl` is one more injected name.
- A name a later Python adds to `ssl` is neither mirrored nor caught by a test, since `ssl` has no `__all__`; `tests/test_types/test_ssl.py` lists what is mirrored.
