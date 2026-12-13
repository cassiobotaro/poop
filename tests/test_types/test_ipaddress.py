import ipaddress

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.ipaddress_ import (
    Ipaddress,
    IPv4Address,
    IPv4Interface,
    IPv4Network,
    IPv6Address,
    IPv6Interface,
    IPv6Network,
)
from poop.types.string import Str


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_ipaddress_mirrors_every_name_of_the_ipaddress_module() -> None:
    # `functools` is a module `ipaddress` imports for itself.
    expected = {name for name in dir(ipaddress) if is_message(name)} - {"functools"}
    assert {name for name in vars(Ipaddress) if is_message(name)} == expected


@pytest.mark.parametrize(
    ("poop_class", "native", "text", "left_out"),
    [
        (IPv4Address, ipaddress.IPv4Address, "192.0.2.1", set()),
        (IPv6Address, ipaddress.IPv6Address, "2001:db8::1", set()),
        (IPv4Network, ipaddress.IPv4Network, "192.0.2.0/24", set()),
        (IPv6Network, ipaddress.IPv6Network, "2001:db8::/32", set()),
        # Python's raises on every interface: it maps the text with its prefix.
        (IPv4Interface, ipaddress.IPv4Interface, "192.0.2.5/24", {"ipv6_mapped"}),
        (IPv6Interface, ipaddress.IPv6Interface, "2001:db8::1/64", set()),
    ],
)
def test_each_type_answers_every_attribute_of_python_s(
    poop_class: type, native: type, text: str, left_out: set[str]
) -> None:
    sample = native(text)
    expected = {name for name in dir(sample) if is_message(name)} - left_out
    mirrored = poop_class(Str(text))
    assert {name for name in expected if not hasattr(mirrored, name)} == set()


def test_ipaddress_is_named_ipaddress(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Ipaddress.name().print()", capsys) == "Ipaddress\n"


def test_ipaddress_has_no_instances() -> None:
    assert (
        "TypeError: Ipaddress has no instances — send its functions to the class, "
        'as in Ipaddress.ip_address("192.0.2.1")'
    ) in _refusal("Ipaddress()")


def test_ipaddress_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Ipaddress = 1")


@pytest.mark.parametrize(
    ("source", "out"),
    [
        ('Ipaddress.ip_address("192.0.2.1")', "192.0.2.1"),
        ('Ipaddress.ip_address("192.0.2.1").class_name()', "IPv4Address"),
        ('Ipaddress.ip_address("2001:db8::1").class_name()', "IPv6Address"),
        ("Ipaddress.ip_address(3221225985)", "192.0.2.1"),
        ('Ipaddress.ip_address(b"\\xc0\\x00\\x02\\x01")', "192.0.2.1"),
        ('Ipaddress.ip_network("192.0.2.0/24").class_name()', "IPv4Network"),
        ('Ipaddress.ip_network("2001:db8::/32").class_name()', "IPv6Network"),
        ('Ipaddress.ip_network(("192.0.2.0", 24))', "192.0.2.0/24"),
        ('Ipaddress.ip_network("192.0.2.1/24", strict=False)', "192.0.2.0/24"),
        ('Ipaddress.ip_interface("192.0.2.5/24").class_name()', "IPv4Interface"),
        ('Ipaddress.ip_interface("2001:db8::1/64").class_name()', "IPv6Interface"),
        ('Ipaddress.IPv4Network("10.0.0.1/8", False)', "10.0.0.0/8"),
        ('Ipaddress.IPv4Address(Ipaddress.ip_address("192.0.2.1"))', "192.0.2.1"),
        ("Ipaddress.IPV4LENGTH", "32"),
        ("Ipaddress.IPV6LENGTH", "128"),
        ("Ipaddress.v4_int_to_packed(1)", "b'\\x00\\x00\\x00\\x01'"),
        ("Ipaddress.v6_int_to_packed(1).len()", "16"),
    ],
)
def test_ipaddress_builds_what_python_builds(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == f"{out}\n"


@pytest.mark.parametrize(
    ("source", "out"),
    [
        ('Ipaddress.ip_address("192.0.2.1").version', "4"),
        ('Ipaddress.ip_address("192.0.2.1").is_private', "True"),
        ('Ipaddress.ip_address("8.8.8.8").is_global', "True"),
        ('Ipaddress.ip_address("127.0.0.1").is_loopback', "True"),
        ('Ipaddress.ip_address("192.0.2.1").packed', "b'\\xc0\\x00\\x02\\x01'"),
        (
            'Ipaddress.ip_address("192.0.2.1").reverse_pointer',
            "1.2.0.192.in-addr.arpa",
        ),
        ('Ipaddress.ip_address("192.0.2.1").ipv6_mapped', "::ffff:192.0.2.1"),
        (
            'Ipaddress.ip_address("2001:db8::1").exploded',
            "2001:0db8:0000:0000:0000:0000:0000:0001",
        ),
        ('Ipaddress.ip_address("::ffff:192.0.2.1").ipv4_mapped', "192.0.2.1"),
        ('Ipaddress.ip_address("2001:db8::1").ipv4_mapped', "None"),
        ('Ipaddress.ip_address("2002:c000:201::").sixtofour', "192.0.2.1"),
        ('Ipaddress.ip_address("fe80::1%eth0").scope_id', "eth0"),
        ('Ipaddress.ip_address("fec0::1").is_site_local', "True"),
        ('Ipaddress.ip_network("192.0.2.0/24").broadcast_address', "192.0.2.255"),
        ('Ipaddress.ip_network("192.0.2.0/24").netmask', "255.255.255.0"),
        ('Ipaddress.ip_network("192.0.2.0/24").hostmask', "0.0.0.255"),
        ('Ipaddress.ip_network("192.0.2.0/24").prefixlen', "24"),
        ('Ipaddress.ip_network("192.0.2.0/24").num_addresses', "256"),
        (
            'Ipaddress.ip_network("192.0.2.0/24").with_netmask',
            "192.0.2.0/255.255.255.0",
        ),
        ('Ipaddress.ip_network("2001:db8::/32").is_site_local', "False"),
        ('Ipaddress.ip_interface("192.0.2.5/24").ip', "192.0.2.5"),
        ('Ipaddress.ip_interface("192.0.2.5/24").network', "192.0.2.0/24"),
        ('Ipaddress.ip_interface("192.0.2.5/24").with_prefixlen', "192.0.2.5/24"),
        (
            'Ipaddress.ip_interface("192.0.2.5/24").with_hostmask',
            "192.0.2.5/0.0.0.255",
        ),
        ('Ipaddress.ip_interface("2001:db8::1/64").teredo', "None"),
    ],
)
def test_an_attribute_answers_what_python_s_answers(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.print()", capsys) == f"{out}\n"


@pytest.mark.parametrize(
    ("source", "out"),
    [
        ('Ipaddress.ip_address("192.0.2.1") + 1', "192.0.2.2"),
        ('1 + Ipaddress.ip_address("192.0.2.1")', "192.0.2.2"),
        ('Ipaddress.ip_address("192.0.2.1") - 1', "192.0.2.0"),
        ('int(Ipaddress.ip_address("192.0.2.1"))', "3221225985"),
        ('int(Ipaddress.ip_interface("0.0.0.7/24"))', "7"),
        (
            'Ipaddress.ip_address("192.0.2.1") < Ipaddress.ip_address("192.0.2.9")',
            "True",
        ),
        (
            'Ipaddress.ip_address("192.0.2.1") >= Ipaddress.ip_address("192.0.2.9")',
            "False",
        ),
        (
            'Ipaddress.ip_network("10.0.0.0/8") <= Ipaddress.ip_network("10.0.0.0/16")',
            "True",
        ),
        (
            'Ipaddress.ip_network("10.0.0.0/8") > Ipaddress.ip_network("9.0.0.0/8")',
            "True",
        ),
        (
            'Ipaddress.ip_address("192.0.2.1") == Ipaddress.ip_address("192.0.2.1")',
            "True",
        ),
        ('Ipaddress.ip_address("192.0.2.1") == "192.0.2.1"', "False"),
        (
            '{Ipaddress.ip_address("192.0.2.1"): 1}.at(Ipaddress.ip_address(3221225985))',
            "1",
        ),
        ('Ipaddress.ip_address("0.0.0.5").format("b")', "0" * 29 + "101"),
        ('Ipaddress.ip_address("192.0.2.1").repr()', "IPv4Address('192.0.2.1')"),
    ],
)
def test_an_address_converts_compares_and_hashes_as_python_s(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{out}\n"


@pytest.mark.parametrize(
    ("source", "out"),
    [
        (
            'Ipaddress.ip_network("192.0.2.0/30").map(lambda a: str(a)).sorted()',
            "192.0.2.0 192.0.2.1 192.0.2.2 192.0.2.3",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/30").hosts().map(lambda a: str(a)).sorted()',
            "192.0.2.1 192.0.2.2",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/24").includes(Ipaddress.ip_address("192.0.2.7"))',
            "True",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/24").includes(Ipaddress.ip_address("10.0.0.1"))',
            "False",
        ),
        ('Ipaddress.ip_network("192.0.2.0/24").at(0)', "192.0.2.0"),
        ('Ipaddress.ip_network("192.0.2.0/24").at(-1)', "192.0.2.255"),
        (
            'Ipaddress.ip_network("192.0.2.0/24").subnets().sorted()',
            "192.0.2.0/25 192.0.2.128/25",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/24").subnets(new_prefix=26).sorted().len()',
            "4",
        ),
        ('Ipaddress.ip_network("192.0.2.0/24").subnets(2).sorted().len()', "4"),
        ('Ipaddress.ip_network("192.0.2.0/24").supernet()', "192.0.2.0/23"),
        (
            'Ipaddress.ip_network("192.0.2.0/24").supernet(new_prefix=16)',
            "192.0.0.0/16",
        ),
        ('Ipaddress.ip_network("192.0.2.0/24").supernet(8)', "192.0.0.0/16"),
        (
            'Ipaddress.ip_network("192.0.2.0/24").address_exclude(Ipaddress.ip_network("192.0.2.0/25")).sorted()',
            "192.0.2.128/25",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/24").overlaps(Ipaddress.ip_network("192.0.2.128/25"))',
            "True",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/25").subnet_of(Ipaddress.ip_network("192.0.2.0/24"))',
            "True",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/25").supernet_of(Ipaddress.ip_network("192.0.2.0/24"))',
            "False",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/25").compare_networks(Ipaddress.ip_network("192.0.2.0/24"))',
            "1",
        ),
        (
            'Ipaddress.summarize_address_range(Ipaddress.ip_address("192.0.2.0"), Ipaddress.ip_address("192.0.2.130")).sorted()',
            "192.0.2.0/25 192.0.2.128/31 192.0.2.130/32",
        ),
        (
            'Ipaddress.collapse_addresses([Ipaddress.ip_network("192.0.2.0/25"), Ipaddress.ip_network("192.0.2.128/25")]).sorted()',
            "192.0.2.0/24",
        ),
        (
            '[Ipaddress.ip_address("::1"), Ipaddress.ip_network("10.0.0.0/8"), Ipaddress.ip_address("10.0.0.1")].sorted(key=Ipaddress.get_mixed_type_key)',
            "10.0.0.0/8 10.0.0.1 ::1",
        ),
        ('Ipaddress.get_mixed_type_key(Ipaddress.ip_address("10.0.0.1")).at(0)', "4"),
    ],
)
def test_a_network_is_a_collection_of_its_addresses(
    source: str, out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({source}).print()", capsys) == f"{out}\n"


def test_a_network_s_iterator_answers_has_next(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'hosts = Ipaddress.ip_network("192.0.2.0/30").hosts()\n'
        "hosts.next().print()\n"
        "hosts.has_next().print()\n"
        "hosts.next().print()\n"
        "hosts.has_next().print()\n"
    )
    assert _printed(source, capsys) == "192.0.2.1\nTrue\n192.0.2.2\nFalse\n"


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            'Ipaddress.ip_address("x")',
            "ValueError: 'x' does not appear to be an IPv4 or IPv6 address",
        ),
        (
            'Ipaddress.IPv4Address("300.1.1.1")',
            "AddressValueError: Octet 300 (> 255) not permitted in '300.1.1.1'",
        ),
        (
            'Ipaddress.IPv4Network("192.0.2.0/33")',
            "NetmaskValueError: '33' is not a valid netmask",
        ),
        (
            'Ipaddress.ip_network("192.0.2.1/24")',
            "ValueError: 192.0.2.1/24 has host bits set",
        ),
        (
            'Ipaddress.ip_address("192.0.2.1") < Ipaddress.ip_address("::1")',
            "TypeError: 192.0.2.1 and ::1 are not of the same version",
        ),
        (
            'Ipaddress.ip_address("255.255.255.255") + 1',
            "AddressValueError: 4294967296 (>= 2**32) is not permitted as an IPv4 address",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/24").at(256)',
            "IndexError: address out of range",
        ),
        (
            'Ipaddress.ip_network("192.0.2.0/24").subnets(new_prefix=8).sorted()',
            "ValueError: new prefix must be longer",
        ),
        (
            "Ipaddress.v4_int_to_packed(-1)",
            "ValueError: Address negative or too large for IPv4",
        ),
    ],
)
def test_a_wrong_value_raises_ipaddress_s_sentence(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_a_wrong_address_is_caught_as_the_module_s_exception(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Try(lambda: Ipaddress.IPv4Address("1.2.3")).except_('
        "Ipaddress.AddressValueError, lambda e: e.class_name().print()).run()\n"
        'Try(lambda: Ipaddress.IPv4Address("1.2.3")).except_('
        "ValueError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "AddressValueError\nExpected 4 octets in '1.2.3'\n"
    )


@pytest.mark.parametrize(
    ("source", "refusal"),
    [
        (
            "Ipaddress.ip_address([1])",
            "TypeError: #ip_address's address must be a str, an int, a bytes or a tuple, got a list",
        ),
        (
            "Ipaddress.ip_address(True)",
            "TypeError: #ip_address's address must be a str, an int, a bytes or a tuple, got a bool",
        ),
        (
            'Ipaddress.ip_network("10.0.0.0/8", strict="yes")',
            "TypeError: #ip_network's strict must be a bool, got a str",
        ),
        (
            'Ipaddress.ip_network("10.0.0.0/8").includes("10.0.0.1")',
            "TypeError: #includes's address must be an address or a network, got a str",
        ),
        (
            'Ipaddress.ip_network("10.0.0.0/8").at("0")',
            "TypeError: #at's index must be an int, got a str",
        ),
        (
            'Ipaddress.ip_network("10.0.0.0/8").subnets("1")',
            "TypeError: #subnets's prefixlen_diff must be an int, got a str",
        ),
        (
            'Ipaddress.ip_network("10.0.0.0/8").overlaps("10.0.0.0/9")',
            "TypeError: #overlaps's other must be an address or a network, got a str",
        ),
        (
            'Ipaddress.collapse_addresses("10.0.0.1")',
            "TypeError: #collapse_addresses's addresses must be a collection of "
            "addresses or networks, got a str",
        ),
        (
            'Ipaddress.collapse_addresses(["10.0.0.1"])',
            "TypeError: #collapse_addresses's addresses must be an address or a "
            "network, got a str",
        ),
        (
            'Ipaddress.v4_int_to_packed("1")',
            "TypeError: #v4_int_to_packed's address must be an int, got a str",
        ),
        (
            'Ipaddress.ip_address("192.0.2.1") < 5',
            "TypeError: IPv4Address does not understand #< with an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(source: str, refusal: str) -> None:
    assert refusal in _refusal(source)


def test_an_attribute_is_read_only() -> None:
    assert "AttributeError" in _refusal('Ipaddress.ip_address("192.0.2.1").version = 6')


def test_a_network_holds_an_address_for_assert_in(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `assertIn` asks with Python's own `in`, which the network answers.
    source = """
class T(Unittest.TestCase):
    def test_in(self):
        net = Ipaddress.ip_network("10.0.0.0/8")
        self.assertIn(Ipaddress.ip_address("10.0.0.1"), net)
        self.assertNotIn(Ipaddress.ip_address("11.0.0.1"), net)

    def test_out(self):
        self.assertIn(Ipaddress.ip_address("11.0.0.1"), Ipaddress.ip_network("10.0.0.0/8"))

result = Unittest.main(exit=False).result
result.testsRun.print()
result.failures.len().print()
result.failures.at(0).at(0).print()
"""
    out = _printed(source, capsys)
    assert out == "2\n1\ntest_out (T.test_out)\n"
