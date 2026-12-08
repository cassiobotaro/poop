# Proposal

## Why

ADR 171 mirrored `urllib.parse` and left `urllib`'s network modules out. The
project owner chose network access without a restriction, as in Python and as
`Path` reaches the disk (ADR 111). A POOP program can then fetch a URL, send a
request, read a response's status and headers, catch an HTTP error, and read a
`robots.txt`.

## What Changes

- **`Urllib.request`, `Urllib.error` and `Urllib.robotparser`** become
  attributes of `Urllib`, each a class with no instances.
- **`Urllib.request`** answers `urlopen`, `Request`, `urlretrieve`,
  `urlcleanup`, `pathname2url`, `url2pathname` and `getproxies`. The opener
  machinery (`build_opener`, `install_opener`, `OpenerDirector`, the
  handlers, the password managers) is left out.
- **Responses** (`HTTPResponse`, `addinfourl`) read `bytes`, walk their lines
  as a collection, are context managers for `With`, and keep Python's
  attributes (`status`, `reason`, `headers`, `url`, ...). Headers are an
  `HTTPMessage`.
- **`Urllib.error`**: `URLError` (under `OSError`), `HTTPError` and
  `ContentTooShortError` (under `URLError`), mirrored with CPython's
  sentences. An `HTTPError` is also a response.
- **`module_mirror` takes a namespace**, and a handler's `Error` forwards the
  names it adds, so `e.code` and `e.read()` work on a caught `HTTPError`.
- **`Urllib.robotparser.RobotFileParser`** with every method of Python's.
- **New ADR 172.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `urllib-request-type`: `Urllib.request`, `Urllib.error`,
  `Urllib.robotparser`, their responses, requests, errors and parser.

### Modified Capabilities
None at the spec level: `no-import-validator` already names `Urllib`.

## Impact

- Code: `poop/types/urllib_request.py`, `poop/types/http_message.py`,
  `poop/types/urllib_.py`, `poop/types/exceptions.py`, `poop/types/error.py`.
- Tests: `tests/test_types/test_urllib_request.py`, `tests/_support.py`,
  `test_no_python_wording.py`, `test_python_attributes.py`,
  `test_iterator_protocol.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0172-*.md`.

## Out of scope

- **The opener machinery**, which a program uses by subclassing handlers.
- **`ssl` contexts**: `urlopen`'s `context` takes none only.
- **`http.client`, `http.cookies`, `http.server`**: their own change.
