## MODIFIED Requirements

### Requirement: Every glob function is a message of Glob
`Glob` SHALL answer every name in Python 3.15's `glob.__all__` as a message
under the same name and parameters, reading the disk as
`Path` does and answering what `glob` answers as a POOP value.

#### Scenario: Matching in the current directory
- **WHEN** the current directory holds `a.py` and `b.txt`, and a program runs `Glob.glob("*.py").repr().print()`
- **THEN** it prints `['a.py']`

#### Scenario: Matching recursively under a root
- **WHEN** `src/c.py` and `src/pkg/d.py` exist, and a program runs `Glob.glob("**/*.py", root_dir=Path("src"), recursive=True).sorted().repr().print()`
- **THEN** it prints `['c.py', 'pkg/d.py']`

#### Scenario: Iterating lazily
- **WHEN** the current directory holds `b.txt`, and a program runs `Glob.iglob("*.txt").next().print()`
- **THEN** it prints `b.txt`

#### Scenario: Escaping a name
- **WHEN** a program runs `Glob.escape("x[1].py").print()`
- **THEN** it prints `x[[]1].py`

#### Scenario: Translating to a regular expression
- **WHEN** a program runs `Re.match(Glob.translate("src/*.py"), "src/c.py").is_none().print()`
- **THEN** it prints `False`

#### Scenario: Under a directory's descriptor
- **WHEN** `src` holds `c.py` and a program runs `Glob.glob("*.py", dir_fd=Os.open("src", Os.O_RDONLY)).repr().print()`
- **THEN** it prints `['c.py']`
