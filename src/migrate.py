import csv
from pathlib import Path

from db import get_connection

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SCHEMA_FILE = BASE_DIR / "sql" / "schema.sql"


def read_csv(filename):
    with open(DATA_DIR / filename, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_products(cur, rejects):
    inserted_ids = []
    for row in read_csv("products.csv"):
        if not row["product_id"] or not row["product_name"]:
            rejects.append(("products.csv", row, "champ obligatoire manquant"))
            continue
        if float(row["unit_cost"]) < 0:
            rejects.append(("products.csv", row, "cout unitaire negatif"))
            continue
        if float(row["hours_per_unit"]) <= 0:
            rejects.append(("products.csv", row, "temps de production invalide"))
            continue
        cur.execute(
            "INSERT INTO products (product_id, product_name, unit_cost, hours_per_unit) "
            "VALUES (%s, %s, %s, %s)",
            (row["product_id"], row["product_name"], row["unit_cost"], row["hours_per_unit"]),
        )
        inserted_ids.append(row["product_id"])
    return inserted_ids


def load_inventory(cur, known_products, rejects):
    count = 0
    for row in read_csv("inventory.csv"):
        if row["product_id"] not in known_products:
            rejects.append(("inventory.csv", row, "produit inconnu (cle etrangere)"))
            continue
        if int(row["quantity_on_hand"]) < 0:
            rejects.append(("inventory.csv", row, "stock negatif"))
            continue
        cur.execute(
            "INSERT INTO inventory (product_id, quantity_on_hand) VALUES (%s, %s)",
            (row["product_id"], row["quantity_on_hand"]),
        )
        count += 1
    return count


def load_capacity(cur, rejects):
    count = 0
    for row in read_csv("capacity.csv"):
        if not row["work_date"]:
            rejects.append(("capacity.csv", row, "date manquante"))
            continue
        if float(row["available_hours"]) < 0:
            rejects.append(("capacity.csv", row, "capacite negative"))
            continue
        cur.execute(
            "INSERT INTO capacity (work_date, available_hours) VALUES (%s, %s)",
            (row["work_date"], row["available_hours"]),
        )
        count += 1
    return count


def load_demands(cur, known_products, rejects):
    count = 0
    for row in read_csv("demands.csv"):
        if row["product_id"] not in known_products:
            rejects.append(("demands.csv", row, "produit inconnu (cle etrangere)"))
            continue
        if int(row["quantity"]) <= 0:
            rejects.append(("demands.csv", row, "quantite invalide"))
            continue
        if not row["due_date"]:
            rejects.append(("demands.csv", row, "date d'echeance manquante"))
            continue
        cur.execute(
            "INSERT INTO demands (demand_id, product_id, quantity, due_date) "
            "VALUES (%s, %s, %s, %s)",
            (row["demand_id"], row["product_id"], row["quantity"], row["due_date"]),
        )
        count += 1
    return count


def run_migration():
    rejects = []

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(SCHEMA_FILE.read_text(encoding="utf-8"))

                products = load_products(cur, rejects)
                known = set(products)
                nb_inv = load_inventory(cur, known, rejects)
                nb_cap = load_capacity(cur, rejects)
                nb_dem = load_demands(cur, known, rejects)
    finally:
        conn.close()

    print("=" * 60)
    print("MIGRATION CSV -> PostgreSQL")
    print("=" * 60)
    print(f"  products  : {len(products)} lignes inserees")
    print(f"  inventory : {nb_inv} lignes inserees")
    print(f"  capacity  : {nb_cap} lignes inserees")
    print(f"  demands   : {nb_dem} lignes inserees")
    if rejects:
        print(f"\n  /!\\ {len(rejects)} ligne(s) rejetee(s) par la validation :")
        for fichier, row, raison in rejects:
            print(f"      - {fichier} : {dict(row)}")
            print(f"        -> {raison}")
    print()


if __name__ == "__main__":
    run_migration()
