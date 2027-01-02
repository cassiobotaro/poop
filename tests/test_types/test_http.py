import http

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types.http_status import HTTPMethod, HTTPStatus


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def test_http_status_holds_every_member_of_python_s() -> None:
    # A status a later Python adds is a member here without a change.
    assert list(HTTPStatus.__members__) == list(http.HTTPStatus.__members__)


def test_http_method_holds_every_member_of_python_s() -> None:
    assert list(HTTPMethod.__members__) == list(http.HTTPMethod.__members__)


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("HTTPStatus.name()", "HTTPStatus"),
        ("HTTPMethod.name()", "HTTPMethod"),
        ("HTTPStatus.OK", "200"),
        ("HTTPStatus.OK.repr()", "HTTPStatus.OK"),
        ("HTTPStatus.OK.value", "200"),
        ("HTTPStatus.OK.name", "OK"),
        ("HTTPStatus.OK.phrase", "OK"),
        ("HTTPStatus.NOT_FOUND.description", "Nothing matches the given URI"),
        ("HTTPStatus(404).name", "NOT_FOUND"),
        ("HTTPStatus.REQUEST_URI_TOO_LONG.name", "URI_TOO_LONG"),
        ("HTTPStatus.CONTINUE.is_informational", "True"),
        ("HTTPStatus.CREATED.is_success", "True"),
        ("HTTPStatus.FOUND.is_redirection", "True"),
        ("HTTPStatus.IM_A_TEAPOT.is_client_error", "True"),
        ("HTTPStatus.BAD_GATEWAY.is_server_error", "True"),
        ("HTTPStatus.OK.is_server_error", "False"),
        ("HTTPStatus.OK == 200", "True"),
        ("HTTPStatus.OK + 1", "201"),
        ("HTTPStatus.OK.class_name()", "HTTPStatus"),
        ("HTTPStatus.len()", "62"),
        ("HTTPStatus.contains(HTTPStatus.OK)", "True"),
        ("HTTPStatus.includes(HTTPStatus.OK)", "True"),
        ("HTTPMethod.GET", "GET"),
        ("HTTPMethod.GET.description", "Retrieve the target."),
        ('HTTPMethod("POST").name', "POST"),
        ("HTTPMethod.PATCH.lower()", "patch"),
        ('HTTPMethod.GET == "GET"', "True"),
    ],
)
def test_a_member_answers_what_python_s_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{printed}\n"


def test_a_status_no_member_holds_is_a_value_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(
            "Try(lambda: HTTPStatus(999))"
            ".except_(ValueError, lambda e: e.message().print()).run()",
            capsys,
        )
        == "999 is not a valid HTTPStatus\n"
    )


def test_an_attribute_is_read_only() -> None:
    with pytest.raises(ExecutionError):
        Interpreter().run_source('HTTPStatus.OK.phrase = "Fine"')


@pytest.mark.parametrize("name", ["HTTPStatus", "HTTPMethod"])
def test_the_names_cannot_be_shadowed(name: str) -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source(f"{name} = 1")


def test_the_replies_are_kept_by_status(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
for_client = Http.client.responses
for_server = Http.server.BaseHTTPRequestHandler.responses
[for_client, for_server].do(
    lambda replies: replies.keys().iter().next().is_identical(HTTPStatus.CONTINUE).print()
)
for_client.at(404).print()
for_server.at(HTTPStatus.NOT_FOUND).at(0).print()
"""
    assert _printed(source, capsys) == "True\nTrue\nNot Found\nNot Found\n"
