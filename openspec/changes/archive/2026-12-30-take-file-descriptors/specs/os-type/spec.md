## MODIFIED Requirements

### Requirement: Os.path is os.path
`Os.path` SHALL answer every name in `posixpath.__all__` but `commonprefix`,
`ALLOW_MISSING` and `ALL_BUT_LAST`, as `os.path` answers it. A path SHALL be a
`str`, a `bytes` or a `Path`, and a `bytes` path SHALL answer `bytes`. A
function that only asks the system about a file SHALL take its descriptor too.

#### Scenario: Joining
- **WHEN** a program runs `Os.path.join("a", "b.txt").print()`
- **THEN** it prints `a/b.txt`

#### Scenario: Splitting an extension
- **WHEN** a program runs `Os.path.splitext("a/b.tar.gz").repr().print()`
- **THEN** it prints `('a/b.tar', '.gz')`

#### Scenario: A bytes path
- **WHEN** a program runs `Os.path.join(b"a", b"b.txt").print()`
- **THEN** it prints `b'a/b.txt'`

#### Scenario: Two descriptors of one file
- **WHEN** `f` and `g` are `a.txt` opened twice and a program runs `Os.path.sameopenfile(f.fileno(), g.fileno()).print()`
- **THEN** it prints `True`
