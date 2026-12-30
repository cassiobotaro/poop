## ADDED Requirements

### Requirement: A flag has a boundary
A call that builds a flag SHALL take `boundary`, one of `Enum.STRICT`,
`Enum.CONFORM`, `Enum.EJECT` and `Enum.KEEP`, and the flag SHALL treat the bits
no member names as Python's does.

#### Scenario: Extra bits dropped
- **WHEN** a program runs `Flag("F", "A B", boundary=Enum.CONFORM)(9).print()`
- **THEN** it prints `F.A`

#### Scenario: Extra bits ejected
- **WHEN** a program runs `(Flag("F", "A B", boundary=Enum.EJECT)(9) + 1).print()`
- **THEN** it prints `10`

### Requirement: The bits of a flag are answered as numbers
`Enum.show_flag_values` SHALL answer the powers of two that make a flag or an
`int`, as a `list`, and SHALL refuse a negative number with `ValueError`.

#### Scenario: The bits of an int
- **WHEN** a program runs `Enum.show_flag_values(13).print()`
- **THEN** it prints `1 4 8`
