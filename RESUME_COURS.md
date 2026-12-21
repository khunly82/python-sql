# SQLAlchemy : ce que nous avons mis en place

Résumé du cours. Le projet `python-sql` relie un programme Python à une base PostgreSQL, sans écrire de SQL à la main : c'est SQLAlchemy qui s'en charge.

## 1. Vue d'ensemble

| Brique | Rôle | Où ça se trouve |
|---|---|---|
| PostgreSQL (dans Docker) | La base de données qui stocke les données. | `compose.yml` |
| SQLAlchemy | La bibliothèque Python qui traduit nos objets en requêtes SQL, et les résultats en objets. | `src/python_sql/main.py` |
| Le driver `psycopg2` | Le « pont » technique entre Python et PostgreSQL. SQLAlchemy l'utilise en coulisse. | `pyproject.toml` |

## 2. La base de données avec Docker

Le fichier `compose.yml` démarre un serveur PostgreSQL :

- le port `5432` du conteneur est exposé sur le port `5434` de notre machine ;
- l'utilisateur, le mot de passe et le nom de la base sont définis dans le fichier ;
- les données sont stockées dans le dossier `db_data/`, ce qui fait qu'elles survivent à l'arrêt du conteneur.

## 3. Les dépendances

Dans `pyproject.toml`, nous avons ajouté :

- **sqlalchemy** : l'ORM et le moteur de requêtes ;
- **psycopg2-binary** : le driver PostgreSQL ;
- **dotenv** : lit les variables du fichier `.env` ;
- **alembic** : gère les migrations de schéma (installé, mais pas encore utilisé dans le code).

## 4. La connexion : engine et session

Le fichier `.env` contient l'adresse de la base, dans la variable `DB_URL`. Elle suit ce modèle :

```text
DB_URL=postgresql+psycopg2://<utilisateur>:<mot_de_passe>@localhost:5434/<base>
```

Le code la lit et crée un **engine** :

```python
load_dotenv()
engine = sqlalchemy.create_engine(url=os.getenv('DB_URL'), echo=True)
```

- `load_dotenv()` charge le `.env` dans les variables d'environnement ;
- l'**engine** gère la connexion vers la base (il sait ouvrir et réutiliser les connexions) ;
- `echo=True` affiche dans le terminal chaque requête SQL envoyée. Très pratique pour comprendre ce que SQLAlchemy fait.

Ensuite, une **session** sert à parler à la base :

```python
session = orm.sessionmaker(bind=engine)()
```

> **À retenir :** ici la session est créée une seule fois, au niveau du module. C'est simple pour un exercice. Dans un vrai projet, on ouvre une session par tâche (par exemple avec `with orm.Session(engine) as session:`) pour ne pas partager un état entre plusieurs traitements.

## 5. Les modèles : des classes Python qui décrivent les tables

Au lieu d'écrire `CREATE TABLE`, on décrit chaque table par une classe. Toutes héritent de la même classe de base :

```python
class Base(orm.DeclarativeBase): pass
```

### La table `type`

```python
class PokemonType(Base):
    __tablename__ = 'type'
    id: orm.Mapped[int] = orm.mapped_column(primary_key=True)
    nom: orm.Mapped[str] = orm.mapped_column()

    def __str__(self):
        return self.nom
```

- `__tablename__` donne le nom de la table dans la base ;
- `orm.Mapped[int]` indique le type Python de la colonne ;
- `mapped_column(primary_key=True)` marque la clé primaire ;
- `__str__` dit comment afficher un objet avec `print()` : ici, son nom.

### La table `pokemon`

```python
class Pokemon(Base):
    __tablename__ = 'pokemon'
    numero: orm.Mapped[int] = orm.mapped_column(primary_key=True)
    nom: orm.Mapped[str] = orm.mapped_column()
    type1: orm.Mapped[int] = orm.mapped_column(sqlalchemy.ForeignKey('type.id'))
    type2: orm.Mapped[int|None] = orm.mapped_column(sqlalchemy.ForeignKey('type.id'))
    type1_entity: orm.Mapped[PokemonType] = orm.relationship(foreign_keys=[type1])
    type2_entity: orm.Mapped[PokemonType|None] = orm.relationship(foreign_keys=[type2])
```

- `ForeignKey('type.id')` crée la **clé étrangère** : `type1` et `type2` pointent vers la table `type` ;
- `int|None` rend la colonne facultative : un Pokémon peut n'avoir qu'un seul type ;
- `type1_entity` et `type2_entity` ne sont **pas des colonnes** : ce sont des **relations**. Elles donnent directement l'objet `PokemonType` associé.

> **Pourquoi `foreign_keys=[...]` ?** Un Pokémon a deux clés étrangères vers la même table `type`. SQLAlchemy ne peut pas deviner laquelle utiliser pour chaque relation : on la lui indique explicitement.

## 6. Lire les données : `select` et `joinedload`

```python
stmt = (
    sqlalchemy.select(Pokemon)
        .options(
            orm.joinedload(Pokemon.type1_entity),
            orm.joinedload(Pokemon.type2_entity)
        )
)
pokemons = session.scalars(stmt).all()
```

- `select(Pokemon)` construit la requête « sélectionne les Pokémon » ;
- `session.scalars(...)` l'exécute et renvoie directement des objets `Pokemon` ;
- `.all()` récupère la liste complète.

### Pourquoi `joinedload` ?

Sans lui, SQLAlchemy chargerait les types **un par un** : une requête pour la liste des Pokémon, puis une requête par Pokémon pour son type. C'est le fameux problème du **N+1 requêtes**. `joinedload` demande à la base de tout récupérer en une seule requête avec un `JOIN`. Avec `echo=True`, on peut le vérifier dans le terminal.

## 7. Afficher le résultat

```python
for p in pokemons:
    print(p.nom)
    print(p.type1_entity)   # appelle __str__ de PokemonType
    print(p.type2_entity)
```

Le code ne manipule plus de lignes SQL, mais des objets Python : `p.nom` est une chaîne, `p.type1_entity` est un objet `PokemonType`.

## 8. Le fil complet

1. Le `.env` fournit `DB_URL`.
2. L'**engine** se connecte à PostgreSQL (dans Docker, port 5434).
3. La **session** est prête à exécuter des requêtes.
4. Les classes **Pokemon** et **PokemonType** décrivent les tables et leurs liens.
5. `select(...)` + `joinedload` demandent les Pokémon et leurs types en une requête.
6. Les objets obtenus sont affichés avec `print`.

> **Limite actuelle :** le code ne crée pas les tables. Elles doivent déjà exister dans la base (pour créer le schéma à partir des classes, on utiliserait `Base.metadata.create_all(engine)` ou, mieux, Alembic).

## 9. Pour aller plus loin

- Ouvrir une session par tâche avec `with` au lieu d'une session globale ;
- Ajouter, modifier et supprimer des objets (`session.add`, `session.commit`) ;
- Gérer les migrations de schéma avec Alembic ;
- Ajouter des filtres avec `.where(Pokemon.nom == "Pikachu")`.
