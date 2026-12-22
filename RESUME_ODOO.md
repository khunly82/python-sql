# Cheatsheet Odoo (équivalent de SQLAlchemy + Alembic + PostgreSQL)

Odoo embarque son propre ORM, ses migrations et sa gestion de transactions. Il n'y a donc rien à installer à part Odoo lui-même. Les exemples suivent Odoo 17/18 (Python 3, PostgreSQL).

| SQLAlchemy / Alembic | Odoo |
|---|---|
| `Base(DeclarativeBase)` | `class X(models.Model)` |
| `__tablename__ = 'student'` | `_name = 'school.student'` (la table devient `school_student`) |
| `Mapped[str] = mapped_column(...)` | `fields.Char(...)` |
| `ForeignKey` + `relationship` | `fields.Many2one` (+ `fields.One2many` côté inverse) |
| `relationship(secondary=...)` | `fields.Many2many` |
| `enum.Enum` / `Enum` | `fields.Selection` |
| `TypeDecorator` (IntFlag) | pas d'équivalent natif (voir plus bas) |
| `Session` + `session.add` / `commit` | `self.env[...]` (`create`, `write`, `unlink`) |
| `alembic revision --autogenerate` | pas de fichier : les colonnes sont ajoutées automatiquement à la mise à jour du module |
| `alembic upgrade head` | `odoo -u <module> -d <base>` |
| `select(...).where(...)` | `self.env[...].search(domain)` |

# Installation et configuration

- Pas de `uv add` : les dépendances Python viennent avec Odoo (`pip install -r requirements.txt` du dépôt officiel, ou image Docker `odoo`).
- Pas de `.env` obligatoire : la connexion à PostgreSQL se règle dans un fichier de configuration `odoo.conf` :

```ini
[options]
db_host = localhost
db_port = 5432
db_user = odoo
db_password = odoo
addons_path = /chemin/vers/odoo/addons,/chemin/vers/mes_modules
```

- Lancer le serveur, en installant un module puis en le mettant à jour :

```sh
odoo -c odoo.conf -d ma_base -i school          # installe le module "school"
odoo -c odoo.conf -d ma_base -u school          # met à jour le module après modification
```

- Console interactive (équivalent d'un script avec `Session`) :

```sh
odoo shell -c odoo.conf -d ma_base
```

# Structure d'un module

```
school/
├── __init__.py          # importe les sous-dossiers (models/, ...)
├── __manifest__.py      # nom, version, dépendances, fichiers de données
├── models/
│   ├── __init__.py
│   └── student.py
├── security/
│   └── ir.model.access.csv
├── views/
│   └── student_views.xml
└── migrations/          # scripts de migration (optionnel)
```

```python
# __manifest__.py
{
    'name': 'School',
    'version': '18.0.1.0.0',     # le préfixe 18.0 = version d'Odoo ; changer le numéro déclenche les migrations
    'depends': ['base'],
    'data': ['security/ir.model.access.csv', 'views/student_views.xml'],
    'installable': True,
}
```

> Le module doit être déclaré dans `models/__init__.py` (`from . import student`), sinon Odoo ne voit pas la classe.

# Création des modèles

Pas de classe de Base : chaque modèle hérite de `models.Model`.

```python
from odoo import models, fields

class Student(models.Model):
    _name = 'school.student'
    _description = 'Étudiant'

    name = fields.Char(string='Nom', required=True, size=100)   # NOT NULL
    age = fields.Integer()                                      # nullable
    email = fields.Char(index=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [                                        # Odoo 17
        ('email_uniq', 'unique(email)', "Cet email existe déjà."),
    ]
    # Odoo 18 : models.Constraint('unique(email)', "Cet email existe déjà.")
```

- Le champ `id` (clé primaire) est ajouté automatiquement. Pas besoin de le déclarer.
- `required=True` = NOT NULL, sinon le champ est nullable.
- Options utiles : `string`, `required`, `default`, `index`, `readonly`, `copy`, `help`, `size` (pour `Char`).
- Champs calculés : `@api.depends` pour le calcul, `store=True` pour qu'ils soient stockés et filtrables.

```python
from odoo import api

total = fields.Float(compute='_compute_total', store=True)

@api.depends('price', 'quantity')
def _compute_total(self):
    for rec in self:
        rec.total = rec.price * rec.quantity
```

- Validation Python : `@api.constrains('age')` lève une `ValidationError`.

# Relations

## Many2one / One2many

```python
class Section(models.Model):
    _name = 'school.section'
    _description = 'Section'

    name = fields.Char(required=True)
    student_ids = fields.One2many('school.student', 'section_id', string='Étudiants')


class Student(models.Model):
    _name = 'school.student'
    # ...
    section_id = fields.Many2one('school.section', string='Section', ondelete='cascade')
```

- Comme `ForeignKey`, la colonne (`section_id`) est du côté « Many ». Le `One2many` ne crée aucune colonne : c'est seulement l'inverse du `Many2one`.
- Le nom de la colonne est `section_id` (`_id` ajouté par Odoo) : le `One2many` doit pointer vers ce nom.
- `ondelete` : `'cascade'` (supprime les étudiants), `'restrict'` (refuse), `'set null'` (défaut).
- Pas de `back_populates` : le lien se fait par le nom du champ inverse, donné en second argument du `One2many`.

## Many2many

```python
class Course(models.Model):
    _name = 'school.course'
    _description = 'Cours'

    name = fields.Char(required=True)
    student_ids = fields.Many2many('school.student', string='Étudiants')

class Student(models.Model):
    _name = 'school.student'
    # ...
    course_ids = fields.Many2many('school.course', string='Cours')
```

- Odoo crée la table d'association tout seul, avec un nom automatique (`school_course_school_student_rel`). Pas besoin de `Table(...)` comme avec SQLAlchemy. Pour la nommer soi-même :

```python
course_ids = fields.Many2many(
    'school.course',
    relation='student_course_rel',   # nom de la table d'association
    column1='student_id',
    column2='course_id',
)
```

- Les deux côtés doivent se déclarer comme `Many2many` pour qu'ils restent synchronisés. Les deux peuvent utiliser la même table.

## One2one

Odoo n'a pas de `OneToOne` natif. On utilise un `Many2one` avec une contrainte d'unicité :

```python
class Profile(models.Model):
    _name = 'school.profile'
    _description = 'Profil'

    student_id = fields.Many2one('school.student', required=True, ondelete='cascade')

    _sql_constraints = [('student_uniq', 'unique(student_id)', "Un seul profil par étudiant.")]
```

## Commandes pour Many2many / One2many

Dans `create` ou `write`, les listes de relations s'écrivent avec des tuples de commandes :

| Commande | Effet |
|---|---|
| `(0, 0, {...})` | crée un enregistrement lié |
| `(1, id, {...})` | modifie un enregistrement lié |
| `(2, id, 0)` | supprime l'enregistrement lié (`unlink`) |
| `(3, id, 0)` | retire le lien sans supprimer l'enregistrement |
| `(4, id, 0)` | ajoute le lien |
| `(5, 0, 0)` | retire tous les liens |
| `(6, 0, [ids])` | remplace tous les liens par cette liste |

# Sélections (équivalent des Enum)

```python
status = fields.Selection(
    [('active', 'Actif'), ('inactive', 'Inactif')],
    default='active',
    string='Statut',
)
```

- La valeur stockée est la **première** chaîne (`'active'`), le libellé sert à l'affichage. C'est l'équivalent de `values_callable` : pas de piège sur le nom du membre.
- Stockée en `VARCHAR`, pas en type `ENUM` natif de PostgreSQL. Ajouter une valeur à la liste ne demande donc pas de migration `ALTER TYPE`.
- Un Selection peut aussi être défini par une méthode (`selection=lambda self: [...]`) pour des valeurs dynamiques.

# Champs de bits (équivalent de IntFlag)

Odoo n'a pas de champ « masque de bits ». Trois solutions courantes :

1. Un champ `Boolean` par option (le plus simple et le plus lisible) :

```python
badge_roche = fields.Boolean()
badge_cascade = fields.Boolean()
```

2. Un `Many2many` vers un modèle de badges (`school.badge`) : plus de flexibilité, une ligne par badge.
3. Un `Integer` avec des opérations bit à bit en Python, sans filtre SQL natif. Le filtre se fait alors en Python ou avec une requête SQL brute.

Choisir la solution 1 ou 2 si le filtrage compte.

# Migrations

Pas d'Alembic : Odoo applique les changements de modèle à la mise à jour du module.

- Ajouter un champ, une table ou une relation : `odoo -u school -d ma_base` suffit. Les colonnes sont créées.
- Renommer ou supprimer un champ : Odoo ne le fait pas. Il faut un script de migration.
- Scripts de migration : un dossier par version, dans `migrations/<version>/`, avec un fichier `pre-` (avant la mise à jour des modèles) ou `post-` (après) :

```python
# migrations/18.0.1.0.1/post-rename_email.py
def migrate(cr, version):
    cr.execute("UPDATE school_student SET email = lower(email)")
```

- Le script ne s'exécute que si la version du `__manifest__.py` a été augmentée. Penser à incrémenter `version`.
- `cr` est le curseur SQL (équivalent de `self.env.cr`). Pour un simple renommage, un `ALTER TABLE ... RENAME COLUMN` ou un `UPDATE` dans le script suffit.

# Requêtes

```python
Student = self.env['school.student']          # équivalent d'un modèle de requête
```

## Select

- `SELECT * FROM student`

```python
students = self.env['school.student'].search([])
```

- `SELECT * FROM student WHERE id = 42`

```python
student = self.env['school.student'].browse(42)   # pas de requête avant d'accéder aux champs
```

- Recherche par domaine (équivalent de `where`) :

```python
students = self.env['school.student'].search([
    ('age', '>=', 18),
    ('name', 'like', 'K%'),              # plusieurs conditions = AND implicite
    ('section_id', 'in', [1, 2]),
], order='name asc, age desc', limit=10, offset=20)
```

- OR et NOT se notent en notation préfixe :

```python
domain = ['|', ('age', '<', 10), ('age', '>', 60)]     # OR
domain = ['!', ('active', '=', False)]                   # NOT
```

- Opérateurs : `=`, `!=`, `>`, `>=`, `<`, `<=`, `like`, `ilike` (insensible à la casse), `in`, `not in`, `child_of`.
- Pour traverser une relation, on suit le champ en pointillés : `('section_id.name', '=', 'Info')` (équivalent d'un `join` + `where`).

## Un seul résultat

| SQLAlchemy | Odoo |
|---|---|
| `.first()` ou `.one_or_none()` | `search([...], limit=1)` : renvoie un recordset vide si absent |
| `session.get(Student, 42)` | `browse(42)` (ne vérifie pas l'existence) ou `search([('id', '=', 42)])` |
| `.one()` (erreur si pas exactement 1) | `search(...).ensure_one()` |
| `None` si absent | `if not student:` (un recordset vide est faux en booléen) |

- `browse` ne contacte pas la base avant qu'on lise un champ. Pour vérifier qu'un enregistrement existe : `rec.exists()`.

## Charger les relations

- Odoo charge les relations automatiquement, par lots (prefetch) : `student.section_id.name` ne déclenche pas une requête par étudiant comme le problème N+1 de SQLAlchemy. Pas besoin de `joinedload`.
- Pour forcer le chargement de plusieurs enregistrements d'un coup : `students.mapped('section_id.name')` ou `students.read([...])`.

## Agrégats

```python
result = self.env['school.student'].read_group(
    domain=[],
    fields=['age:avg'],
    groupby=['section_id'],
)
# Odoo 17/18 : _read_group (API plus récente), read_group reste utilisable
```

- Équivalent de `GROUP BY`, avec les agrégats `sum`, `avg`, `min`, `max`, `count`. `section_id` peut aussi être groupé par mois avec `create_date:month`.
- Compter seulement : `self.env['school.student'].search_count([('age', '>=', 18)])`.

## Insert

```python
student = self.env['school.student'].create({'name': 'Khun', 'age': 44})
print(student.id)                       # id disponible tout de suite

students = self.env['school.student'].create([{'name': 'A'}, {'name': 'B'}])   # plusieurs à la fois
```

## Update

```python
student = self.env['school.student'].browse(42)
student.write({'name': 'Mike'})                       # équivalent de student.name = 'Mike' + commit
student.write({'course_ids': [(4, cours.id)]})        # ajoute un cours (Many2many)
```

- Pas de `commit` ici : la modification est mise en attente jusqu'à la fin de la requête (voir transactions).
- Affecter directement (`student.name = 'Mike'`) fonctionne aussi, mais `write` est la forme recommandée.

## Delete

```python
student = self.env['school.student'].browse(42)
student.unlink()
```

## flush vs commit

| | `self.env.flush_all()` | `self.env.cr.commit()` |
|---|---|---|
| Envoie le SQL en attente à la base | oui | oui |
| Termine la transaction | non | oui |
| Annulable avec `self.env.cr.rollback()` | oui | non |

- Odoo fait un flush automatique avant chaque `search` (comme `autoflush`).
- Dans une requête web, la transaction est validée à la fin de la requête et annulée en cas d'erreur. Pas besoin de `commit()` dans un contrôleur ou une action.
- Dans un script (`odoo shell`) ou un cron, il faut committer soi-même : `self.env.cr.commit()`.

```python
student = self.env['school.student'].create({'name': 'Khun'})
self.env.flush_all()
print(student.id)                       # déjà défini, transaction toujours ouverte

self.env.cr.rollback()                  # annule l'INSERT
# ou
self.env.cr.commit()                    # rend l'INSERT définitif
```

## Transactions et savepoints

```python
try:
    with self.env.cr.savepoint():       # annule seulement le bloc en cas d'erreur
        self.env['school.student'].create({'name': 'Khun'})
except Exception:
    ...
```

- `savepoint` équivaut à un `rollback` partiel. Dans une requête web sans `savepoint`, toute erreur annule la transaction entière.

## SQL brut

```python
self.env.cr.execute("SELECT name FROM school_student WHERE age >= %s", (18,))
rows = self.env.cr.fetchall()
```

- Toujours passer les valeurs en paramètres (`%s`), jamais en les concaténant.

# Droits d'accès

Un modèle sans règle d'accès est illisible par les utilisateurs (`AccessError`). Ajouter une ligne par modèle dans `security/ir.model.access.csv` :

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_school_student_user,school.student user,model_school_student,base.group_user,1,1,1,1
```

# Pièges fréquents

- Oublier d'importer le modèle dans `models/__init__.py` : la classe n'est pas chargée.
- Oublier `-u <module>` après modification d'un modèle : les nouvelles colonnes n'existent pas en base.
- Oublier la règle d'accès dans `ir.model.access.csv` : `AccessError` pour les utilisateurs non admin.
- `search` renvoie un **recordset**, pas une liste de Python : utiliser `.ids` pour les identifiants, `.mapped('name')` pour les valeurs.
- `search(..., limit=1)` ne renvoie jamais `None` : tester `if not rec:`.
- Un champ calculé non stocké (`store=False`) ne peut pas servir dans un `search` ni dans un `group by`.
- Changer un `_name` ne renomme pas la table : il faut une migration.
- Oublier `self.env.cr.commit()` dans un script : rien n'est enregistré.
- Renommer ou supprimer un champ sans script de migration : les données existantes sont perdues ou inaccessibles.
