import xml.etree.ElementTree as ET
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.elementtree_ import ElementTree

if TYPE_CHECKING:
    import pathlib

# `QName` and the parser and builder classes are left out (ADR 144).
_LEFT_OUT = {
    "QName",
    "XMLParser",
    "TreeBuilder",
    "C14NWriterTarget",
}

_DOC = '<inv><item id="1">pen<b/></item><item id="2">ink</item></inv>'

# Each entity is ten of the one before: `&h;` is 10**8 characters.
_LAUGHS = (
    '<?xml version="1.0"?><!DOCTYPE l [<!ENTITY a "aaaaaaaaaa">'
    + "".join(
        f'<!ENTITY {name} "{("&" + prev + ";") * 10}">'
        for prev, name in zip("abcdefg", "bcdefgh", strict=True)
    )
    + "]><l>&h;</l>"
)


@pytest.fixture(autouse=True)
def _in_tmp(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "inv.xml").write_text(_DOC, encoding="utf-8")
    monkeypatch.chdir(tmp_path)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(f"root = ElementTree.fromstring({_DOC!r})\n" + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(f"root = ElementTree.fromstring({_DOC!r})\n" + source)
    return str(exc_info.value)


def _caught(send: str, kind: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_elementtree_mirrors_every_name_but_the_parsers_and_qname() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(ElementTree) if is_message(name)}
    assert mirrored == set(ET.__all__) - _LEFT_OUT


def test_elementtree_is_named_and_has_no_instances(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("ElementTree.name().print()", capsys) == "ElementTree\n"
    assert (
        "TypeError: ElementTree has no instances — send its functions to the "
        'class, as in ElementTree.fromstring("<a/>")'
    ) in _refusal("ElementTree()")


def test_shadowing_elementtree_is_refused() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("ElementTree = 1")


# --- reading a tree ---


def test_an_elements_fields_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "root.tag.print()\n"
        "root.at(0).text.print()\n"
        "root.at(0).at(0).tail.print()\n"
        "root.at(0).attrib.print()\n",
        capsys,
    )
    assert out == "inv\npen\nNone\n{'id': '1'}\n"


def test_an_element_is_a_collection_of_its_children(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "root.len().print()\n"
        "list(root.map(lambda e: e.get('id'))).repr().print()\n"
        "list(root.at(slice(1, None)).map(lambda e: e.text)).repr().print()\n"
        "root.includes(root.at(1)).print()\n"
        "root.includes(1).print()\n",
        capsys,
    )
    assert out == "2\n['1', '2']\n['ink']\nTrue\nFalse\n"


def test_finding_by_path(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "root.find(\"item[@id='2']\").text.print()\n"
        "root.find('nope').print()\n"
        "root.findall('item').len().print()\n"
        "root.findtext('item').print()\n"
        "root.findtext('nope', 'n/a').print()\n"
        "root.findtext('nope').print()\n"
        "root.iterfind('item/b').next().tag.print()\n"
        "list(root.iter('item').map(lambda e: e.text)).repr().print()\n"
        "list(root.iter()).len().print()\n"
        "''.join(root.itertext()).print()\n"
        "(root.find('item') == root.at(0)).print()\n"
        "{root.at(0): 1}.len().print()\n",
        capsys,
    )
    assert out == (
        "ink\nNone\n2\npen\nn/a\nNone\nb\n['pen', 'ink']\n4\npenink\nTrue\n1\n"
    )


def test_namespaces_map_prefixes(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "doc = ElementTree.fromstring('<r xmlns:p=\"urn:x\"><p:a>1</p:a></r>')\n"
        "doc.find('p:a', {'p': 'urn:x'}).text.print()\n"
        "doc.at(0).tag.print()\n",
        capsys,
    )
    assert out == "1\n{urn:x}a\n"


def test_get_keys_and_items(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "item = root.at(0)\n"
        "item.get('id').print()\n"
        "item.get('nope').print()\n"
        "item.get('nope', 0).print()\n"
        "item.keys().repr().print()\n"
        "item.items().repr().print()\n",
        capsys,
    )
    assert out == "1\nNone\n0\n['id']\n[('id', '1')]\n"


# --- changing a tree ---


def test_building_and_serializing(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "doc = ElementTree.Element('doc', {'v': '1'}, lang='pt')\n"
        "p = ElementTree.SubElement(doc, 'p', color='red')\n"
        "p.text = 'a & b'\n"
        "ElementTree.tostring(doc, encoding='unicode').print()\n"
        "ElementTree.tostring(doc).print()\n"
        "ElementTree.tostring(doc, 'unicode', 'html', short_empty_elements=False)"
        ".print()\n"
        "ElementTree.tostring(doc, 'utf-8', xml_declaration=True).print()\n"
        "ElementTree.tostringlist(doc, 'unicode').len().print()\n"
        "ElementTree.iselement(doc).print()\n"
        "ElementTree.iselement('doc').print()\n",
        capsys,
    )
    assert out.splitlines() == [
        '<doc v="1" lang="pt"><p color="red">a &amp; b</p></doc>',
        'b\'<doc v="1" lang="pt"><p color="red">a &amp; b</p></doc>\'',
        '<doc v="1" lang="pt"><p color="red">a &amp; b</p></doc>',
        "b'<?xml version=\\'1.0\\' encoding=\\'utf-8\\'?>\\n"
        '<doc v="1" lang="pt"><p color="red">a &amp; b</p></doc>\'',
        "10",
        "True",
        "False",
    ]


def test_fields_are_assigned_as_in_python(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "item = root.at(0)\n"
        "item.tag = 'thing'\n"
        "item.tail = '!'\n"
        "item.text = None\n"
        "item.attrib = {'n': '5'}\n"
        "ElementTree.tostring(item, 'unicode').print()\n",
        capsys,
    )
    assert out == '<thing n="5"><b /></thing>!\n'


def test_attrib_is_live(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "item = root.at(0)\n"
        "a = item.attrib\n"
        "a.at_put('id', '9')\n"
        "a.at_put('x', 'y')\n"
        "item.get('id').print()\n"
        "a.pop('x').print()\n"
        "item.set('z', '1')\n"
        "list(a.keys()).repr().print()\n"
        "a.len().print()\n"
        "a.includes('z').print()\n"
        "(a == {'id': '9', 'z': '1'}).print()\n"
        "(a | {'w': '2'}).len().print()\n"
        "({'w': '2'} | a).len().print()\n"
        "a.copy().print()\n"
        "list(a.reversed()).repr().print()\n"
        "a.clear()\n"
        "ElementTree.tostring(item, 'unicode').print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "9",
        "y",
        "['id', 'z']",
        "2",
        "True",
        "True",
        "3",
        "3",
        "{'id': '9', 'z': '1'}",
        "['z', 'id']",
        "<item>pen<b /></item>",
    ]


def test_children_are_added_and_removed(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "e = ElementTree.Element('e')\n"
        "e.append(ElementTree.Element('a'))\n"
        "e.extend([ElementTree.Element('b'), ElementTree.Element('c')])\n"
        "e.insert(0, e.makeelement('z', {'k': 'v'}))\n"
        "e.at_put(1, ElementTree.Element('y'))\n"
        "e.remove(e.at(2))\n"
        "ElementTree.tostring(e, 'unicode').print()\n"
        "e.clear()\n"
        "e.len().print()\n",
        capsys,
    )
    assert out == '<e><z k="v" /><y /><c /></e>\n0\n'


def test_indent_and_dump(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "e = ElementTree.fromstring('<a><b/></a>')\n"
        "ElementTree.indent(e)\n"
        "ElementTree.dump(e)\n"
        "ElementTree.indent(ElementTree.ElementTree(e), space='\\t', level=0)\n"
        "ElementTree.dump(ElementTree.ElementTree(e))\n",
        capsys,
    )
    assert out == "<a>\n  <b />\n</a>\n<a>\n\t<b />\n</a>\n"


def test_comments_and_processing_instructions(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "e = ElementTree.Element('a')\n"
        "e.append(ElementTree.Comment('hi'))\n"
        "e.append(ElementTree.PI('php', 'echo 1'))\n"
        "e.append(ElementTree.ProcessingInstruction('x'))\n"
        "ElementTree.tostring(e, 'unicode').print()\n"
        "(e.at(0).tag == ElementTree.Comment).print()\n"
        "(e.at(1).tag == ElementTree.PI).print()\n",
        capsys,
    )
    assert out == "<a><!--hi--><?php echo 1?><?x?></a>\nTrue\nTrue\n"


def test_fromstringlist_xmlid_and_xml(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "ElementTree.fromstringlist(['<a>', 'x', '</a>']).text.print()\n"
        "ElementTree.XML(b'<b/>').tag.print()\n"
        "pair = ElementTree.XMLID('<r><s id=\"k\">v</s></r>')\n"
        "pair.at(0).tag.print()\n"
        "pair.at(1).at('k').text.print()\n",
        capsys,
    )
    assert out == "x\nb\nr\nv\n"


def test_register_namespace_and_canonicalize(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "ElementTree.register_namespace('pp', 'urn:poop')\n"
        "ElementTree.tostring(ElementTree.Element('{urn:poop}a'), 'unicode').print()\n"
        'ElementTree.canonicalize(\'<a b="2"  a="1"><!--c--></a>\').print()\n'
        "ElementTree.canonicalize('<a><!--c--></a>', with_comments=True).print()\n"
        "ElementTree.canonicalize(from_file='inv.xml', strip_text=True).print()\n"
        "With(lambda: Path('c.xml').open('w')).do("
        "lambda f: ElementTree.canonicalize('<a/>', out=f).print())\n"
        "Path('c.xml').read_text().print()\n",
        capsys,
    )
    assert out.splitlines() == [
        '<pp:a xmlns:pp="urn:poop" />',
        '<a a="1" b="2"></a>',
        "<a><!--c--></a>",
        '<inv><item id="1">pen<b></b></item><item id="2">ink</item></inv>',
        "None",
        "<a></a>",
    ]


# --- files ---


def test_parse_reads_a_name_a_path_or_a_file(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "ElementTree.parse('inv.xml').getroot().tag.print()\n"
        "ElementTree.parse(Path('inv.xml')).findtext('item').print()\n"
        "With(lambda: Path('inv.xml').open('rb')).do("
        "lambda f: ElementTree.parse(f).find('item[2]').text.print())\n"
        "ElementTree.parse('inv.xml').repr().startswith('<xml.etree').print()\n"
        "t = ElementTree.ElementTree()\n"
        "t.getroot().print()\n"
        "t.parse('inv.xml').tag.print()\n"
        "ElementTree.ElementTree(file=Path('inv.xml')).getroot().len().print()\n",
        capsys,
    )
    assert out == "inv\npen\nink\nTrue\nNone\ninv\n2\n"


def test_a_tree_answers_the_finders(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "t = ElementTree.parse('inv.xml')\n"
        "t.find('item').text.print()\n"
        "t.find('nope').print()\n"
        "t.findall('item').len().print()\n"
        "t.findtext('nope', '-').print()\n"
        "t.findtext('nope').print()\n"
        "t.findtext('item').print()\n"
        "list(t.iterfind('item')).len().print()\n"
        "list(t.iter('b')).len().print()\n",
        capsys,
    )
    assert out == "pen\nNone\n2\n-\nNone\npen\n2\n1\n"


def test_write_reaches_the_disk(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "t = ElementTree.ElementTree(root)\n"
        "t.write(Path('out.xml'), encoding='utf-8', xml_declaration=True)\n"
        "Path('out.xml').read_text().splitlines().at(0).print()\n"
        "t.write('plain.xml', short_empty_elements=False)\n"
        "Path('plain.xml').read_text().print()\n"
        "With(lambda: Path('t.xml').open('w')).do("
        "lambda f: t.write(f, 'unicode', default_namespace=None, method='xml'))\n"
        "Path('t.xml').read_text().len().print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "<?xml version='1.0' encoding='utf-8'?>",
        '<inv><item id="1">pen<b></b></item><item id="2">ink</item></inv>',
        "62",
    ]


def test_iterparse_answers_events_and_the_root(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = _printed(
        "events = ElementTree.iterparse('inv.xml', ['start', 'end'])\n"
        "events.root.print()\n"
        "list(events.map(lambda p: p.at(0) + ':' + p.at(1).tag)).repr().print()\n"
        "events.root.tag.print()\n"
        "ElementTree.iterparse(Path('inv.xml')).close().print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "None",
        "['start:inv', 'start:item', 'start:b', 'end:b', 'end:item', "
        "'start:item', 'end:item', 'end:inv']",
        "inv",
        "None",
    ]


# --- refusals ---


def test_a_malformed_document_raises_parse_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("ElementTree.fromstring('<a>')", "ElementTree.ParseError", capsys)
        == "no element found: line 1, column 3\n"
    )
    # `iterparse` meets the error on the pair that reaches it.
    Interpreter().run_source("Path('bad.xml').write_text('<a><b></a>')")
    assert _caught(
        "list(ElementTree.iterparse('bad.xml'))", "ElementTree.ParseError", capsys
    ) == ("mismatched tag: line 1, column 8\n")


def test_the_billion_laughs_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    # expat caps how far entities may amplify the input, so the 10**8
    # characters are never built.
    out = _caught(
        f"ElementTree.fromstring({_LAUGHS!r})", "ElementTree.ParseError", capsys
    )
    assert out.startswith("limit on input amplification factor")


def test_an_external_entity_is_never_fetched(
    capsys: pytest.CaptureFixture[str],
) -> None:
    doc = '<?xml version="1.0"?><!DOCTYPE r [<!ENTITY x SYSTEM "inv.xml">]><r>&x;</r>'
    out = _caught(f"ElementTree.fromstring({doc!r})", "ElementTree.ParseError", capsys)
    assert out.startswith("undefined entity &x;")


def test_a_missing_file_is_worded_as_path_words_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("ElementTree.parse('nope.xml')", "FileNotFoundError", capsys)
        == "No such file or directory: 'nope.xml'\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            "ElementTree.fromstring(1)",
            "#fromstring's text must be a str or a bytes, got an int",
        ),
        (
            "ElementTree.parse(1)",
            "#parse's source must be a str, a path or a file, got an int",
        ),
        (
            "ElementTree.Element('a', [1])",
            "#Element's attrib must be a dict, got a list",
        ),
        (
            "ElementTree.SubElement(1, 'a')",
            "#SubElement's parent must be an Element, got an int",
        ),
        ("root.append(1)", "#append's subelement must be an Element, got an int"),
        ("root.extend(1)", "#extend's elements must be a collection, got an int"),
        ("root.find(1)", "#find's path must be a str, got an int"),
        ("root.find('a', [1])", "#find's namespaces must be a dict, got a list"),
        ("root.attrib = 1", "Element's attrib must be a dict, got an int"),
        ("root.at('a')", "#at's index must be an int, got a str"),
        (
            "ElementTree.fromstringlist(1)",
            "#fromstringlist's sequence must be a collection, got an int",
        ),
        (
            "ElementTree.iterparse('inv.xml', 1)",
            "#iterparse's events must be a collection, got an int",
        ),
        ("ElementTree.indent(1)", "#indent's tree must be an Element, got an int"),
        (
            "ElementTree.canonicalize('<a/>', out=1)",
            "#canonicalize's out must be a file, got an int",
        ),
        (
            "ElementTree.canonicalize('<a/>', nope=1)",
            "#canonicalize has no option named nope",
        ),
        (
            "ElementTree.tostring(ElementTree.Element(1))",
            "cannot serialize 1 (type int)",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poops_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    if " = " in send:
        assert sentence in _refusal(send)
        return
    assert _caught(send, "TypeError", capsys) == sentence + "\n"


def test_a_wrong_value_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _caught("root.remove(ElementTree.Element('x'))", "ValueError", capsys)
        == "#remove's subelement is not a child of this element\n"
    )
    assert _caught("root.at(5)", "IndexError", capsys).startswith("Element")
    assert _caught("root.at_put(5, root)", "IndexError", capsys).startswith("Element")
    assert _caught(
        "ElementTree.iterparse('inv.xml', ['nope'])", "ValueError", capsys
    ).startswith("unknown event")


def test_pop_takes_a_child_out(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "e = ElementTree.fromstring('<a><b/><c/><d/></a>')\n"
        "e.pop(0).tag.print()\n"
        "e.pop().tag.print()\n"
        "ElementTree.tostring(e).print()\n",
        capsys,
    )
    assert out == "b\nd\nb'<a><c /></a>'\n"


@pytest.mark.parametrize(
    ("index", "refusal"),
    [("", "it is empty"), ("3", "Element has no element at 3")],
)
def test_pop_refuses_a_child_that_is_not_there(index: str, refusal: str) -> None:
    source = f"ElementTree.Element('a').pop({index})"
    with pytest.raises(ExecutionError, match=refusal):
        Interpreter().run_source(source, "prog.poop")


def test_an_attribute_keeps_the_kind_of_its_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(
        'e = ElementTree.Element("a", {"b": Counter("x")}, c=Signal.SIGINT)\n'
        "e.attrib.repr().print()\n"
        'e.set("c", OrderedDict({"k": 1}))\n'
        'e.get("c").repr().print()\n'
        'ElementTree.tostring(e, encoding="unicode").print()\n'
    )
    assert capsys.readouterr().out == (
        "{'b': Counter({'x': 1}), 'c': Signals.SIGINT}\n"
        "OrderedDict({'k': 1})\n"
        "<a b=\"Counter({'x': 1})\" c=\"OrderedDict({'k': 1})\" />\n"
    )


def test_a_pull_parser_answers_the_events_met_so_far(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "parser = ElementTree.XMLPullParser()\n"
        "['<a><b>x</b><c', '/></a>'].do(lambda part: [parser.feed(part), "
        "parser.read_events().do(lambda event, e: (event, e.tag).print()), "
        '"--".print()])\n'
        "parser.close().print()\n"
    )
    assert _printed(source, capsys) == "end b\n--\nend c\nend a\n--\nNone\n"


def test_a_malformed_part_fails_where_its_events_are_read(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "parser = ElementTree.XMLPullParser()\n"
        'parser.feed("<a><b></a>").print()\n'
        "Try(lambda: list(parser.read_events())).except_("
        "ElementTree.ParseError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == "None\nmismatched tag: line 1, column 8\n"


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("ElementTree.XMLPullParser(5)", "#XMLPullParser's events must be a collection, got an int"),
        ("ElementTree.XMLPullParser([5])", "#XMLPullParser's event must be a str, got an int"),
        ('ElementTree.XMLPullParser(["no"])', "unknown event 'no'"),
        ("ElementTree.XMLPullParser().feed(5)", "#feed's data must be a str or a bytes, got an int"),
        ('p = ElementTree.XMLPullParser()\np.feed("<a/>")\np.close()\np.close()', "#close was already sent to this XMLPullParser"),
    ],
)  # fmt: skip
def test_a_pull_parser_s_refusal_is_poop_s(source: str, said: str) -> None:
    assert said in _refusal(source)
