# Mini-APS — CSV to PostgreSQL Migration

A miniature **Advanced Planning System (APS)** demonstrating the migration of an industrial data pipeline from flat CSV files to a relational database architecture.

**Python · PostgreSQL · psycopg2 · raw SQL**

```
data/*.csv  ──►  migrate.py  ──►  PostgreSQL (5 tables)
                 validation +         │
                 transaction          ▼
                              planning.py  (greedy scheduling engine)
                                      │  writes the plan back to the DB
                                      ▼
                              dal.py  (Data Access Layer — KPIs in pure SQL)
                                      │
                                      ▼
                              main.py (console report + KPIs)
```

## The problem

Industrial planning data (product master data, inventory, customer demands, production capacity) stored in CSV files offers **no integrity guarantees**: negative stock, references to non-existent products, or missing dates go undetected — until they corrupt the planning results.

## The solution

1. **Relational schema** (`sql/schema.sql`) — 5 tables with `PRIMARY KEY`, `FOREIGN KEY`, `CHECK` and `NOT NULL` constraints: the database enforces the integrity the CSVs never could.
2. **Validated migration** (`src/migrate.py`) — each CSV row is validated; invalid rows are **rejected and logged with the reason** instead of corrupting the database. Everything runs in a single transaction: all or nothing.
3. **Data Access Layer** (`src/dal.py`) — every SQL query in the project lives here. The planning engine never touches SQL; swapping the DBMS would impact only two files.
4. **Planning engine** (`src/planning.py`) — a deliberately simple greedy scheduler: demands are processed by due date, served from stock first, then produced on the earliest days with remaining capacity (whole units only).
5. **KPIs computed in SQL** — the engine persists its plan to a `production_plan` table, so service rate, daily load vs capacity, and remaining stock value are all computed with joins and aggregations, not Python loops.

## Data model

| Table | Role |
|---|---|
| `products` | Product master data (unit cost, hours per unit) |
| `inventory` | Stock on hand per product (FK → products) |
| `demands` | Customer orders with due dates (FK → products) |
| `capacity` | Available production hours per day |
| `production_plan` | Output of the planning engine (FK → demands, products, capacity) |

## Sample output

```
MIGRATION CSV -> PostgreSQL
  products  : 10 lignes inserees
  inventory : 9 lignes inserees
  capacity  : 10 lignes inserees
  demands   : 25 lignes inserees

  /!\ 4 ligne(s) rejetee(s) par la validation :
      - inventory.csv : {'product_id': 'ROUE-28', 'quantity_on_hand': '-40'}
        -> stock negatif
      - demands.csv : {'demand_id': 'D011', 'product_id': 'VELO-XXX', ...}
        -> produit inconnu (cle etrangere)
      ...

PLAN DE PRODUCTION : STATUT DES DEMANDES
  D001  VELO-CITY    x10  pour le 2026-06-08  ->  OK (depuis stock)
  D007  VELO-VTT     x6   pour le 2026-06-11  ->  OK (fin le 2026-06-08)
  D028  VELO-CITY    x6   pour le 2026-06-19  ->  /!\ NON SERVIE (0/6 planifie)

KPI
  Taux de service : 92.0 %
  Charge vs capacite par jour :
    2026-06-08  16.00h / 16.00h  (100%)  ####################
    2026-06-10  15.00h / 16.00h  ( 94%)  ##################
```

## Design decisions

- **PostgreSQL over SQLite** — an APS's real target is a centralized, multi-user server, not an embedded file. This also mirrors the limitation of the original CSV architecture: decentralization.
- **psycopg2 + raw SQL, no ORM** — deliberate choice to keep full control and visibility over the SQL (joins, aggregations, `FILTER` clauses, transactions). All queries are **parameterized** (`%s`) — no SQL injection.
- **Double validation** — Python-side validation rejects and logs bad rows cleanly; database constraints (`CHECK`, FK) remain as the ultimate safety net for any other write path.
- **Plan persisted to the database** — makes the result auditable and shareable, and moves KPI computation to SQL where it belongs.

## Getting started

```bash
# Requirements: Python 3.10+, PostgreSQL
pip install psycopg2-binary

# Create the database
createdb mini_aps          # or: CREATE DATABASE mini_aps; in psql/pgAdmin

# Configure the connection (defaults: localhost:5432, user postgres)
export APS_DB_PASSWORD=yourpassword    # PowerShell: $env:APS_DB_PASSWORD='yourpassword'

# Run the full pipeline (migration -> planning -> report)
python src/main.py
```

The pipeline is **idempotent**: every run recreates the schema, replays the migration and replaces the plan.

## Project structure

```
mini-aps/
├── data/            # "legacy" CSV files (with intentionally invalid rows)
├── sql/schema.sql   # relational schema: 5 tables, full constraints
├── src/
│   ├── db.py        # connection config (environment variables)
│   ├── migrate.py   # CSV -> PostgreSQL ETL with validation + transaction
│   ├── dal.py       # Data Access Layer: all SQL queries
│   ├── planning.py  # greedy production scheduler
│   └── main.py      # entry point: pipeline + console report
└── README.md
```

## Roadmap

- [ ] SQLAlchemy ORM + Alembic schema migrations
- [ ] Unit tests (pytest) for validation rules and the scheduler
- [ ] Bulk loading with PostgreSQL `COPY` for large volumes
- [ ] Smarter scheduling (priorities, constraint solver)
