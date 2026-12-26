import mailbox
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.mailbox_ import Mailbox

if TYPE_CHECKING:
    from pathlib import Path

# Python's Babyl reads back a message it wrote only after reopening, and its
# labels as bytes, so neither has a POOP form (ADR 183).
_LEFT_OUT = {"Babyl", "BabylMessage"}

_TEXT = "From: ana@example.com\\nSubject: hi\\n\\nhello\\n"


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(
    kind: str, send: str, capsys: pytest.CaptureFixture[str], setup: str = ""
) -> str:
    return _printed(
        setup
        + f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


@pytest.fixture
def inbox(tmp_path: Path) -> str:
    """An mbox holding one message, key 0, opened as `box`."""
    path = str(tmp_path / "inbox")
    box = mailbox.mbox(path)
    box.add("From: ana@example.com\nSubject: hi\n\nhello\n")
    box.close()
    return f"box = Mailbox.mbox({path!r})\n"


@pytest.fixture
def maildir(tmp_path: Path) -> str:
    """An empty Maildir opened as `md`, with one message added as `key`."""
    path = str(tmp_path / "md")
    return f'md = Mailbox.Maildir({path!r})\nkey = md.add("{_TEXT}")\n'


# --- the module ------------------------------------------------------------------


def test_mailbox_mirrors_mailbox_s_all_but_babyl() -> None:
    mirrored = {name for name in vars(Mailbox) if is_message(name)}
    assert mirrored == set(mailbox.__all__) - _LEFT_OUT


def test_mailbox_is_named_mailbox(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Mailbox.name().print()", capsys) == "Mailbox\n"


def test_mailbox_has_no_instances() -> None:
    assert _refusal("Mailbox()") == (
        "TypeError: Mailbox has no instances — send its types to the class, "
        'as in Mailbox.mbox("inbox") (line 1)'
    )


def test_the_base_mailbox_has_no_constructor() -> None:
    assert _refusal('Mailbox.Mailbox("x")') == (
        "TypeError: Mailbox.Mailbox has no constructor — open one of its "
        'formats, as in Mailbox.mbox("inbox") (line 1)'
    )


def test_mailbox_s_errors_are_reachable(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Mailbox.NoSuchMailboxError.superclass().name().print()\n"
        "Mailbox.FormatError.superclass().name().print()\n"
        "Mailbox.Error.superclass().name().print()\n"
    )
    assert _printed(source, capsys) == "Error\nError\nException\n"


# --- mbox ------------------------------------------------------------------------


def test_an_mbox_reads_what_python_wrote(
    inbox: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = inbox + (
        'box.at(0).at("Subject").print()\n'
        "box.at(0).class_().name().print()\n"
        "box.len().print()\n"
        "box.keys().print()\n"
        "box.includes(0).print()\n"
        "box.includes(5).print()\n"
        'box.includes("a").print()\n'
    )
    assert _printed(source, capsys) == "hi\nmboxMessage\n1\n0\nTrue\nFalse\nFalse\n"


def test_python_reads_what_an_mbox_wrote(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "out")
    source = (
        f"box = Mailbox.mbox({path!r})\n"
        f'box.add("{_TEXT}").print()\n'
        'box.add(b"Subject: two\\n\\nb\\n").print()\n'
        "m = Email.message.EmailMessage()\n"
        'm.at_put("Subject", "three")\n'
        "box.add(m).print()\n"
        "box.close()\n"
    )
    assert _printed(source, capsys) == "0\n1\n2\n"
    assert [m["Subject"] for m in mailbox.mbox(path)] == ["hi", "two", "three"]


def test_an_mbox_is_a_collection_of_messages(
    inbox: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = inbox + (
        'box.add("Subject: two\\n\\nb\\n")\n'
        'list(box.map(lambda m: m.at("Subject"))).print()\n'
        'list(box.values().map(lambda m: m.at("Subject"))).print()\n'
        "list(box.items().map(lambda kv: kv.at(0))).print()\n"
        "list(box.iterkeys()).print()\n"
        'list(box.itervalues().map(lambda m: m.at("Subject"))).print()\n'
        "list(box.iteritems().map(lambda kv: kv.at(0))).print()\n"
    )
    assert _printed(source, capsys) == ("hi two\nhi two\n0 1\n0 1\nhi two\n0 1\n")


def test_an_mbox_answers_its_text_and_bytes(
    inbox: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = inbox + (
        "box.get_string(0).startswith('From: ana').print()\n"
        "box.get_string(0, from_=True).startswith('From ').print()\n"
        "box.get_bytes(0).startswith(b'From: ana').print()\n"
        "box.get_bytes(0, True).startswith(b'From ').print()\n"
        'box.get_message(0).at("Subject").print()\n'
    )
    assert _printed(source, capsys) == "True\nTrue\nTrue\nTrue\nhi\n"


def test_a_message_is_added_from_a_bytearray(
    inbox: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = inbox + (
        'key = box.add(bytearray(b"Subject: raw\\n\\nbody\\n"))\n'
        "key.print()\n"
        'box.at(key).at("Subject").print()\n'
        "box.get_bytes(key).endswith(b'body\\n').print()\n"
    )
    assert _printed(source, capsys) == "1\nraw\nTrue\n"


def test_a_message_s_flags_are_kept_by_at_put(
    inbox: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = inbox + (
        "m = box.at(0)\n"
        'm.set_flags("RO")\n'
        'm.add_flag("D")\n'
        'm.remove_flag("O")\n'
        "box.at_put(0, m).class_().name().print()\n"
        "box.flush()\n"
        "box.at(0).get_flags().print()\n"
    )
    assert _printed(source, capsys) == "mboxMessage\nRD\n"


def test_get_pop_and_popitem(inbox: str, capsys: pytest.CaptureFixture[str]) -> None:
    source = inbox + (
        "box.get(7).print()\n"
        'box.get(7, "none").print()\n'
        'box.get(0).at("Subject").print()\n'
        'box.pop(7, "gone").print()\n'
        "box.pop(7).print()\n"
        'box.add("Subject: two\\n\\nb\\n")\n'
        'box.pop(1).at("Subject").print()\n'
        'box.popitem().at(1).at("Subject").print()\n'
        "box.len().print()\n"
    )
    assert _printed(source, capsys) == "None\nnone\nhi\ngone\nNone\ntwo\nhi\n0\n"


def test_popitem_on_an_empty_mailbox(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "empty")
    out = _caught("KeyError", f"Mailbox.mbox({path!r}).popitem()", capsys)
    assert out == "mbox is empty\n" or "mbox" in out


def test_remove_discard_and_clear(
    inbox: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = inbox + (
        'box.add("Subject: two\\n\\nb\\n")\n'
        'box.add("Subject: three\\n\\nc\\n")\n'
        "box.remove(0).print()\n"
        "box.discard(0).print()\n"
        "box.keys().print()\n"
        "box.clear().print()\n"
        "box.len().print()\n"
    )
    assert _printed(source, capsys) == "None\nNone\n1 2\nNone\n0\n"


def test_update_takes_a_dict_pairs_or_a_mailbox(
    inbox: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    other = str(tmp_path / "other")
    source = inbox + (
        'box.update({0: "Subject: d\\n\\nx\\n"})\n'
        'box.at(0).at("Subject").print()\n'
        'box.update([(0, "Subject: p\\n\\nx\\n")])\n'
        'box.at(0).at("Subject").print()\n'
        f"o = Mailbox.mbox({other!r})\n"
        'o.add("Subject: m\\n\\nx\\n")\n'
        "box.update(o)\n"
        'box.at(0).at("Subject").print()\n'
    )
    assert _printed(source, capsys) == "d\np\nm\n"


def test_lock_unlock_and_close(inbox: str, capsys: pytest.CaptureFixture[str]) -> None:
    source = inbox + "box.lock().print()\nbox.unlock().print()\nbox.close().print()\n"
    assert _printed(source, capsys) == "None\nNone\nNone\n"


def test_a_mailbox_prints_its_path(
    inbox: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(inbox + "box.print()\n", capsys).startswith("<mbox '")


def test_a_factory_picks_the_message_type(
    inbox: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = inbox.replace(")\n", ", Mailbox.MaildirMessage)\n") + (
        "list(box.map(lambda m: m.class_().name())).print()\n"
        "box.at(0).class_().name().print()\n"
    )
    assert _printed(source, capsys) == "MaildirMessage\nMaildirMessage\n"


# --- refusals --------------------------------------------------------------------


def test_a_missing_key(inbox: str, capsys: pytest.CaptureFixture[str]) -> None:
    for send in (
        "box.at(9)",
        "box.remove(9)",
        "box.get_string(9)",
        "box.get_bytes(9)",
        "box.at_put(9, 'x')",
    ):
        assert _caught("KeyError", send, capsys, inbox) == "mbox has no key 9\n"


def test_a_wrong_key(inbox: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught("TypeError", 'box.at("a")', capsys, inbox) == (
        "#at's key must be an int, got a str\n"
    )
    assert _caught("TypeError", "box.at(True)", capsys, inbox) == (
        "#at's key must be an int, got a bool\n"
    )


def test_a_wrong_message(inbox: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught("TypeError", "box.add(1)", capsys, inbox) == (
        "#add's message must be a message, a str or a bytes, got an int\n"
    )


def test_a_wrong_path_factory_or_create(capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught("TypeError", "Mailbox.mbox(1)", capsys) == (
        "#mbox expects a str or a path, got an int\n"
    )
    assert _caught("TypeError", 'Mailbox.mbox("x", 1)', capsys) == (
        "#mbox's factory must be one of Mailbox's message types, "
        "as Mailbox.mboxMessage, got an int\n"
    )
    assert _caught("TypeError", 'Mailbox.mbox("x", None, "yes")', capsys) == (
        "#mbox's create must be a bool, got a str\n"
    )


def test_a_wrong_update(inbox: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught("TypeError", "box.update(1)", capsys, inbox) == (
        "#update's arg must be a mailbox, a dict or a collection of pairs, got an int\n"
    )
    assert _caught("TypeError", "box.update([1])", capsys, inbox) == (
        "#update's arg must hold (key, message) pairs, got an int\n"
    )


def test_a_missing_mailbox(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = str(tmp_path / "nope")
    out = _caught(
        "Mailbox.NoSuchMailboxError", f"Mailbox.mbox({path!r}, None, False)", capsys
    )
    assert out == f"{path}\n"
    assert _caught("Mailbox.Error", f"Mailbox.Maildir({path!r}, create=False)", capsys)


def test_a_disk_failure_is_an_os_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "file"
    path.write_text("x", encoding="utf-8")
    out = _caught("OSError", f"Mailbox.MH({str(path / 'sub')!r})", capsys)
    assert "Not a directory" in out


# --- Maildir ---------------------------------------------------------------------


def test_a_maildir_keys_by_str(
    maildir: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = maildir + (
        "key.class_().name().print()\n"
        'md.at(key).at("Subject").print()\n'
        "md.at(key).class_().name().print()\n"
        "list(md.keys().map(lambda k: k == key)).print()\n"
        "md.includes(key).print()\n"
        "md.includes(1).print()\n"
    )
    assert _printed(source, capsys) == "str\nhi\nMaildirMessage\nTrue\nTrue\nFalse\n"


def test_a_maildir_refuses_an_int_key(
    maildir: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", "md.at(1)", capsys, maildir) == (
        "#at's key must be a str, got an int\n"
    )


def test_a_maildir_changes_flags_and_info_by_key(
    maildir: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = maildir + (
        'md.set_flags(key, "RS")\n'
        'md.add_flag(key, "T")\n'
        'md.remove_flag(key, "R")\n'
        "md.get_flags(key).print()\n"
        'md.set_info(key, "2,F")\n'
        "md.get_info(key).print()\n"
        "md.clean().print()\n"
    )
    assert _printed(source, capsys) == "ST\n2,F\nNone\n"


def test_a_maildir_s_flag_on_a_missing_key(
    maildir: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = maildir + (
        'Try(lambda: md.add_flag("zz", "S"))'
        ".except_(KeyError, lambda e: e.message().print()).run()\n"
        'Try(lambda: md.get_flags("zz"))'
        ".except_(KeyError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == "Maildir has no key 'zz'\n" * 2


def test_a_maildir_has_folders(
    maildir: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = maildir + (
        'w = md.add_folder("work")\n'
        "w.class_().name().print()\n"
        "md.list_folders().print()\n"
        'md.get_folder("work").len().print()\n'
        'w.add("Subject: w\\n\\nx\\n")\n'
        'Try(lambda: md.remove_folder("work"))'
        ".except_(Mailbox.NotEmptyError, lambda e: e.message().print()).run()\n"
        "w.clear()\n"
        'md.remove_folder("work").print()\n'
        "md.list_folders().len().print()\n"
    )
    assert _printed(source, capsys) == (
        "Maildir\nwork\n0\nFolder contains message(s): work\nNone\n0\n"
    )


def test_a_maildir_message(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        f'm = Mailbox.MaildirMessage("{_TEXT}")\n'
        "m.get_subdir().print()\n"
        'm.set_subdir("cur")\n'
        "m.get_subdir().print()\n"
        "m.set_date(10)\n"
        "m.get_date().print()\n"
        'm.set_info("2,S")\n'
        "m.get_info().print()\n"
        "m.get_flags().print()\n"
    )
    assert _printed(source, capsys) == "new\ncur\n10.0\n2,S\nS\n"


def test_a_maildir_message_refusals(capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught(
        "ValueError", 'Mailbox.MaildirMessage().set_subdir("old")', capsys
    ) == ("subdir must be 'new' or 'cur': old\n")
    assert _caught("TypeError", 'Mailbox.MaildirMessage().set_date("x")', capsys) == (
        "#set_date's date must be a number, got a str\n"
    )
    assert _caught("TypeError", "Mailbox.MaildirMessage().set_flags(1)", capsys) == (
        "#set_flags's flags must be a str, got an int\n"
    )


# --- the other formats -----------------------------------------------------------


def test_an_mh_mailbox_has_sequences(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "mh")
    source = (
        f"mh = Mailbox.MH({path!r})\n"
        f'k = mh.add("{_TEXT}")\n'
        'mh.set_sequences({"unseen": [k]})\n'
        "mh.get_sequences().print()\n"
        "mh.at(k).get_sequences().print()\n"
        "mh.at(k).class_().name().print()\n"
        "mh.pack().print()\n"
        'mh.add_folder("a").class_().name().print()\n'
    )
    assert _printed(source, capsys) == (
        "{'unseen': [1]}\nunseen\nMHMessage\nNone\nMH\n"
    )


def test_mh_sequence_refusals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "mh")
    mh = f"Mailbox.MH({path!r})"
    assert _caught("TypeError", f"{mh}.set_sequences(1)", capsys) == (
        "#set_sequences's sequences must be a dict, got an int\n"
    )
    assert _caught("TypeError", f'{mh}.set_sequences({{"a": 1}})', capsys) == (
        "#set_sequences's keys must be a collection of int, got an int\n"
    )


def test_an_mh_message(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "m = Mailbox.MHMessage()\n"
        'm.set_sequences(["a", "b"])\n'
        'm.add_sequence("c")\n'
        'm.remove_sequence("a")\n'
        "m.get_sequences().print()\n"
    )
    assert _printed(source, capsys) == "b c\n"
    assert _caught("TypeError", 'Mailbox.MHMessage().set_sequences("a")', capsys) == (
        "#set_sequences's sequences must be a collection of str, got a str\n"
    )


def test_an_mmdf_mailbox_and_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(tmp_path / "mmdf")
    source = (
        f"box = Mailbox.MMDF({path!r})\n"
        f'm = Mailbox.MMDFMessage("{_TEXT}")\n'
        'm.set_from("ana@example.com")\n'
        "m.get_from().print()\n"
        'm.set_from("bia@example.com", (2026, 12, 8, 0, 0, 0, 1, 342, 0))\n'
        "m.get_from().print()\n"
        'm.set_from("caio@example.com", True)\n'
        'm.get_from().startswith("caio").print()\n'
        "k = box.add(m)\n"
        "box.at(k).class_().name().print()\n"
        "box.get_string(k, True).startswith('From ').print()\n"
    )
    assert _printed(source, capsys) == (
        "ana@example.com\n"
        "bia@example.com Tue Dec  8 00:00:00 2026\n"
        "True\nMMDFMessage\nTrue\n"
    )


def test_set_from_refuses_a_wrong_time(capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught(
        "TypeError", 'Mailbox.mboxMessage().set_from("a", "now")', capsys
    ) == ("#set_from's time_ must be a time tuple or True, got a str\n")
    assert _caught(
        "TypeError", 'Mailbox.mboxMessage().set_from("a", False)', capsys
    ) == ("#set_from's time_ must be a time tuple or True, got a bool\n")


def test_a_message_converts_between_formats(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        f'm = Mailbox.MaildirMessage("{_TEXT}")\n'
        'm.set_flags("RS")\n'
        "o = Mailbox.mboxMessage(m)\n"
        "o.get_flags().print()\n"
        "Mailbox.Message().is_multipart().print()\n"
        'Mailbox.Message(b"Subject: b\\n\\n").at("Subject").print()\n'
    )
    assert _printed(source, capsys) == "RA\nFalse\nb\n"
    assert _caught("TypeError", "Mailbox.Message(1)", capsys) == (
        "#Message's message must be a message, a str or a bytes, got an int\n"
    )
