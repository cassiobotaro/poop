# http-type Specification

## Purpose

`HTTPStatus` and `HTTPMethod`, the two enums of Python's `http` package
injected under their own names: their members, which are CPython's, and the
attributes each member answers.

## Requirements

### Requirement: HTTPStatus and HTTPMethod are reachable
`HTTPStatus` and `HTTPMethod` SHALL be in scope in every program with no
import, SHALL answer their own names to `name()`, and SHALL NOT be bindable by
a program.

#### Scenario: Their names
- **WHEN** a program runs `HTTPStatus.name().print()`
- **THEN** it prints `HTTPStatus`

#### Scenario: Shadowing one
- **WHEN** a program contains `HTTPStatus = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: The members are CPython's
`HTTPStatus` SHALL be an `IntEnum` and `HTTPMethod` a `StrEnum` holding every
member, value and alias of CPython's enums of the same names.

#### Scenario: A status is an int
- **WHEN** a program runs `(HTTPStatus.OK == 200).print()`
- **THEN** it prints `True`

#### Scenario: Looking a status up by value
- **WHEN** a program runs `HTTPStatus(404).name.print()`
- **THEN** it prints `NOT_FOUND`

#### Scenario: An alias
- **WHEN** a program runs `HTTPStatus.REQUEST_URI_TOO_LONG.name.print()`
- **THEN** it prints `URI_TOO_LONG`

#### Scenario: A value no member holds
- **WHEN** a program runs `HTTPStatus(999)`
- **THEN** a `ValueError` is raised reading `999 is not a valid HTTPStatus`

#### Scenario: A method is a str
- **WHEN** a program runs `HTTPMethod.PATCH.lower().print()`
- **THEN** it prints `patch`

### Requirement: Python's attributes are attributes
A status SHALL answer `phrase`, `description`, `is_informational`,
`is_success`, `is_redirection`, `is_client_error` and `is_server_error`, and a
method `description`, as read-only attributes answering what CPython's member
answers.

#### Scenario: A phrase
- **WHEN** a program runs `HTTPStatus.NOT_FOUND.phrase.print()`
- **THEN** it prints `Not Found`

#### Scenario: A class of status
- **WHEN** a program runs `HTTPStatus.IM_A_TEAPOT.is_client_error.print()`
- **THEN** it prints `True`

#### Scenario: A method's description
- **WHEN** a program runs `HTTPMethod.GET.description.print()`
- **THEN** it prints `Retrieve the target.`
