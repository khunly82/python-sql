import sqlalchemy
from sqlalchemy import orm

from python_sql.models.base import Base
from python_sql.models.pokemon_type import PokemonType


class Pokemon(Base):
    __tablename__ = 'pokemon'
    numero: orm.Mapped[int] = orm.mapped_column(primary_key=True)
    nom: orm.Mapped[str] = orm.mapped_column()
    type1: orm.Mapped[int] = orm.mapped_column(sqlalchemy.ForeignKey('type.id'))
    type2: orm.Mapped[int|None] = orm.mapped_column(sqlalchemy.ForeignKey('type.id'))

    type1_entity: orm.Mapped[PokemonType] = orm.relationship(foreign_keys=[type1])
    type2_entity: orm.Mapped[PokemonType|None] = orm.relationship(foreign_keys=[type2])