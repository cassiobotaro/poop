"""The mirrors under their own names.

A call site reads `raise mirrors.TypeError(…)`, not
`raise MIRRORS["TypeError"](…)`: a string key into a module-level dict is how a
registry is read, not how an exception is raised, and its `Literal` key is one
the checker verifies but a reader cannot complete. The mirrors are classes
with fixed names, built once at import, and nothing about them is dynamic
after that — so each is bound here under its own name, once `exceptions` has
built the table.

Every name below *is* POOP's `TypeError`, `ValueError` and so on: the
builtin's name, shadowed on purpose, which is why `A001` is off for this one
module. `MIRRORS` stays for the two readers that are table-shaped —
`poop_class_of`, and the `_at.py` helpers that take a `MirrorName`.
"""

from poop.types.exceptions import MIRRORS

# startup: loads asyncio
lazy from poop.types.cancelled import CancelledError  # noqa: F401

BaseException = MIRRORS["BaseException"]
Exception = MIRRORS["Exception"]
ArithmeticError = MIRRORS["ArithmeticError"]
LookupError = MIRRORS["LookupError"]
ZeroDivisionError = MIRRORS["ZeroDivisionError"]
OverflowError = MIRRORS["OverflowError"]
IndexError = MIRRORS["IndexError"]
KeyError = MIRRORS["KeyError"]
AttributeError = MIRRORS["AttributeError"]
NameError = MIRRORS["NameError"]
UnboundLocalError = MIRRORS["UnboundLocalError"]
TypeError = MIRRORS["TypeError"]
ValueError = MIRRORS["ValueError"]
UnicodeError = MIRRORS["UnicodeError"]
UnicodeEncodeError = MIRRORS["UnicodeEncodeError"]
UnicodeDecodeError = MIRRORS["UnicodeDecodeError"]
UnicodeTranslateError = MIRRORS["UnicodeTranslateError"]
RuntimeError = MIRRORS["RuntimeError"]
NotImplementedError = MIRRORS["NotImplementedError"]
RecursionError = MIRRORS["RecursionError"]
AssertionError = MIRRORS["AssertionError"]
StopIteration = MIRRORS["StopIteration"]
EOFError = MIRRORS["EOFError"]
ImportError = MIRRORS["ImportError"]
ModuleNotFoundError = MIRRORS["ModuleNotFoundError"]
ImportCycleError = MIRRORS["ImportCycleError"]
MemoryError = MIRRORS["MemoryError"]
BufferError = MIRRORS["BufferError"]
ReferenceError = MIRRORS["ReferenceError"]
OSError = MIRRORS["OSError"]
TimeoutError = MIRRORS["TimeoutError"]
FileNotFoundError = MIRRORS["FileNotFoundError"]
FileExistsError = MIRRORS["FileExistsError"]
PermissionError = MIRRORS["PermissionError"]
IsADirectoryError = MIRRORS["IsADirectoryError"]
NotADirectoryError = MIRRORS["NotADirectoryError"]
BlockingIOError = MIRRORS["BlockingIOError"]
ChildProcessError = MIRRORS["ChildProcessError"]
ConnectionError = MIRRORS["ConnectionError"]
BrokenPipeError = MIRRORS["BrokenPipeError"]
ConnectionAbortedError = MIRRORS["ConnectionAbortedError"]
ConnectionRefusedError = MIRRORS["ConnectionRefusedError"]
ConnectionResetError = MIRRORS["ConnectionResetError"]
InterruptedError = MIRRORS["InterruptedError"]
ProcessLookupError = MIRRORS["ProcessLookupError"]
SystemExit = MIRRORS["SystemExit"]
KeyboardInterrupt = MIRRORS["KeyboardInterrupt"]
Warning = MIRRORS["Warning"]
UserWarning = MIRRORS["UserWarning"]
DeprecationWarning = MIRRORS["DeprecationWarning"]
PendingDeprecationWarning = MIRRORS["PendingDeprecationWarning"]
SyntaxWarning = MIRRORS["SyntaxWarning"]
RuntimeWarning = MIRRORS["RuntimeWarning"]
FutureWarning = MIRRORS["FutureWarning"]
ImportWarning = MIRRORS["ImportWarning"]
UnicodeWarning = MIRRORS["UnicodeWarning"]
BytesWarning = MIRRORS["BytesWarning"]
ResourceWarning = MIRRORS["ResourceWarning"]
EncodingWarning = MIRRORS["EncodingWarning"]
BaseExceptionGroup = MIRRORS["BaseExceptionGroup"]
ExceptionGroup = MIRRORS["ExceptionGroup"]
StopAsyncIteration = MIRRORS["StopAsyncIteration"]
