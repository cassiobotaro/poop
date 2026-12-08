from poop.validators._call_name import CallNameValidator


class NoOpenValidator(CallNameValidator):
    forbidden = frozenset({"open"})
    message = 'open() is forbidden — a path opens a file, as in Path("data.txt").open()'
