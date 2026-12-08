## MODIFIED Requirements

### Requirement: A message a shared mixin defines names the receiver's builtin
A wrong-arity call to a message that a shared implementation defines, rather
than a builtin, SHALL name the receiver's builtin class in CPython's
sentence, never `object`, which does not answer the message.

#### Scenario: map on a list
- **WHEN** a program runs `[1].map(lambda x: x, 2)`
- **THEN** a `TypeError` is raised reading `list.map() takes from 1 to 2 positional arguments but 3 were given`

#### Scenario: has_next on an iterator
- **WHEN** a program runs `[1].iter().has_next(1)`
- **THEN** a `TypeError` is raised reading `list_iterator.has_next() takes 1 positional argument but 2 were given`

#### Scenario: len on a dict view
- **WHEN** a program runs `{"a": 1}.keys().len(1)`
- **THEN** a `TypeError` is raised reading `dict_keys.len() takes 1 positional argument but 2 were given`
