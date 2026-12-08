from poop.transformers.string import StrTransformer
from poop.types.sqlite3_ import Sqlite3, default_text_factory

# A connection's `text_factory` answers the `str` a program names.
default_text_factory[0] = StrTransformer.BINDINGS["_poop_str_cls"]

NAMESPACE: dict[str, object] = {"Sqlite3": Sqlite3}
