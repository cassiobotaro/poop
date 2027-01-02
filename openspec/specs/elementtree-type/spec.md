# elementtree-type Specification

## Purpose

`ElementTree`, the injected class that mirrors Python's
`xml.etree.ElementTree`: its functions, the `Element` and document types it
answers, the files they read and write, and the hostile documents parsing
refuses.

## Requirements

### Requirement: ElementTree is reachable and has no instances
`ElementTree` SHALL be in scope in every program with no import, SHALL answer
`ElementTree` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `ElementTree.name().print()`
- **THEN** it prints `ElementTree`

#### Scenario: Instantiating it
- **WHEN** a program runs `ElementTree()`
- **THEN** a `TypeError` is raised reading `ElementTree has no instances — send its functions to the class, as in ElementTree.fromstring("<a/>")`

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

### Requirement: An Element mirrors Python's Element
An `Element` SHALL answer the methods of Python's `Element` as messages,
SHALL read and assign `tag`, `text`, `tail` and `attrib` as attributes, with
`attrib` live, and SHALL be a collection of its children.

#### Scenario: Assigning a field
- **WHEN** a program runs `e = ElementTree.Element("a")`, `e.text = "hi"` and `ElementTree.tostring(e, encoding="unicode").print()`
- **THEN** it prints `<a>hi</a>`

#### Scenario: A live attrib
- **WHEN** a program runs `e = ElementTree.Element("a")`, `e.attrib.at_put("k", "v")` and `e.get("k").print()`
- **THEN** it prints `v`

#### Scenario: Its children
- **WHEN** a program runs `ElementTree.fromstring("<a><b/><c/></a>").at(1).tag.print()`
- **THEN** it prints `c`

### Requirement: A hostile document is refused
Parsing SHALL refuse an entity that amplifies the input past `expat`'s limit
and SHALL never fetch an external entity.

#### Scenario: The billion laughs
- **WHEN** a program parses a document whose nested entities expand to 10**8 characters
- **THEN** `ElementTree.ParseError` is raised, reading `limit on input amplification factor (from DTD and entities) breached` and the position

#### Scenario: An external entity
- **WHEN** a program parses a document that declares `<!ENTITY x SYSTEM "inv.xml">` and uses `&x;`
- **THEN** `ElementTree.ParseError` is raised, reading `undefined entity &x;` and the position, and no file is read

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
