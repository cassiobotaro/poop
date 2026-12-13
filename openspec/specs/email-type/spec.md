# email-type Specification

## Purpose

`Email`, the injected class that mirrors Python's `email` package: its
functions, its submodules as attributes, the message, policy and parser
types they answer, and what each refuses.

## Requirements

### Requirement: Email is reachable and has no instances
`Email` SHALL be in scope in every program with no import, SHALL answer
`Email` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Email.name().print()`
- **THEN** it prints `Email`

#### Scenario: Instantiating it
- **WHEN** a program runs `Email()`
- **THEN** a `TypeError` is raised reading `Email has no instances — send its functions to the class, as in Email.message_from_string(text)`

### Requirement: The package's names are reachable from Email
`Email` SHALL answer `email`'s `message_from_*` functions as messages and
SHALL hold `message`, `parser`, `policy`, `utils` and `errors` as
attributes, each holding Python's names but those left out by ADR 191.

#### Scenario: Parsing a message
- **WHEN** a program runs `Email.message_from_string("Subject: Oi\n\nx").at("Subject").print()`
- **THEN** it prints `Oi`

#### Scenario: A util
- **WHEN** a program runs `Email.utils.formataddr(("Ana", "ana@example.com")).print()`
- **THEN** it prints `Ana <ana@example.com>`

#### Scenario: A policy's setting
- **WHEN** a program runs `Email.policy.SMTP.linesep.repr().print()`
- **THEN** it prints `'\r\n'`

### Requirement: A message mirrors Python's EmailMessage
A message SHALL answer Python's methods, SHALL take its headers through
`at` and `at_put`, and SHALL refuse a header value with a line break.

#### Scenario: Building a message
- **WHEN** a program builds `m = Email.message.EmailMessage()`, runs `m.at_put("To", "bob@example.com")` and `m.set_content("x")`, then `m.get_content_type().print()`
- **THEN** it prints `text/plain`

#### Scenario: Header injection
- **WHEN** a program runs `Email.message.EmailMessage().at_put("Cc", "a@b\nBcc: c@d")`
- **THEN** a `ValueError` is raised reading `Header values may not contain linefeed or carriage return characters`

### Requirement: Email calls back with POOP values
A policy's `header_factory` and `message_factory`, and a program's content
manager given as `content_manager`, SHALL be called with POOP messages and
values, and what they answer SHALL be handed back to `email` as Python's.

#### Scenario: A content manager
- **WHEN** a program's content manager's `set_content(msg, obj)` runs `msg.add_header("X-Set", obj.upper())` and the program runs `m.set_content("hey", content_manager=manager)`
- **THEN** `m.get("X-Set")` answers `HEY`

#### Scenario: A message factory
- **WHEN** a program parses a message under `Email.policy.default.clone(message_factory=Email.message.EmailMessage)`
- **THEN** it answers an `EmailMessage`
