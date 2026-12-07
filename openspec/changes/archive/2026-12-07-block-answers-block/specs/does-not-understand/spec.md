# Spec Delta

## MODIFIED Requirements

### Requirement: Smalltalk's block and exception selectors are mapped
A refusal of `value`, `valueValue`, `onDo` or `ensure` SHALL name the POOP
spelling that answers it when the receiver is a block, and no other receiver
SHALL be answered with it. A refusal of `signal` or `messageText` SHALL name
the POOP message that answers it, when the receiver answers that message.

#### Scenario: A block asked for its value
- **WHEN** a program sends `value()` to `(lambda: 1)`
- **THEN** an `AttributeError` is raised reading `block does not understand #value — Smalltalk's #value is block(…) here`

#### Scenario: A value asked of what is no block
- **WHEN** a program sends `value()` to `(3)`
- **THEN** an `AttributeError` is raised reading `int does not understand #value — try :methods to list its messages`

#### Scenario: A handler
- **WHEN** a program sends `onDo(ValueError, lambda e: e)` to `(lambda: 1)`
- **THEN** an `AttributeError` is raised reading `block does not understand #onDo — Smalltalk's #onDo is Try(block).except_(ExcType, lambda e: …).run() here`

#### Scenario: An exception signalled
- **WHEN** a program sends `signal('boom')` to `ValueError`
- **THEN** an `AttributeError` is raised reading `ValueError does not understand #signal — Smalltalk's #signal is #raise_ here`

#### Scenario: A caught error asked for its text
- **WHEN** a handler sends `messageText()` to the `ValueError` it caught
- **THEN** an `AttributeError` is raised reading `ValueError does not understand #messageText — Smalltalk's #messageText is #message here`

