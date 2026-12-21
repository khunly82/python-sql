from enum import IntFlag

from sqlalchemy import Integer
from sqlalchemy.types import TypeDecorator


class FlagType(TypeDecorator):
    """Stocke un IntFlag sous forme d'entier (masque de bits)."""
    impl = Integer
    cache_ok = True

    def __init__(self, flag_cls: type[IntFlag], *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.flag_cls = flag_cls

    def process_bind_param(self, value, dialect):
        return None if value is None else int(value)

    def process_result_value(self, value: int|None, dialect):
        return None if value is None else self.flag_cls(value)