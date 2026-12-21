from enum import IntFlag, auto

from sqlalchemy import orm

from python_sql.models.base import Base
from python_sql.models.flag_type import FlagType
from python_sql.models.pokemon import Pokemon


class Dresseur(Base):
    class Badge(IntFlag):
        Roche = auto()
        Cascade = auto()
        Foudre = auto()
        Prisme = auto()
        Ame = auto()
        Marais = auto()
        Volcan = auto()
        Terre = auto()

    __tablename__ = 'dresseur'
    id: orm.Mapped[int] = orm.mapped_column(primary_key=True, autoincrement=True)
    nom: orm.Mapped[str] = orm.mapped_column()
    badges: orm.Mapped[Badge] = orm.mapped_column(FlagType(Badge))

    pokemons: orm.Mapped[list[Pokemon]] = orm.relationship(secondary='pokemon_dresseur')
