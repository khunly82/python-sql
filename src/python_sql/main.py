import os

import sqlalchemy
from dotenv import load_dotenv
from sqlalchemy import orm

load_dotenv()

engine = sqlalchemy.create_engine(url=os.getenv('DB_URL'), echo=True)
session = orm.sessionmaker(bind=engine)()


def main():
    # stmt = sqlalchemy.text('SELECT * FROM pokemon')
    stmt = (
        sqlalchemy.select(Pokemon)
            .options(
                # ajouter de manière explicite la jointure dans la requète
                orm.joinedload(Pokemon.type1_entity), 
                orm.joinedload(Pokemon.type2_entity)
        )

    )
    pokemons = session.scalars(stmt).all()
    for p in pokemons:
        print(p.nom)
        print(p.type1_entity)
        print(p.type2_entity)

class Base(orm.DeclarativeBase): pass

class Pokemon(Base):
    __tablename__ = 'pokemon'
    numero: orm.Mapped[int] = orm.mapped_column(primary_key=True)
    nom: orm.Mapped[str] = orm.mapped_column()
    type1: orm.Mapped[int] = orm.mapped_column(sqlalchemy.ForeignKey('type.id'))
    type2: orm.Mapped[int|None] = orm.mapped_column(sqlalchemy.ForeignKey('type.id'))
    type1_entity: orm.Mapped[PokemonType] = orm.relationship(foreign_keys=[type1])
    type2_entity: orm.Mapped[PokemonType|None] = orm.relationship(foreign_keys=[type2])

class PokemonType(Base):
    __tablename__ = 'type'
    id: orm.Mapped[int] = orm.mapped_column(primary_key=True)
    nom: orm.Mapped[str] = orm.mapped_column()

    def __str__(self):
        return self.nom