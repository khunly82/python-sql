

from sqlalchemy import Column, ForeignKey, Table
from python_sql.models.base import Base


pokemon_dresseur = Table(
    'pokemon_dresseur',
    Base.metadata,
    Column('dresseur_id', ForeignKey('dresseur.id')),
    Column('pokemon_id', ForeignKey('pokemon.numero')),
)