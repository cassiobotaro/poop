# mailbox-type Specification

## Purpose

Mailbox, the injected class mirroring Python's mailbox module.

## Requirements

### Requirement: Mailbox is reachable and has no instances
`Mailbox` SHALL be in scope in every program with no import, SHALL answer
`Mailbox` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Mailbox.name().print()`
- **THEN** it prints `Mailbox`

#### Scenario: Instantiating it
- **WHEN** a program runs `Mailbox()`
- **THEN** a `TypeError` is raised reading `Mailbox has no instances — send its types to the class, as in Mailbox.mbox("inbox")`

### Requirement: A mailbox is read and written with Dict's spelling
`Mailbox.mbox`, `Mailbox.Maildir`, `Mailbox.MH` and `Mailbox.MMDF` SHALL open
the mailbox at a path, read and written with `at`, `at_put`, `includes`,
`keys` and `len`, and SHALL answer each message as its format's message type.

#### Scenario: A message Python wrote
- **WHEN** Python's `mailbox.mbox` adds a message with the subject `hi` to `inbox`, and a program runs `Mailbox.mbox("inbox").at(0).at("Subject").print()`
- **THEN** it prints `hi`

#### Scenario: A message's flags, written back
- **WHEN** a program reads `m = box.at(0)` from an mbox, runs `m.add_flag("R")` and `box.at_put(0, m)`, and then `box.at(0).get_flags().print()`
- **THEN** it prints `R`

#### Scenario: A Maildir's key
- **WHEN** a program runs `Mailbox.Maildir("mail").add("Subject: hi\n\nx\n").class_().name().print()`
- **THEN** it prints `str`

### Requirement: Refusals are POOP's
A missing key SHALL be a `KeyError` naming the mailbox, and an argument of the
wrong kind SHALL be refused as a `TypeError` naming the message.

#### Scenario: A missing key
- **WHEN** a program runs `box.at(9)` on an mbox holding one message
- **THEN** a `KeyError` is raised reading `mbox has no key 9`

#### Scenario: A str key on an mbox
- **WHEN** a program runs `box.at("a")` on an mbox
- **THEN** a `TypeError` is raised reading `#at's key must be an int, got a str`
