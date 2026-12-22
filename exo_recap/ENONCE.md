# Projet Médiathèque — Exercice de synthèse

## Contexte

Vous venez de rejoindre l'équipe de développement chargée de moderniser le système d'information d'une médiathèque. La structure actuelle repose sur des fichiers dispersés ; la direction souhaite centraliser le catalogue, les adhérents et les emprunts dans une base PostgreSQL, exploitée en Python avec SQLAlchemy et Alembic.

Il vous revient de livrer, dans l'ordre :

1. la **modélisation** de la base (modèles SQLAlchemy et migrations) ;
2. la **reprise des données** existantes, fournies au format CSV ;
3. les **requêtes d'exploitation** demandées par les équipes métier.

Le schéma cible validé par l'architecte de données est le suivant : [schema.svg](schema.svg)

![Schéma de la base](schema.svg)

> Documentation de référence : [RESUME_COURS.md](../RESUME_COURS.md).

## Prérequis

Avant de démarrer, l'environnement de travail doit répondre aux conditions suivantes :

- les dépendances du projet sont installées et le fichier `.env` contient la variable `DB_URL` ;
- une classe `Base(DeclarativeBase)` est disponible dans `exo_recap/models/base.py` ;
- Alembic est initialisé et `env.py` référence `Base.metadata` (section « Mise en place » de la documentation).

## Organisation des livrables

| Lot | Livrable | Emplacement |
|---|---|---|
| 1 | Modèles SQLAlchemy et migrations Alembic | `exo_recap/models/`, `alembic/versions/` |
| 2 | Script de reprise des données | `exo_recap/load_data.py` |
| 3 | Requêtes d'exploitation | `exo_recap/queries.py` |

Les lots sont à traiter dans l'ordre.

---

# Lot 1 — Modélisation

Chaque tâche ci-dessous définit une table (ou un type) à implémenter. Sauf mention contraire, l'implémentation est suivie de la génération et de l'application d'une migration Alembic.

## 1.1 Table `author`

**Exigence** : créer le modèle `Author` dans `exo_recap/models/author.py`.

| Colonne | Type Python | Contraintes |
|---|---|---|
| `id` | `int` | clé primaire |
| `name` | `str` | obligatoire |
| `birth_year` | `int` | **optionnelle** (valeur `NULL` autorisée) |
| `is_alive` | `bool` | obligatoire, `True` par défaut |

**Contraintes de réalisation**

- Le nom de la table SQL est `author` (au singulier).
- Le modèle utilise la syntaxe `Mapped[...]` / `mapped_column(...)`.
- Aucune relation n'est déclarée à ce stade : elles sont introduites avec les tables concernées.

## 1.2 Table `publisher`

**Exigence** : créer le modèle `Publisher` dans `exo_recap/models/publisher.py`.

| Colonne | Type Python | Contraintes |
|---|---|---|
| `id` | `int` | clé primaire |
| `name` | `str` | obligatoire, **unique** |
| `country` | `str` | obligatoire |
| `founded_on` | `date` | obligatoire |

## 1.3 Énumération `Genre`

**Exigence** : créer l'énumération `Genre` (`enum.Enum`) dans `exo_recap/models/enums.py`.

| Membre | Valeur |
|---|---|
| `FICTION` | `"fiction"` |
| `SCIENCE` | `"science"` |
| `HISTORY` | `"history"` |
| `COMIC` | `"comic"` |

Cette énumération est utilisée par la table `book`. Aucune migration n'est nécessaire à ce stade : aucune colonne ne la référence encore.

## 1.4 Table `book`

**Exigence** : créer le modèle `Book` dans `exo_recap/models/book.py`.

| Colonne | Type Python | Contraintes |
|---|---|---|
| `id` | `int` | clé primaire |
| `title` | `str` | obligatoire |
| `isbn` | `str` | obligatoire, **unique** |
| `genre` | `Genre` | obligatoire ; la base doit stocker les **valeurs** (`"fiction"`) et non les noms (`"FICTION"`) |
| `published_on` | `date` | obligatoire |
| `is_available` | `bool` | obligatoire, `True` par défaut |
| `author_id` | `int` | clé étrangère vers `author.id`, obligatoire |
| `publisher_id` | `int` | clé étrangère vers `publisher.id`, obligatoire |

**Relations** (déclarées dans les deux classes, avec `back_populates`) :

- `Author.books` ↔ `Book.author`
- `Publisher.books` ↔ `Book.publisher`

## 1.5 Énumérations `MemberStatus` et `Permission`

**Exigence** : ajouter les deux énumérations suivantes dans `exo_recap/models/enums.py`.

**`MemberStatus`** (`enum.Enum`)

| Membre | Valeur |
|---|---|
| `ACTIVE` | `"active"` |
| `SUSPENDED` | `"suspended"` |
| `EXPIRED` | `"expired"` |

**`Permission`** (`enum.IntFlag`) : les droits d'un adhérent sont cumulables. Les valeurs sont générées automatiquement.

| Membre | Valeur attendue |
|---|---|
| `BORROW` | 1 |
| `RESERVE` | 2 |
| `RENEW` | 4 |
| `ADMIN` | 8 |

## 1.6 Type personnalisé `FlagType`

SQLAlchemy ne gère pas nativement le stockage d'un `IntFlag`. **Exigence** : créer dans `exo_recap/models/flag_type.py` un type `FlagType`, basé sur `TypeDecorator`, qui :

- reçoit en paramètre la classe `IntFlag` à utiliser ;
- stocke la valeur sous forme d'**entier** en base ;
- restitue un objet `Permission` (et non un simple `int`) lors de la lecture.

Aucune migration n'est nécessaire à ce stade.

## 1.7 Table `member`

**Exigence** : créer le modèle `Member` dans `exo_recap/models/member.py`.

| Colonne | Type Python | Contraintes |
|---|---|---|
| `id` | `int` | clé primaire |
| `name` | `str` | obligatoire |
| `email` | `str` | obligatoire, **unique** |
| `status` | `MemberStatus` | obligatoire, `ACTIVE` par défaut |
| `permissions` | `Permission` | obligatoire, basé sur `FlagType`, `BORROW` par défaut |
| `joined_on` | `date` | obligatoire, date du jour par défaut |
| `newsletter` | `bool` | obligatoire, `False` par défaut |

## 1.8 Table `member_card`

**Exigence** : créer le modèle `MemberCard` dans `exo_recap/models/member_card.py`.

| Colonne | Type Python | Contraintes |
|---|---|---|
| `id` | `int` | clé primaire |
| `number` | `str` | obligatoire, **unique** |
| `issued_on` | `date` | obligatoire, date du jour par défaut |
| `is_active` | `bool` | obligatoire, `True` par défaut |
| `member_id` | `int` | clé étrangère vers `member.id`, obligatoire, **unique** |

**Relation** de type **OneToOne** (avec `back_populates`) : `Member.card` ↔ `MemberCard.member`. Côté `Member`, `card` référence un objet unique et non une liste.

## 1.9 Table d'association `favorite`

Un adhérent peut enregistrer plusieurs livres en favoris, et un livre peut figurer dans les favoris de plusieurs adhérents.

**Exigence** : créer la table `favorite` **sans classe de modèle** (objet `Table` SQLAlchemy).

| Colonne | Contraintes |
|---|---|
| `book_id` | clé étrangère vers `book.id` |
| `member_id` | clé étrangère vers `member.id` |

La clé primaire est composée des **deux** colonnes : un même livre ne peut figurer qu'une fois dans les favoris d'un adhérent.

**Relation** de type **ManyToMany** (avec `back_populates`) : `Member.favorites` ↔ `Book.fans`.

## 1.10 Table `loan`

Un emprunt relie un adhérent à un livre et porte ses propres informations : il nécessite donc une classe de modèle à part entière.

**Exigence** : créer le modèle `Loan` dans `exo_recap/models/loan.py`.

| Colonne | Type Python | Contraintes |
|---|---|---|
| `id` | `int` | clé primaire |
| `book_id` | `int` | clé étrangère vers `book.id`, obligatoire |
| `member_id` | `int` | clé étrangère vers `member.id`, obligatoire |
| `borrowed_on` | `date` | obligatoire, date du jour par défaut |
| `due_on` | `date` | obligatoire |
| `returned_on` | `date` | **optionnelle** (`NULL` tant que le livre n'est pas restitué) |
| `is_renewed` | `bool` | obligatoire, `False` par défaut |

**Relations** (avec `back_populates`) :

- `Book.loans` ↔ `Loan.book`
- `Member.loans` ↔ `Loan.member`

---

# Lot 2 — Reprise des données

Les données existantes sont fournies sous forme de fichiers CSV dans le dossier [data/](data/). Il s'agit de données fictives.

| Fichier | Lignes | Particularités |
|---|---|---|
| `author.csv` | 10 | `birth_year` vide pour « Anonyme » ; `is_alive` vaut `true` ou `false` |
| `publisher.csv` | 4 | `founded_on` au format `AAAA-MM-JJ` |
| `book.csv` | 20 | `genre` contient la **valeur** de l'énumération (`fiction`, `comic`...) |
| `member.csv` | 12 | `status` contient la valeur de l'énumération ; `permissions` contient des noms séparés par `\|` (ex. `BORROW\|RESERVE`), ou aucune valeur |
| `member_card.csv` | 10 | deux adhérents n'ont pas de carte |
| `favorite.csv` | 24 | colonnes `book_id` et `member_id` uniquement |
| `loan.csv` | 20 | `returned_on` vide si le livre n'a pas été restitué |

Chaque fichier comporte une ligne d'en-tête et une colonne `id` (sauf `favorite.csv`). Les clés étrangères référencent ces `id`.

## Rappel : lecture d'un fichier CSV en Python

```python
import csv
from pathlib import Path

DATA_DIR = Path(__file__).parent / 'data'

with open(DATA_DIR / 'exemple.csv', newline='', encoding='utf-8') as f:
    for row in csv.DictReader(f):       # une ligne = un dictionnaire {colonne: valeur}
        print(row['name'], row['age'])
```

- `csv.DictReader` utilise la première ligne comme noms de colonnes.
- Toutes les valeurs lues sont des **chaînes de caractères** (`str`) : leur conversion est à la charge du développeur.
- `newline=''` et `encoding='utf-8'` évitent les problèmes de sauts de ligne et de caractères accentués.

Conversions usuelles :

| Besoin | Outil |
|---|---|
| `str` → `int` | `int('42')` |
| `str` → `date` | `date.fromisoformat('2026-12-22')` |
| valeur d'énumération → membre | `Genre('fiction')` |
| nom d'énumération → membre | `Permission['BORROW']` |
| découpage d'une chaîne | `'BORROW\|RESERVE'.split('\|')` |

## 2.1 Script d'import

**Exigence** : créer le script `exo_recap/load_data.py`, qui lit les 7 fichiers CSV et enregistre les données dans la base.

**Contraintes de réalisation**

- L'import est transactionnel : un seul `commit` en fin de traitement, un `rollback` en cas d'erreur. Aucune donnée partielle ne doit subsister.
- L'**ordre d'insertion** respecte les dépendances entre tables (une table doit être alimentée avant celles qui la référencent).
- Les `id` présents dans les fichiers sont conservés.
- Les relations peuvent être alimentées via les colonnes de clé étrangère (`author_id=...`) ou via les relations (`book.fans.append(...)`). Le choix est à justifier pour chaque table, y compris `favorite`, qui ne possède pas de classe de modèle.
- Les `id` étant fournis par les fichiers, PostgreSQL n'avance pas ses séquences d'auto-incrément. En fin d'import, les séquences de chaque table disposant d'un `id` doivent être resynchronisées, faute de quoi les insertions ultérieures sans `id` échoueront (clé dupliquée) :

```sql
SELECT setval(pg_get_serial_sequence('author', 'id'), (SELECT MAX(id) FROM author));
```

**Points de vigilance**

1. Un champ vide dans le CSV doit être enregistré comme `NULL` (et non comme une chaîne vide).
2. `bool('false')` vaut `True` en Python : la conversion des booléens doit être explicite.
3. `genre` et `status` contiennent des valeurs d'énumération, alors que `permissions` contient une liste de **noms** à combiner en un seul `Permission`. Un adhérent sans permission correspond à `Permission(0)`.
4. Les dates, au format ISO, doivent être converties en objets `date`.

---

# Lot 3 — Requêtes d'exploitation

**Exigence** : pour chaque demande, implémenter la requête SQLAlchemy (style `select(...)`) dans `exo_recap/queries.py`, sous la forme d'une fonction (`def q_3_1_a(session): ...`) qui retourne le résultat. Le résultat est comparé au résultat attendu.

> Les résultats attendus correspondent aux données des fichiers CSV **avant** les modifications du point 3.7. Les points 3.1 à 3.6 doivent donc être traités en premier.
> Pour les demandes relatives aux retards, la date du jour est fixée au **22/12/2026**.

## 3.1 Sélections simples

| # | Demande | Résultat attendu |
|---|---|---|
| a | Tous les auteurs, triés par nom (ordre alphabétique) | 10 auteurs. Le premier est `Agatha Christie`, le dernier `Yuval Noah Harari` |
| b | Le livre dont l'ISBN est `978-2-9000-0007-0` (un seul résultat, ou `None`) | `Tintin au Tibet` |
| c | Les auteurs vivants | `Annie Ernaux`, `Amélie Nothomb`, `Yuval Noah Harari` |
| d | Les auteurs dont l'année de naissance est inconnue | `Anonyme` |

## 3.2 Filtres, tri et limites

| # | Demande | Résultat attendu |
|---|---|---|
| a | Les livres de genre `COMIC` | 3 livres (les `Tintin`) |
| b | Les livres de genre `SCIENCE` **ou** `HISTORY` | 5 livres |
| c | Les 3 livres les plus récents (`published_on`), du plus récent au plus ancien | `21 leçons pour le XXIe siècle`, `Homo Deus`, `Les Robots` |
| d | Les livres dont le titre commence par `Le ` (avec l'espace) | `Le Tour du monde en quatre-vingts jours`, `Le Meurtre de Roger Ackroyd`, `Le Lotus bleu` |
| e | Les livres indisponibles | 7 livres |
| f | Les adhérents inscrits depuis le 1er janvier 2025 (inclus) | `Inès Moreau`, `Jules Dubois`, `Karim Haddad`, `Léa Vandenberghe` |
| g | Les livres classés de 6 à 10 une fois triés par titre (pagination : 5 résultats à partir du 6e) | 5 livres |

## 3.3 Énumérations et indicateurs binaires

| # | Demande | Résultat attendu |
|---|---|---|
| a | Les adhérents dont le statut est `ACTIVE` | 10 adhérents |
| b | Les adhérents dont le statut n'est **pas** `ACTIVE` | `Emma Janssens`, `Gaëlle Renard` |
| c | Les adhérents disposant de la permission `RENEW` | adhérents 1, 4, 6 et 10 |
| d | Les adhérents disposant **à la fois** de `BORROW` et `RESERVE` | adhérents 1, 3, 4, 8, 10 et 12 |
| e | Les adhérents ne disposant d'**aucune** permission | adhérent 7 |
| f | Les adhérents `ADMIN` | adhérent 4 |

*Indication* : pour tester un bit en base, appliquer l'opérateur ET bit à bit (`bitwise_and`) à la colonne et comparer le résultat. Pour tester **plusieurs** bits simultanément, comparer au masque complet.

## 3.4 Jointures

| # | Demande | Résultat attendu |
|---|---|---|
| a | Les livres publiés par l'éditeur `Casterman` | 3 livres |
| b | Les livres écrits par un auteur né **avant 1900** | `Les Misérables`, `Notre-Dame de Paris`, `Vingt mille lieues sous les mers`, `Le Tour du monde en quatre-vingts jours`, `Le Meurtre de Roger Ackroyd`, `Mort sur le Nil` |
| c | Les emprunts **non restitués** : titre du livre, nom de l'adhérent, date d'échéance | 7 lignes |
| d | Parmi eux, les emprunts **en retard** (échéance dépassée) | `Fondation` (Chloé Lambert) et `Le Meurtre de Roger Ackroyd` (Emma Janssens) |
| e | Les adhérents ayant emprunté un livre de genre `COMIC` (sans doublon) | `Bob Dupont`, `Jules Dubois` |

## 3.5 Chargement des relations et performances

Le besoin métier consiste à afficher la liste de tous les livres avec le nom de leur auteur et celui de leur éditeur. Les performances de cette extraction sont à analyser.

| # | Demande |
|---|---|
| a | Implémenter la version « naïve » : récupérer les livres, puis afficher `book.author.name` et `book.publisher.name` dans une boucle. Activer `echo=True` et **dénombrer** les requêtes SQL émises |
| b | Reprendre l'extraction avec `joinedload` sur les deux relations. Dénombrer les requêtes |
| c | Afficher chaque adhérent avec les titres de ses livres favoris, en utilisant `selectinload`. Dénombrer les requêtes |

**Résultats attendus**

- 3.5.a : **15** requêtes (1 pour les livres, 10 pour les auteurs, 4 pour les éditeurs), session neuve.
- 3.5.b : **1** requête.
- 3.5.c : **2** requêtes. Les favoris d'`Alice Martin` sont `Les Misérables`, `Vingt mille lieues sous les mers`, `Fondation` et `Hygiène de l'assassin`.

**Question d'analyse** : le catalogue compte 20 livres, mais 3.5.a n'émet que 15 requêtes et non 41 (1 + 20 + 20). Expliquer cet écart. Que se passerait-il avec une relation OneToMany, par exemple `Author.books` parcourue pour chaque auteur ?

## 3.6 Agrégats

| # | Demande | Résultat attendu |
|---|---|---|
| a | Le nombre de livres par genre | `fiction` 12, `comic` 3, `history` 3, `science` 2 |
| b | Le nombre de livres par auteur (nom, total), trié par total décroissant puis par nom | `Hergé` 3, `Yuval Noah Harari` 3, puis les autres avec 2 ou 1 livre |
| c | Le nombre d'emprunts par adhérent, **y compris** pour ceux qui n'ont jamais emprunté (jointure externe) | 12 lignes. `Alice Martin` 3, `Gaëlle Renard` 0 |
| d | Les adhérents sans carte | `Karim Haddad`, `Léa Vandenberghe` |
| e | Le livre le plus fréquemment ajouté aux favoris (titre, nombre d'adhérents) | `Sapiens`, 3 |
| f | Le nombre total d'emprunts renouvelés | 4 |

## 3.7 Opérations de mise à jour

Ces opérations modifient les données : elles sont traitées **après** les points précédents. Chaque opération est suivie d'une requête de lecture confirmant le résultat.

1. **Nouvel emprunt.** `Inès Moreau` (adhérent 9) emprunte `Sapiens` à la date du jour, pour 21 jours.
   - Créer le `Loan` et marquer le livre comme indisponible.
   - Utiliser `flush()` pour afficher l'`id` du nouvel emprunt **avant** le `commit()`. Valeur attendue : `21`.
2. **Restitution.** `David Peeters` (adhérent 4) restitue `Une brève histoire du temps` : renseigner la date de retour (date du jour) et rétablir la disponibilité du livre.
3. **Permissions.**
   - Ajouter la permission `RENEW` à `Bob Dupont`, sans modifier ses autres droits : valeur attendue en base, `5`.
   - Retirer la permission `RESERVE` à `Alice Martin`, sans modifier ses autres droits : valeur attendue en base, `5`.
4. **Suppression d'associations.** Vider la liste des favoris de l'adhérent 1 via la relation : 4 lignes disparaissent de la table `favorite`, qui en compte alors 20.
5. **Suppression non autorisée.** Tenter de supprimer l'auteur 1 (`Victor Hugo`).
   - Identifier l'erreur obtenue et en expliquer la cause.
   - Garantir que la session reste exploitable après l'erreur.
