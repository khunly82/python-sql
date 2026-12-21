from enum import IntFlag, auto
import os

import sqlalchemy
from dotenv import load_dotenv
from sqlalchemy import orm, select

from python_sql.models.base import Base
from python_sql.models.dresseur import Dresseur
from python_sql.models.pokemon import Pokemon
from python_sql.models.pokemon_type import PokemonType

load_dotenv()

engine = sqlalchemy.create_engine(url=os.getenv('DB_URL'), echo=True)
session = orm.sessionmaker(bind=engine)()

# Modifier directement la db en fonction des models (déconseillé)
# Base.metadata.create_all(engine)


def main():
    # # chercher le premier dresseur de la db 
    # d = session.scalars(select(Dresseur)).first()
    # # chercher un pokemon ici le premier de la liste
    # p = session.scalars(select(Pokemon)).all()[0]
    # # ajouter ce pokemon au dresseur
    # d.pokemons.append(p)
    # session.commit()
    d = session.scalars(select(Dresseur)).first()
    d.nom = 'Mike'
    print(d.pokemons[0].nom)
    session.commit()



class Right(IntFlag):
    Execute = auto()
    Write = auto()
    Read = auto()

