# Installation

```
uv add sqlalchemy psycopg2-binary alembic dotenv
```

1. `sqlalchemy`: orm (lien entre la db et les classes python)
2. `psycopg2-binary`: driver qui transforme le code python en sql
3. `alembic`: gérer les migrations
4. `dotenv`: gérer les variables d'environnement

# Mise en place

1. Créer un fichier d'environnement

```
echo DB_URL=postgresql+psycopg2://user:password@host:post/dbname > .env
```

2. Créer une classe de Base pour sqlalchemy
```python
class Base(DeclarativeBase): pass
```

2. Intialiser alembic
```sh
alembic init alembic
```

3. Mofifier le fichier env.py
```python
if config.config_file_name is not None:
    # modifier la section sqlalchemy.url du fichier alembic.ini
    config.set_main_option('sqlalchemy.url', os.getenv('DB_URL'))
    fileConfig(config.config_file_name)

# lier le fichier env.py au fichier de la classe de Base
target_metadata = Base.metadata
```

# Création des modèles.


```python
class Student(Base):
    __tablename__ = 'student'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()
    # ...
```

- Relation ManyToOne

```python
class Student(Base)
    # ...
    section_id: Mapped[int] = mapped_column(ForeignKey('section.id'))
    section: Mapped[Section] = relationship(back_populate='students')

class Section(Base))
    # ...
    students: Mapped[list[Student]] = relationship(back_populate='section')
```

- Relation ManyToMany

```python
class Student(Base)
    # ...
    courses: Mapped[list[Course]] = relationship(secondary='student_course')
   

class Course(Base)
    # ...
    students: Mapped[list[Student]] = relationship(secondary='student_course')
    
student_course = Table(
    'student_course',
    Base.metadata,
    Column('student_id', ForeignKey('student.id')),
    Column('course_id', ForeignKey('course.id')),
)
```

# Migrations

- Créer une migration

```sh
alembic revision --autogenerate -m <message>
```

- Mettre à jour la db

```sh
alembic upgrade head
```


# Queries

- SELECT * FROM student

```python
stmt = select(Student)
students = session.scalars(stmt).all()
```

- SELECT * FROM student WHERE id = 42

```python
stmt = select(Student).where(Student.id == 42)
student = session.scalars(stmt).one_or_none()
```

- Insert

```python
student = Student(name='Khun', age=44)
session.add(student)
session.commit()
```

- Delete

```python
stmt = select(Student).where(Student.id == 42)
student = session.scalars(stmt).one_or_none()

if student:
    session.remove(student)
    session.commit()
```

- Update

```python
stmt = select(Student).where(Student.id == 42)
student = session.scalars(stmt).one_or_none()

if student:
    student.nom = 'Mike'
    # mise à jour des 2 tables
    student.courses.append(Course(name='Nouveau Cours'))
    session.commit()
```