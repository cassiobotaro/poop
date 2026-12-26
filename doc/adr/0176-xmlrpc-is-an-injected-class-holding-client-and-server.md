# 176. Xmlrpc is an injected class holding client and server

Date: 2026-12-08

## Status

Accepted

Amended by [210. A proxy answers no private name as a remote method](0210-a-proxy-answers-no-private-name-as-a-remote-method.md)

Amended by [211. Shutdown is refused where it would wait forever](0211-shutdown-is-refused-where-it-would-wait-forever.md)

Amended by [318. An exception Python builds from its parts is built from them](0318-an-exception-python-builds-from-its-parts-is-built-from-them.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

A Python program calls a remote procedure over XML-RPC with `xmlrpc.client.ServerProxy`, and serves one with `xmlrpc.server.SimpleXMLRPCServer`. `import xmlrpc` is refused (ADR 9). The project owner chose network access as in Python (ADR 139), and asked for more modules.

`xmlrpc` is a package of two modules, as `http` is; ADR 140 made `Http` a class whose modules are attributes. A `ServerProxy` answers any attribute by building a remote method of that name, through `__getattr__`: in POOP, a message the receiver does not understand reaches `does_not_understand`, Smalltalk's `doesNotUnderstand:`, which is the same proxy. A `MultiCall` records calls the same way and answers an iterator over their results.

XML-RPC marshals ints, floats, booleans, strings, lists, tuples, dicts and `None`, plus two types of its own, `DateTime` and `Binary`. A server calls Python functions registered by name, or the methods of a registered instance, which it reaches with `getattr`. A POOP program registers a block or a method; it has no decorators and no free functions, so a lambda has no name of its own. POOP's own messages, `print`, `class_` and the rest, are not methods a program wrote.

Python's module also holds a transport layer (`Transport`, `SafeTransport`), its parser and marshaller classes, gzip helpers, CGI handlers, a multi-path server, a dispatcher mixin and the HTML documentation generator.

## Decision

`Xmlrpc` is injected into every program beside the other injected classes. It has no instances. `Xmlrpc.client` and `Xmlrpc.server` are its attributes, each a class with no instances.

- `Xmlrpc.client.ServerProxy(uri, ..., allow_none=False, use_datetime=False, use_builtin_types=False, *, headers=(), context=None)` answers every message it does not understand with a remote method of that name, which a call sends: `proxy.add(2, 3)`. A dotted name reads as in Python: `proxy.system.listMethods()`. `transport` must be none, as `context` must (ADR 172); the URI's scheme chooses. `proxy("close")` answers the block that closes it, and `With` closes it.
- `Xmlrpc.client.MultiCall(proxy)` records calls the same way; calling it sends them and answers a `list` of their results, where Python answers an iterator.
- POOP values cross as their native twins, and what comes back is a POOP value. `Xmlrpc.client.DateTime` and `Xmlrpc.client.Binary` are POOP types, built by a program and answered by a server.
- `Error`, `Fault` (with `faultCode` and `faultString`), `ProtocolError` (with `url`, `errcode` and `errmsg`) and `ResponseError` are mirrored; a refused connection is Python's `OSError`. The error constants, `MAXINT`, `MININT`, `dumps` and `loads` are the module's; `dumps` takes a `tuple` of parameters, and `loads` answers a `(params, methodname)` tuple.
- `Xmlrpc.server.SimpleXMLRPCServer(addr, requestHandler=None, logRequests=True, allow_none=False, encoding=None, bind_and_activate=True, use_builtin_types=False)` listens as soon as it is built, as Python's does. `DocXMLRPCServer` also answers `GET` with a page documenting its methods, titled by `set_server_title`, `set_server_name` and `set_server_documentation`.
- `register_function(block, name)` registers a block; the name may be left out only for a method, which brings its own. `register_instance(obj, allow_dotted_names=False)` exposes only the public methods the program's classes define, never one whose name starts with `_` and never a message POOP gives every object. `register_introspection_functions` and `register_multicall_functions` are Python's.
- A server answers `serve_forever`, `handle_request`, `shutdown`, `server_close` and `fileno`; `server_address` and `timeout` are attributes. `With` closes it.
- A program may subclass `SimpleXMLRPCRequestHandler` or `DocXMLRPCRequestHandler` to set `rpc_paths` and `encode_threshold`, and hands the class to the server, as ADR 146 has it for HTTP.

Left out: `Transport` and `SafeTransport`, chosen by the URI; the parser and marshaller classes, `getparser`, `gzip_encode`, `gzip_decode`, `escape`, `boolean`, `Boolean`, `WRAPPERS` and the old `Server` name; the CGI handlers, `MultiPathXMLRPCServer`, `SimpleXMLRPCDispatcher`, `resolve_dotted_attribute`, `list_public_methods` and the documentation generator classes.

## Consequences

- `import xmlrpc` is answered with `import is forbidden — xmlrpc is already in scope as Xmlrpc, as in Xmlrpc.client.ServerProxy("http://localhost:8000")`. The general sentence lists `Xmlrpc`.
- A POOP program calls any XML-RPC server it can reach, and serves on any address the user running it may bind, with no guard (ADR 139).
- A remote method named like one of POOP's own messages (`print`, `class_`) is reached only through a name the proxy does not understand; `proxy.print` prints the proxy.
- An error raised inside a registered block or method reaches the caller as a `Fault`, as in Python; it does not stop the server.
- `tests/test_types/test_xmlrpc.py` holds `Xmlrpc.client` to the module's public names less those left out, and calls and serves on the loopback address.
