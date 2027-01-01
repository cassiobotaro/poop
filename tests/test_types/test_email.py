import email
import email.message
import email.parser
import email.policy
import email.utils
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.email_ import (
    Email,
    EmailMessage,
    MessageModule,
    ParserModule,
    PolicyModule,
    UtilsModule,
)
from poop.types.string import Str

if TYPE_CHECKING:
    import pathlib

_MAIL = (
    "From: Ana <ana@example.com>\n"
    "To: bob@example.com, Carla <carla@example.com>\n"
    "Subject: Oi\n"
    "Date: Thu, 01 Jan 1970 00:00:00 +0000\n"
    'Content-Type: text/plain; charset="utf-8"; format=flowed\n'
    "\n"
    "Corpo.\n"
)

_SETUP = (
    f"text = {_MAIL!r}\n"
    "mail = Email.message_from_string(text, policy=Email.policy.default)\n"
)


@pytest.fixture(autouse=True)
def _in_tmp(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "mail.eml").write_text(_MAIL, encoding="utf-8")
    monkeypatch.chdir(tmp_path)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(_SETUP + source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(_SETUP + source)
    return str(exc_info.value)


def _caught(send: str, kind: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def _messages(cls: type) -> set[str]:
    return {name for name in vars(cls) if is_message(name)}


# --- what is mirrored ---


def test_email_answers_the_packages_functions() -> None:
    functions = {name for name in email.__all__ if name.startswith("message_from")}
    assert {name for name in _messages(Email) if name.startswith("message_")} == (
        functions
    )
    # The submodules are attributes, as in Python.
    assert {"message", "parser", "policy", "utils", "errors"} <= set(vars(Email))


def test_each_submodule_holds_pythons_names() -> None:
    assert set(email.message.__all__) <= set(vars(MessageModule))
    # The incremental `FeedParser`s are left out (ADR 145).
    left_out = {"FeedParser", "BytesFeedParser"}
    assert set(email.parser.__all__) - left_out <= set(vars(ParserModule))
    assert not left_out & set(vars(ParserModule))
    assert set(email.policy.__all__) <= set(vars(PolicyModule))
    assert _messages(UtilsModule) == set(email.utils.__all__) | {"localtime", "quote"}


def test_an_email_message_answers_pythons_methods() -> None:
    # `Charset` objects are not mirrored, so neither are the messages that
    # take or answer one, nor `set_raw`, which stores a header unparsed.
    native = {
        name
        for name in dir(email.message.EmailMessage)
        if not name.startswith("_")
        and callable(getattr(email.message.EmailMessage, name))
    }
    left_out = {"get_charset", "set_charset", "set_raw"}
    answered = {name for c in EmailMessage.__mro__ for name in vars(c)}
    assert native - left_out <= answered
    assert not left_out & answered


def test_email_is_named_and_has_no_instances(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed("Email.name().print()", capsys) == "Email\n"
    assert (
        "TypeError: Email has no instances — send its functions to the class, "
        "as in Email.message_from_string(text)"
    ) in _refusal("Email()")
    assert "TypeError: email.utils has no instances" in _refusal("Email.utils()")
    assert "TypeError: Policy has no instances" in _refusal("Email.policy.Policy()")


def test_shadowing_email_is_refused() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Email = 1")


# --- reading a message ---


def test_headers_are_its_collection(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "mail.class_().name().print()\n"
        "mail.at('Subject').print()\n"
        "mail.at('Nope').print()\n"
        "mail.len().print()\n"
        "mail.includes('To').print()\n"
        "mail.includes(1).print()\n"
        "list(mail).repr().print()\n"
        "mail.get('Nope', 'n/a').print()\n"
        "mail.get('Nope').print()\n"
        "mail.get('To').print()\n"
        "mail.get_all('To').len().print()\n"
        "mail.get_all('Nope', 0).print()\n"
        "mail.get_all('Nope').print()\n"
        "mail.keys().len().print()\n"
        "mail.values().at(2).print()\n"
        "mail.items().at(2).repr().print()\n"
        "mail.raw_items().at(2).repr().print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "EmailMessage",
        "Oi",
        "None",
        "5",
        "True",
        "False",
        "['From', 'To', 'Subject', 'Date', 'Content-Type']",
        "n/a",
        "None",
        "bob@example.com, Carla <carla@example.com>",
        "1",
        "0",
        "None",
        "5",
        "Oi",
        "('Subject', 'Oi')",
        "('Subject', 'Oi')",
    ]


def test_content_type_and_params(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "mail.get_content_type().print()\n"
        "mail.get_content_maintype().print()\n"
        "mail.get_content_subtype().print()\n"
        "mail.get_default_type().print()\n"
        "mail.get_param('format').print()\n"
        "mail.get_param('nope', 'x').print()\n"
        "mail.get_param('nope').print()\n"
        "mail.get_params().len().print()\n"
        "mail.get_params(header='nope').print()\n"
        "mail.get_params(0, 'nope').print()\n"
        "mail.get_content_charset().print()\n"
        "mail.get_charsets().repr().print()\n"
        "mail.get_filename().print()\n"
        "mail.get_filename('f').print()\n"
        "mail.get_boundary().print()\n"
        "mail.get_content_disposition().print()\n"
        "mail.is_multipart().print()\n"
        "mail.is_attachment().print()\n"
        "mail.get_content().print(end='')\n"
        "mail.get_payload().print(end='')\n"
        "mail.get_payload(decode=True).print()\n"
        "mail.get_unixfrom().print()\n"
        "mail.preamble.print()\n"
        "mail.epilogue.print()\n"
        "mail.defects.print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "text/plain",
        "text",
        "plain",
        "text/plain",
        "flowed",
        "x",
        "None",
        "3",
        "None",
        "0",
        "utf-8",
        "['utf-8']",
        "None",
        "f",
        "None",
        "None",
        "False",
        "False",
        "Corpo.",
        "Corpo.",
        "b'Corpo.\\n'",
        "None",
        "None",
        "None",
        "",
    ]


def test_compat32_answers_a_message(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "old = Email.message_from_string(text)\n"
        "old.class_().name().print()\n"
        "old.at('Subject').print()\n"
        "old.policy.print()\n"
        "Email.message.Message().class_().name().print()\n"
        "Email.message.MIMEPart(Email.policy.SMTP).policy.linesep.repr().print()\n",
        capsys,
    )
    assert out == "Message\nOi\nCompat32()\nMessage\n'\\r\\n'\n"


def test_parsers_and_files(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "p = Email.parser.Parser(policy=Email.policy.default)\n"
        "p.parsestr(text).at('Subject').print()\n"
        "Email.parser.HeaderParser().parsestr(text).get_payload().print(end='')\n"
        "raw = text.encode()\n"
        "Email.parser.BytesParser().parsebytes(raw).at('To').print()\n"
        "Email.parser.BytesHeaderParser().parsebytes(raw, True).at('From').print()\n"
        "Email.message_from_bytes(raw).at('Subject').print()\n"
        "With(lambda: Path('mail.eml').open()).do("
        "lambda f: p.parse(f).at('Subject').print())\n"
        "With(lambda: Path('mail.eml').open()).do("
        "lambda f: Email.message_from_file(f).at('Subject').print())\n"
        "With(lambda: Path('mail.eml').open('rb')).do("
        "lambda f: Email.message_from_binary_file(f).at('Subject').print())\n"
        "With(lambda: Path('mail.eml').open('rb')).do("
        "lambda f: Email.parser.BytesParser().parse(f).at('Subject').print())\n",
        capsys,
    )
    assert out.splitlines() == [
        "Oi",
        "Corpo.",
        "bob@example.com, Carla <carla@example.com>",
        "Ana <ana@example.com>",
        "Oi",
        "Oi",
        "Oi",
        "Oi",
        "Oi",
    ]


# --- writing a message ---


def test_building_a_message(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "m = Email.message.EmailMessage()\n"
        "m.at_put('Subject', 'Olá')\n"
        "m.at_put('From', Email.utils.formataddr(('Ana', 'ana@example.com')))\n"
        "m.add_header('X-Tag', 'v', kind='a')\n"
        "m.replace_header('X-Tag', 'w')\n"
        "m.set_content('Oi.\\n')\n"
        "m.add_alternative('<p>Oi.</p>', subtype='html')\n"
        "m.add_attachment(b'\\x00', maintype='application', subtype='octet-stream',"
        " filename='a.bin')\n"
        "m.get_content_type().print()\n"
        "m.get_body(['html']).get_content().print(end='')\n"
        "m.get_body().get_content_type().print()\n"
        "list(m.iter_attachments().map(lambda p: p.get_filename())).repr().print()\n"
        "list(m.iter_parts()).len().print()\n"
        "list(m.walk().map(lambda p: p.get_content_type())).repr().print()\n"
        "m.get_payload(1).is_attachment().print()\n"
        "back = Email.message_from_bytes(m.as_bytes(), policy=Email.policy.default)\n"
        "back.at('Subject').print()\n"
        "(m == m).print()\n"
        "(m == back).print()\n"
        "{m: 1}.len().print()\n"
        "m.as_string().splitlines().at(0).print()\n"
        "(m.as_string(policy=Email.policy.SMTP).count('\\r\\n') > 5).print()\n"
        "(m.as_string(maxheaderlen=20).len() > 0).print()\n"
        "m.as_bytes(policy=Email.policy.SMTP).startswith(b'Subject').print()\n"
        "str(m).startswith('Subject').print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "multipart/mixed",
        "<p>Oi.</p>",
        "text/html",
        "['a.bin']",
        "2",
        "['multipart/mixed', 'multipart/alternative', 'text/plain', 'text/html', "
        "'application/octet-stream']",
        "True",
        "Olá",
        "True",
        "False",
        "1",
        "Subject: =?utf-8?q?Ol=C3=A1?=",
        "True",
        "True",
        "True",
        "True",
    ]


def test_changing_parts(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "m = Email.message.EmailMessage()\n"
        "m.set_content('a')\n"
        "m.set_param('format', 'flowed')\n"
        "m.get_param('format').print()\n"
        "m.del_param('format')\n"
        "m.get_param('format').print()\n"
        "m.set_type('text/html')\n"
        "m.get_content_type().print()\n"
        "m.set_default_type('message/rfc822')\n"
        "m.get_default_type().print()\n"
        "m.make_related()\n"
        "m.get_content_type().print()\n"
        "m.add_related('<b/>', subtype='html')\n"
        "m.make_alternative()\n"
        "m.make_mixed()\n"
        "m.get_content_type().print()\n"
        "m.set_boundary('XYZ')\n"
        "m.get_boundary().print()\n"
        "m.preamble = 'pre'\n"
        "m.epilogue = 'post'\n"
        "m.preamble.print()\n"
        "m.as_string().endswith('post').print()\n"
        "m.set_unixfrom('From x')\n"
        "m.get_unixfrom().print()\n"
        "m.clear_content()\n"
        "m.is_multipart().print()\n"
        "m.clear()\n"
        "m.len().print()\n"
        "old = Email.message.Message()\n"
        "old.attach(Email.message.Message())\n"
        "Email.message.Message().set_payload('x', 'utf-8')\n"
        "old.is_multipart().print()\n"
        "m.policy = Email.policy.SMTP\n"
        "m.policy.linesep.repr().print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "flowed",
        "None",
        "text/html",
        "message/rfc822",
        "multipart/related",
        "multipart/mixed",
        "XYZ",
        "pre",
        "True",
        "From x",
        "False",
        "0",
        "True",
        "'\\r\\n'",
    ]


# --- policies ---


def test_policies_answer_their_settings(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "Email.policy.default.max_line_length.print()\n"
        "Email.policy.SMTP.linesep.repr().print()\n"
        "Email.policy.SMTPUTF8.utf8.print()\n"
        "Email.policy.HTTP.max_line_length.print()\n"
        "Email.policy.strict.raise_on_defect.print()\n"
        "Email.policy.compat32.mangle_from_.print()\n"
        "Email.policy.default.cte_type.print()\n"
        "Email.policy.default.verify_generated_headers.print()\n"
        "Email.policy.default.refold_source.print()\n"
        "Email.policy.default.clone(max_line_length=100).max_line_length.print()\n"
        "Email.policy.EmailPolicy(linesep='\\r\\n').linesep.repr().print()\n"
        "Email.policy.Compat32().class_().name().print()\n"
        "(Email.policy.default == Email.policy.default.clone()).print()\n"
        "{Email.policy.default: 1}.len().print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "78",
        "'\\r\\n'",
        "True",
        "None",
        "True",
        "True",
        "8bit",
        "True",
        "long",
        "100",
        "'\\r\\n'",
        "Compat32",
        "False",
        "1",
    ]


def test_a_setting_is_read_only() -> None:
    assert "AttributeError" in _refusal("Email.policy.default.utf8 = True")


# --- utils ---


def test_utils(capsys: pytest.CaptureFixture[str]) -> None:
    out = _printed(
        "u = Email.utils\n"
        "u.formataddr(('Ana', 'ana@example.com')).print()\n"
        "u.formataddr(['Zé', 'ze@example.com'], 'utf-8').print()\n"
        "u.parseaddr('Ana <ana@example.com>').repr().print()\n"
        "u.parseaddr('x', strict=False).repr().print()\n"
        "u.getaddresses([mail.at('To')]).repr().print()\n"
        "u.formatdate(0, usegmt=True).print()\n"
        "(u.formatdate().len() > 0).print()\n"
        "u.format_datetime(DateTime(2026, 12, 8, tzinfo=TimeZone.utc)).print()\n"
        "u.parsedate_to_datetime(mail.at('Date')).year.print()\n"
        "u.parsedate(mail.at('Date')).at(0).print()\n"
        "u.parsedate('nope').print()\n"
        "u.parsedate_tz(mail.at('Date')).at(9).print()\n"
        "u.mktime_tz(u.parsedate_tz(mail.at('Date'))).print()\n"
        "u.localtime().class_().name().print()\n"
        "u.localtime(DateTime(2026, 1, 1, tzinfo=TimeZone.utc)).year.print()\n"
        "u.make_msgid(domain='example.com').endswith('@example.com>').print()\n"
        "u.unquote('\"a\"').print()\n"
        "u.decode_rfc2231(\"utf-8''a%20b\").repr().print()\n"
        "u.encode_rfc2231('a b', 'utf-8').print()\n"
        "u.collapse_rfc2231_value(('utf-8', '', 'x')).print()\n"
        "u.decode_params([('text/plain', ''), ('a', '\"b\"')]).repr().print()\n",
        capsys,
    )
    assert out.splitlines() == [
        "Ana <ana@example.com>",
        "=?utf-8?b?WsOp?= <ze@example.com>",
        "('Ana', 'ana@example.com')",
        "('', 'x')",
        "[('', 'bob@example.com'), ('Carla', 'carla@example.com')]",
        "Thu, 01 Jan 1970 00:00:00 GMT",
        "True",
        "Tue, 08 Dec 2026 00:00:00 +0000",
        "1970",
        "1970",
        "None",
        "0",
        "0",
        "DateTime",
        "2026",
        "True",
        "a",
        "['utf-8', '', 'a%20b']",
        "utf-8''a%20b",
        "x",
        "[('text/plain', ''), ('a', '\"b\"')]",
    ]


# --- refusals ---


def test_header_injection_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _caught("mail.at_put('X', 'a\\nBcc: e@f')", "ValueError", capsys)
        == "Header values may not contain linefeed or carriage return characters\n"
    )


def test_a_header_past_its_count_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _caught("mail.at_put('To', 'x@y')", "ValueError", capsys)
        == "There may be at most 1 To headers in a message\n"
    )


def test_a_strict_policy_raises_a_defect(capsys: pytest.CaptureFixture[str]) -> None:
    out = _caught(
        "Email.message_from_string('Content-Type: multipart/mixed\\n\\nx', "
        "policy=Email.policy.strict)",
        "Email.errors.MessageDefect",
        capsys,
    )
    assert out


def test_errors_are_reachable(capsys: pytest.CaptureFixture[str]) -> None:
    out = _caught(
        "Email.message.Message().replace_header('Nope', 'x')", "KeyError", capsys
    )
    assert out
    out = _caught("Email.message.EmailMessage().add_alternative(1)", "KeyError", capsys)
    assert out
    out = _printed(
        "Email.errors.MessageError.name().print()\n"
        "Email.errors.HeaderParseError.superclass().name().print()\n",
        capsys,
    )
    assert out == "MessageError\nMessageParseError\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        (
            "Email.message_from_string(1)",
            "#message_from_string's s must be a str, got an int",
        ),
        (
            "Email.message_from_bytes('a')",
            "#message_from_bytes's s must be a bytes, got a str",
        ),
        (
            "Email.message_from_string('a', policy=1)",
            "#message_from_string's policy must be a policy, got an int",
        ),
        (
            "Email.message_from_file('a')",
            "#message_from_file's fp must be a file, got a str",
        ),
        ("mail.at(1)", "#at's name must be a str, got an int"),
        ("mail.attach(1)", "#attach's payload must be a message, got an int"),
        (
            "mail.get_body(1)",
            "#get_body's preferencelist must be a collection, got an int",
        ),
        ("mail.get_payload('a')", "#get_payload's i must be an int, got a str"),
        ("Email.utils.formataddr(1)", "#formataddr's pair must be a tuple, got an int"),
        (
            "Email.utils.getaddresses(1)",
            "#getaddresses's fieldvalues must be a collection, got an int",
        ),
        (
            "Email.utils.format_datetime(1)",
            "#format_datetime's dt must be a DateTime, got an int",
        ),
        ("Email.utils.localtime(1)", "#localtime's dt must be a DateTime, got an int"),
        ("mail.policy = 1", "#Message's policy must be a policy, got an int"),
    ],
)
def test_a_wrong_kind_is_refused_in_poops_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    if " = " in send:
        assert sentence in _refusal(send)
        return
    assert _caught(send, "TypeError", capsys) == sentence + "\n"


def test_a_part_past_the_end_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    out = _caught(
        "Email.message_from_string('Content-Type: multipart/mixed; boundary=b\\n\\n"
        "--b\\n\\nx\\n--b--\\n').get_payload(5)",
        "IndexError",
        capsys,
    )
    assert out == "#get_payload's i is 5, but the message has 1 parts\n"
    out = _caught("mail.get_payload(0)", "TypeError", capsys)
    assert out == "Expected list, got <class 'str'>\n"


# --- what `email` calls back on, handed POOP values (ADR 243) ---

_UPPER = """
class Upper:
    def get_content(self, msg, *args, **kw):
        return "got " + msg.get_content_type()
    def set_content(self, msg, obj, *args, **kw):
        msg.add_header("X-Set", obj.upper())
"""


def test_a_program_s_content_manager_is_handed_poop_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _UPPER + (
        "m = Email.message.EmailMessage()\n"
        'm.set_content("hey", content_manager=Upper())\n'
        'm.get("X-Set").print()\n'
        "m.get_content(content_manager=Upper()).print()\n"
        "q = Email.policy.default.clone(content_manager=Upper())\n"
        "m2 = Email.message.EmailMessage(policy=q)\n"
        'm2.set_content("yo")\n'
        'm2.get("X-Set").print()\n'
    )
    assert _printed(source, capsys) == "HEY\ngot text/plain\nYO\n"


def test_a_policy_s_message_factory_is_called_with_a_policy(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "p = Email.policy.default.clone(message_factory=Email.message.EmailMessage)\n"
        "p.print()\n"
        'm = Email.message_from_string("Subject: hi\\n\\nbody", policy=p)\n'
        'm.get("Subject").print()\n'
        "m.is_instance(Email.message.EmailMessage).print()\n"
    )
    assert _printed(source, capsys) == (
        "EmailPolicy(message_factory=<class 'EmailMessage'>)\nhi\nTrue\n"
    )


def test_a_policy_s_header_factory_is_handed_strs(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "h = Email.policy.default.clone(header_factory=lambda name, value: "
        '(name + ": " + value).upper())\n'
        'Email.message_from_string("Subject: hi\\n\\nbody", policy=h)'
        '.get("Subject").print()\n'
    )
    assert _printed(source, capsys) == "SUBJECT: HI\n"


def test_a_date_time_is_a_date_header_s_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "m = Email.message.EmailMessage()\n"
        'm.at_put("Date", DateTime(2026, 1, 1, 10, 0, tzinfo=TimeZone.utc))\n'
        'm.at("Date").print()\n'
        'm.as_string().startswith("Date: Thu, 01 Jan 2026 10:00:00 +0000").print()\n'
    )
    assert _printed(source, capsys) == "Thu, 01 Jan 2026 10:00:00 +0000\nTrue\n"


def test_compat32_keeps_a_policy_set_as_a_header_as_itself(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Python's `compat32` stores a header's value as it is given, and so does
    # the mirror: the policy comes back as the same policy, not as its text.
    source = (
        "m = Email.message.Message()\n"
        'm.at_put("X-Policy", Email.policy.SMTP)\n'
        '(m.at("X-Policy") == Email.policy.SMTP).print()\n'
        'm.at("X-Policy").linesep.repr().print()\n'
    )
    assert _printed(source, capsys) == "True\n'\\r\\n'\n"


def test_deleting_a_header_from_python_removes_every_copy() -> None:
    # `del m["X"]` is Python's protocol: a program's `del` of a subscript is
    # refused and its dunders are forbidden, so only Python code sends it.
    message = EmailMessage()
    message.at_put(Str("X-Tag"), Str("a"))
    message.at_put(Str("X-Tag"), Str("b"))
    message.at_put(Str("Subject"), Str("kept"))
    del message["X-Tag"]
    assert message._native.get_all("X-Tag") is None
    assert message._native["Subject"] == "kept"


def test_pop_removes_every_header_of_a_name(capsys: pytest.CaptureFixture[str]) -> None:
    # `del msg[name]`, which `no_subscript` refuses and names `pop` for (ADR 282).
    source = (
        "m = Email.message.EmailMessage()\n"
        "m.add_header('X-Tag', 'a')\n"
        "m.add_header('X-Tag', 'b')\n"
        "m.at_put('Subject', 'hi')\n"
        "m.pop('X-Tag').print()\n"
        "m.keys().print()\n"
        "m.pop('Nope').print()\n"
        "m.pop('Nope', 'd').print()\n"
    )
    assert _printed(source, capsys) == "a\nSubject\nNone\nd\n"


def test_pop_refuses_a_name_that_is_not_a_str(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "m = Email.message.EmailMessage()\n"
        "Try(lambda: m.pop(5)).except_(TypeError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == "#pop's name must be a str, got an int\n"


@pytest.mark.parametrize(
    "send",
    [
        "Email.message_from_string(raw, Mail)",
        "Email.message_from_bytes(raw.encode(), Mail)",
        "Email.message_from_file(Io.StringIO(raw), Mail)",
        "Email.message_from_binary_file(Io.BytesIO(raw.encode()), Mail)",
        "Email.parser.Parser(Mail).parsestr(raw)",
        "Email.parser.BytesParser(Mail, policy=Email.policy.default)"
        ".parsebytes(raw.encode())",
    ],
)
def test_a_parser_makes_each_message_of_the_class_given(
    send: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"""
class Mail(Email.message.EmailMessage):
    def __init__(self, policy=None):
        super().__init__(policy)
        self.note = "n"

raw = "Subject: x\\nContent-Type: multipart/mixed; boundary=B\\n\\n--B\\n\\na\\n--B--\\n"
made = {send}
(made.note, made.at("Subject"), made.get_payload(0).note).repr().print()
"""
    assert _printed(source, capsys) == "('n', 'x', 'n')\n"


def test_a_parsers_class_of_the_wrong_kind_is_refused() -> None:
    assert "#message_from_string expects a block" in _refusal(
        'Email.message_from_string("a: b", 5)'
    )
