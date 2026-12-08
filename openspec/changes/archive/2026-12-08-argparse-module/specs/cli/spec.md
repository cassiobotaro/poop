## REMOVED Requirements

### Requirement: A program given twice is a usage error
**Reason**: The word after `-c` is the program's first argument, as with `python3 -c`.
**Migration**: `poop -c code a` runs `code` with `a` as its argument; pass a file without `-c` to run it.

## ADDED Requirements

### Requirement: The words after the program are its arguments
The command SHALL hand the words after the program's file, `-` or `-c`
code to the program, where `Argparse`'s `parse_args()` reads them, and SHALL
name the program after its file, `-` or `-c`. `poop`'s own options SHALL be
read wherever they stand, and the words after `--` SHALL all be the
program's.

#### Scenario: A file's arguments
- **WHEN** `poop prog.py ana --times 2` is run and `prog.py` prints the words `parse_known_args` leaves over
- **THEN** it prints `ana --times 2`

#### Scenario: After a double dash
- **WHEN** `poop prog.py -- --version -c` is run with the same program
- **THEN** it prints `--version -c`

#### Scenario: -c with words
- **WHEN** `poop -c code a b` is run
- **THEN** the code runs with `a b` as its arguments

#### Scenario: A usage error
- **WHEN** a program's parser needs `name` and `poop prog.py` is run
- **THEN** the command exits with code 2 and standard error ends with `error: the following arguments are required: name`

#### Scenario: Help
- **WHEN** `poop prog.py -- --help` is run with a parser described as `Greets.`
- **THEN** the command exits with code 0 and standard output holds `Greets.`
