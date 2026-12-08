# colorsys-type Specification

## Purpose

`Colorsys`, the injected class that mirrors Python's `colorsys` module: its
conversions as class-side messages, what they answer and what they refuse.

## Requirements

### Requirement: Colorsys is reachable and has no instances
`Colorsys` SHALL be in scope in every program with no import, SHALL answer
`Colorsys` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Colorsys.name().print()`
- **THEN** it prints `Colorsys`

#### Scenario: Instantiating it
- **WHEN** a program runs `Colorsys()`
- **THEN** a `TypeError` is raised reading `Colorsys has no instances — send its functions to the class, as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Colorsys = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every colorsys function is a message of Colorsys
`Colorsys` SHALL answer every name in Python 3.15's `colorsys.__all__` as a
message under the same name and parameters, taking three real numbers and
answering what `colorsys` answers as a POOP `tuple`.

#### Scenario: RGB to HSV
- **WHEN** a program runs `Colorsys.rgb_to_hsv(1.0, 0.5, 0.0).repr().print()`
- **THEN** it prints `(0.08333333333333333, 1.0, 1.0)`

#### Scenario: An int stays an int
- **WHEN** a program runs `Colorsys.rgb_to_hsv(1, 0, 0).repr().print()`
- **THEN** it prints `(0.0, 1.0, 1)`

#### Scenario: HLS to RGB
- **WHEN** a program runs `Colorsys.hls_to_rgb(0, 0.5, 1).repr().print()`
- **THEN** it prints `(1.0, 0.0, 0.0)`

#### Scenario: YIQ to RGB
- **WHEN** a program runs `Colorsys.yiq_to_rgb(1, 0, 0).repr().print()`
- **THEN** it prints `(1.0, 1.0, 1.0)`

### Requirement: A wrong kind is refused
A coordinate that is not a real number SHALL be refused as a `TypeError` in
POOP's words, naming the message.

#### Scenario: A str coordinate
- **WHEN** a program runs `Colorsys.rgb_to_hsv("1", 0, 0)`
- **THEN** a `TypeError` is raised reading `#rgb_to_hsv expects a real number, got a str`
