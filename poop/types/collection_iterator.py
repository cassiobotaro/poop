from typing import final

from poop.types._iterator_base import _IteratorBase
from poop.types.object import Object


@final
class CollectionIterator(
    _IteratorBase[Object], name="collection_iterator", iterating="the collection"
):
    """What `iter` answers for a collection with no iterator type of its own."""

    __slots__ = ()
