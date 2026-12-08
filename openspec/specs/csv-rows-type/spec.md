# csv-rows-type Specification

## Purpose

The reader and writer `Csv` answers, and `Csv.DictReader` and `Csv.DictWriter`.

## Requirements

### Requirement: A reader reads any collection of str lines
`Csv.reader` SHALL read any POOP collection of `str` lines and SHALL answer
an iterator of `list`s of `str` that answers every collection message, with
`line_num` and `dialect` as read-only attributes.

#### Scenario: Reading quoted fields
- **WHEN** a program runs `list(Csv.reader(["a,b", '"c,d",e'])).repr().print()`
- **THEN** it prints `[['a', 'b'], ['c,d', 'e']]`

#### Scenario: Counting lines
- **WHEN** a program reads two rows of `r = Csv.reader(["a", "b", "c"])` and runs `r.line_num.print()`
- **THEN** it prints `2`

#### Scenario: A bytes line
- **WHEN** a program runs `Csv.reader([b"a"]).next()`
- **THEN** a `TypeError` is raised with `#reader reads lines of str, got a bytes — open the file in text mode`

#### Scenario: Malformed data
- **WHEN** a program runs `Csv.reader(['a,"b'], strict=True).next()`
- **THEN** a `Csv.Error` is raised with `unexpected end of data`

### Requirement: A writer writes to anything that answers write
`Csv.writer` SHALL write to any object that answers `write`, sending it each
line as a `str`. `writerow` SHALL answer what `write` answered, and
`writerows` SHALL answer `None`.

#### Scenario: Writing a row
- **WHEN** a program writes `["a", 1, None]` with `Csv.writer(out)` to an object whose `write` collects its argument
- **THEN** the object receives `'a,1,\r\n'`

#### Scenario: A target without write
- **WHEN** a program runs `Csv.writer(5)`
- **THEN** a `TypeError` is raised with `#writer writes to an object that answers write, got an int`

#### Scenario: A str row
- **WHEN** a program runs `Csv.writer(out).writerow("ab")`
- **THEN** a `TypeError` is raised with `#writerow expects a row of fields, got a str`

### Requirement: DictReader and DictWriter key rows by field name
`Csv.DictReader` SHALL answer an iterator of `dict`s keyed by the header or
`fieldnames`, and `Csv.DictWriter` SHALL write `dict`s, with Python's
parameters. `fieldnames`, `restkey`, `restval` and `extrasaction` SHALL be
assignable attributes.

#### Scenario: Reading dicts
- **WHEN** a program runs `list(Csv.DictReader(["name,age", "Ana,3"])).repr().print()`
- **THEN** it prints `[{'name': 'Ana', 'age': '3'}]`

#### Scenario: An extra field
- **WHEN** a program runs `Csv.DictWriter(out, ["a"]).writerow({"b": 1})`
- **THEN** a `ValueError` is raised with `dict contains fields not in fieldnames: 'b'`
