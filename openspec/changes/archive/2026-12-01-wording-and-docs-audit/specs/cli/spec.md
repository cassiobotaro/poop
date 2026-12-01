# Spec Delta

## ADDED Requirements

### Requirement: A program given twice is a usage error
The command SHALL refuse `-c` together with a file argument, `-` included, as
a usage error, and SHALL run neither program.

#### Scenario: -c with a file
- **WHEN** `poop -c '"inline".print()' prog.py` is run and `prog.py` prints `file`
- **THEN** the command exits with code 2, standard error holds `-c and a file cannot be combined`, and neither `inline` nor `file` is printed

#### Scenario: -c with standard input
- **WHEN** `poop -c '"inline".print()' -` is run
- **THEN** the command exits with code 2 and standard error holds `-c and a file cannot be combined`
