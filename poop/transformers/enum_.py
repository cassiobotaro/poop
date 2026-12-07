from poop.types.enum_ import Enum, Flag, IntEnum, IntFlag, StrEnum, auto

NAMESPACE: dict[str, object] = {
    "Enum": Enum,
    "IntEnum": IntEnum,
    "StrEnum": StrEnum,
    "Flag": Flag,
    "IntFlag": IntFlag,
    "auto": auto,
}
