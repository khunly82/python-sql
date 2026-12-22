# Cheatsheet SQLAlchemy + Alembic + PostgreSQL

# Installation

```sh
uv add sqlalchemy psycopg2-binary alembic dotenv
```

1. `sqlalchemy` : ORM (lien entre la db et les classes Python)
2. `psycopg2-binary` : driver PostgreSQL (SQLAlchemy lui délègue l'envoi du SQL)
3. `alembic` : gestion des migrations
4. `dotenv` : chargement des variables d'environnement depuis `.env`
   (s'importe avec `from dotenv import load_dotenv` ; `dotenv` installe en fait `python-dotenv`, le nom « officiel » du projet)

# Mise en place

1. Créer un fichier d'environnement (et l'ajouter au `.gitignore`)

```sh
echo DB_URL=postgresql+psycopg2://user:password@host:port/dbname > .env
```

2. Créer une classe de Base pour SQLAlchemy

```python
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass
```

3. Créer l'engine et une session

```python
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

load_dotenv()
engine = create_engine(os.getenv('DB_URL'), echo=True)  # echo=True : affiche le SQL généré

with Session(engine) as session:
    ...  # requêtes ici
```

4. Initialiser alembic

```sh
alembic init alembic
```

5. Modifier le fichier `alembic/env.py`

```python
import os
from dotenv import load_dotenv
from models import Base  # adapter au chemin de ton fichier de modèles

load_dotenv()
config = context.config

# Remplace la section sqlalchemy.url de alembic.ini
config.set_main_option('sqlalchemy.url', os.getenv('DB_URL'))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Lie alembic aux modèles : sans ça, --autogenerate ne voit rien
target_metadata = Base.metadata
```

> Tous les modèles doivent être importés (directement ou via leur module) pour être enregistrés dans `Base.metadata`.

# Création des modèles

```python
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Student(Base):
    __tablename__ = 'student'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))           # NOT NULL
    age: Mapped[int | None] = mapped_column()                # nullable
    email: Mapped[str] = mapped_column(unique=True)
```

- `Mapped[X]` = NOT NULL, `Mapped[X | None]` = nullable
- Options utiles de `mapped_column` : `primary_key`, `unique`, `nullable`, `default`, `index`

## Relation ManyToOne / OneToMany

```python
class Section(Base):
    __tablename__ = 'section'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()
    students: Mapped[list['Student']] = relationship(back_populates='section')


class Student(Base):
    # ...
    section_id: Mapped[int] = mapped_column(ForeignKey('section.id'))
    section: Mapped['Section'] = relationship(back_populates='students')
```

- La clé étrangère (`ForeignKey`) est toujours du côté « Many ».
- `back_populates` doit exister des **deux** côtés et pointer vers le nom de l'attribut opposé.
- Les guillemets (`'Section'`) servent quand la classe est définie plus bas dans le fichier.

## Relation ManyToMany

```python
from sqlalchemy import Column, ForeignKey, Table

# Table d'association : définie AVANT les classes qui l'utilisent
student_course = Table(
    'student_course',
    Base.metadata,
    Column('student_id', ForeignKey('student.id'), primary_key=True),
    Column('course_id', ForeignKey('course.id'), primary_key=True),
)

class Student(Base):
    # ...
    courses: Mapped[list['Course']] = relationship(
        secondary=student_course, back_populates='students'
    )

class Course(Base):
    # ...
    students: Mapped[list['Student']] = relationship(
        secondary=student_course, back_populates='courses'
    )
```

## Relation OneToOne

```python
class Profile(Base):
    # ...
    student_id: Mapped[int] = mapped_column(ForeignKey('student.id'), unique=True)
    student: Mapped['Student'] = relationship(back_populates='profile')

class Student(Base):
    # ...
    profile: Mapped['Profile'] = relationship(back_populates='student')  # uselist=False implicite
```

# Migrations

- Créer une migration (relire le fichier généré dans `alembic/versions/` avant de l'appliquer)

```sh
alembic revision --autogenerate -m "message"
```

- Mettre à jour la db

```sh
alembic upgrade head
```

- Revenir en arrière d'une migration

```sh
alembic downgrade -1
```

- Voir la version actuelle / l'historique

```sh
alembic current
alembic history
```

# Queries

```python
from sqlalchemy import select, func, and_, or_
```

## Select

- `SELECT * FROM student`

```python
stmt = select(Student)
students = session.scalars(stmt).all()
```

- `SELECT * FROM student WHERE id = 42`

```python
stmt = select(Student).where(Student.id == 42)
student = session.scalars(stmt).one_or_none()   # None si absent, erreur si > 1 résultat
```

- Raccourci pour une clé primaire

```python
student = session.get(Student, 42)               # None si absent
```

| Méthode | Résultat |
|---|---|
| `.all()` | liste de tous les objets |
| `.first()` | le premier ou `None` |
| `.one()` | exactement un, sinon erreur |
| `.one_or_none()` | un ou `None`, erreur si plusieurs |

## Filtrer, trier, limiter

```python
stmt = (
    select(Student)
    .where(Student.age >= 18, Student.name.like('K%'))   # plusieurs conditions = AND
    .where(or_(Student.age < 10, Student.age > 60))      # OR explicite
    .where(Student.section_id.in_([1, 2]))
    .order_by(Student.name.asc(), Student.age.desc())
    .limit(10)
    .offset(20)
)
```

## Charger les relations (joinedload)

```python
from sqlalchemy.orm import joinedload

# ManyToOne : charge l'étudiant ET sa section en une seule requête (LEFT OUTER JOIN)
stmt = select(Student).options(joinedload(Student.section))
students = session.scalars(stmt).all()
print(students[0].section.name)             # pas de requête supplémentaire

# OneToMany / ManyToMany : .unique() obligatoire, sinon erreur
stmt = select(Student).options(joinedload(Student.courses))
students = session.scalars(stmt).unique().all()
```

- Sans `joinedload`, l'accès à `student.section` déclenche une requête de plus par étudiant (problème « N+1 »).
- `joinedload` ne sert qu'à **charger** la relation : il ne filtre pas. Pour filtrer sur la table liée, utiliser `.join(Student.section).where(Section.name == '...')`.
- Pour les collections nombreuses, `selectinload(Student.courses)` est souvent plus efficace (2 requêtes au lieu d'un gros JOIN, pas de `.unique()` nécessaire).

## Agrégats

```python
stmt = select(Section.name, func.count(Student.id)).join(Section.students).group_by(Section.name)
rows = session.execute(stmt).all()
```

## Insert

```python
student = Student(name='Khun', age=44)
session.add(student)          # ou session.add_all([s1, s2])
session.commit()
print(student.id)             # l'id est disponible après commit (ou flush)
```

## Update

```python
student = session.get(Student, 42)

if student:
    student.name = 'Mike'
    # relation ManyToMany : modifie aussi la table d'association
    student.courses.append(Course(name='Nouveau cours'))
    session.commit()
```

- Pas besoin de `session.add` : l'objet chargé est déjà suivi par la session.

## Delete

```python
student = session.get(Student, 42)

if student:
    session.delete(student)
    session.commit()
```

## flush vs commit

| | `session.flush()` | `session.commit()` |
|---|---|---|
| Envoie le SQL (INSERT/UPDATE/DELETE) à la db | oui | oui (fait un flush avant) |
| Termine la transaction | non | oui |
| Visible par les autres connexions | non | oui |
| Annulable avec `rollback()` | oui | non |

- `flush` : écrit les changements dans la db **à l'intérieur de la transaction en cours**. Les `id` auto-générés sont alors remplis, mais rien n'est définitif.
- `commit` : flush + validation définitive de la transaction.
- SQLAlchemy fait un flush automatique avant chaque `select` de la session (autoflush).

```python
student = Student(name='Khun')
session.add(student)
print(student.id)        # None : rien n'est encore envoyé

session.flush()
print(student.id)        # 1 : INSERT exécuté, mais transaction toujours ouverte

session.rollback()       # annule l'INSERT
# ou
session.commit()         # rend l'INSERT définitif
```

- Cas d'usage typique de `flush` : récupérer l'`id` d'un objet pour créer un objet lié, avant de tout valider d'un seul `commit`.

## Transactions

- `session.commit()` valide, `session.rollback()` annule.
- En cas d'erreur, toujours faire un `rollback()` avant de réutiliser la session.

```python
try:
    session.add(student)
    session.commit()
except Exception:
    session.rollback()
    raise
```

# Pièges fréquents

- Oublier `load_dotenv()` : `os.getenv('DB_URL')` renvoie `None`
- `--autogenerate` ne détecte rien : modèles non importés dans `env.py` ou `target_metadata` mal défini
- Oublier `commit()` : rien n'est enregistré
