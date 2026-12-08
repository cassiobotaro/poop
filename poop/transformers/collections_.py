from poop.types.chain_map import ChainMap
from poop.types.counter import Counter
from poop.types.default_dict import DefaultDict
from poop.types.deque import Deque
from poop.types.named_tuple import namedtuple
from poop.types.ordered_dict import OrderedDict

NAMESPACE: dict[str, object] = {
    "Counter": Counter,
    "deque": Deque,
    "defaultdict": DefaultDict,
    "OrderedDict": OrderedDict,
    "namedtuple": namedtuple,
    "ChainMap": ChainMap,
}
