## ADDED Requirements

### Requirement: XMLPullParser is fed a document in parts
`ElementTree.XMLPullParser` SHALL take a document as `feed` is sent its parts,
and `read_events` SHALL answer the `(event, element)` tuples met since the last
were read. A malformed part SHALL fail in `read_events`.

#### Scenario: A document in two parts
- **WHEN** a program runs `p = ElementTree.XMLPullParser()`, `p.feed("<a><b/>")` and `p.read_events().do(lambda event, e: (event, e.tag).print())`
- **THEN** it prints `end b`

#### Scenario: A malformed part
- **WHEN** a program runs `p.feed("<a><b></a>")` and then `Try(lambda: list(p.read_events())).except_(ElementTree.ParseError, lambda e: e.message().print()).run()`
- **THEN** it prints `mismatched tag: line 1, column 8`

#### Scenario: Closing it twice
- **WHEN** a program sends `close` to a parser it has closed
- **THEN** an `AttributeError` is raised reading `#close was already sent to this XMLPullParser`

## MODIFIED Requirements

### Requirement: The module's names are reachable from ElementTree
`ElementTree` SHALL answer every name in Python 3.15's
`xml.etree.ElementTree.__all__` under the same name and parameters, except
`QName`, `XMLParser`, `TreeBuilder`, `C14NWriterTarget` and the `parser`
parameter, answering what the module answers as POOP values.

#### Scenario: Parsing text
- **WHEN** a program runs `ElementTree.fromstring('<a><b id="1">x</b></a>').find("b").get("id").print()`
- **THEN** it prints `1`

#### Scenario: Serializing
- **WHEN** a program runs `ElementTree.tostring(ElementTree.Element("a", k="v"), encoding="unicode").print()`
- **THEN** it prints `<a k="v" />`

#### Scenario: Reading a file
- **WHEN** `inv.xml` holds `<inv><item>pen</item></inv>`, and a program runs `ElementTree.parse(Path("inv.xml")).findtext("item").print()`
- **THEN** it prints `pen`

#### Scenario: A malformed document
- **WHEN** a program runs `Try(lambda: ElementTree.fromstring("<a>")).except_(ElementTree.ParseError, lambda e: e.message().print()).run()`
- **THEN** it prints `no element found: line 1, column 3`
