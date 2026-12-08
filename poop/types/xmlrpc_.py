"""`Xmlrpc`, the injected class holding Python's `xmlrpc.client` and `xmlrpc.server`.

Its modules are attributes, as `Http`'s are
(`doc/adr/0256-xmlrpc-is-an-injected-class-holding-client-and-server.md`).
"""

from typing import Never, final

from poop.types import mirrors
from poop.types.object import Object
from poop.types.xmlrpc_client import ClientModule
from poop.types.xmlrpc_server import ServerModule


@final
class Xmlrpc(Object, name="Xmlrpc"):
    """Python's `xmlrpc` package, as a class: `Xmlrpc.client.ServerProxy(uri)`."""

    __slots__ = ()

    client = ClientModule
    server = ServerModule

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Xmlrpc has no instances — send its modules' classes messages, "
            'as in Xmlrpc.client.ServerProxy("http://localhost:8000")'
        )
