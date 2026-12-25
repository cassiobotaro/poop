"""`Sqlite3`, once a connection's `text_factory` answers the `str` a program names.

The alias a program writes is built here, in the transformers, which the types
do not import, so the module that hands it over is the one `_injected` names.
"""

from poop.transformers.string import StrTransformer
from poop.types.sqlite3_ import Sqlite3, default_text_factory

__all__ = ["Sqlite3"]

default_text_factory[0] = StrTransformer.BINDINGS["_poop_str_cls"]
