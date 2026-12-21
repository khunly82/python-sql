from sqlalchemy import orm

from python_sql.models.base import Base


class PokemonType(Base):
    __tablename__ = 'type'
    id: orm.Mapped[int] = orm.mapped_column(primary_key=True)
    nom: orm.Mapped[str] = orm.mapped_column()

    def __str__(self):
        return self.nom