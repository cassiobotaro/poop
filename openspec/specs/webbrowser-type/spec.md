# webbrowser-type Specification

## Purpose

Webbrowser, the injected class mirroring Python's webbrowser module, which hands a URL to the user's browser.

## Requirements

### Requirement: Webbrowser is reachable and has no instances
`Webbrowser` SHALL be in scope in every program with no import, SHALL answer
`Webbrowser` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Webbrowser()`
- **THEN** a `TypeError` is raised reading `Webbrowser has no instances — send its functions to the class, as in Webbrowser.open("https://python.org")`

### Requirement: A URL is handed to the browser
`open`, `open_new` and `open_new_tab` SHALL hand the URL to the browser as
Python's do and answer whether one took it, as a `bool`.

#### Scenario: A new tab
- **WHEN** a browser is available and a program runs `Webbrowser.open_new_tab("https://python.org").print()`
- **THEN** the browser is asked to open the URL in a new tab and the program prints `True`

### Requirement: get answers a browser or raises Error
`get` SHALL answer a `BaseBrowser` for the browser named or the default one,
and SHALL raise `Webbrowser.Error` when there is none.

#### Scenario: No such browser
- **WHEN** a program runs `Webbrowser.get("no-such-browser")`
- **THEN** a `Webbrowser.Error` is raised reading `could not locate runnable browser`

### Requirement: register takes a browser, not a class
`register` SHALL refuse a `klass` that is not none.

#### Scenario: A class
- **WHEN** a program runs `Webbrowser.register("x", 5)`
- **THEN** a `TypeError` is raised reading `#register's klass must be none — the browser to register is the instance, one #get answered`
