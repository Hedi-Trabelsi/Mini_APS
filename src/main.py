import dal
from migrate import run_migration
from planning import build_plan


def print_demand_report():
    print("=" * 60)
    print("PLAN DE PRODUCTION : STATUT DES DEMANDES")
    print("=" * 60)
    alerts = 0
    for row in dal.kpi_demand_status():
        if row["planned_qty"] < row["quantity"]:
            status = f"/!\\ NON SERVIE ({row['planned_qty']}/{row['quantity']} planifie)"
            alerts += 1
        elif row["completion_date"] is None:
            status = "OK (depuis stock)"
        elif row["completion_date"] <= row["due_date"]:
            status = f"OK (fin le {row['completion_date']})"
        else:
            delay = (row["completion_date"] - row["due_date"]).days
            status = f"/!\\ EN RETARD de {delay} j (fin le {row['completion_date']})"
            alerts += 1
        print(f"  {row['demand_id']}  {row['product_id']:<12} "
              f"x{row['quantity']:<3} pour le {row['due_date']}  ->  {status}")
    return alerts


def print_kpis():
    print()
    print("=" * 60)
    print("KPI")
    print("=" * 60)

    print(f"  Taux de service : {dal.kpi_service_rate()} %")

    print("\n  Charge vs capacite par jour :")
    for row in dal.kpi_load_vs_capacity():
        bar = "#" * int(row["utilisation_pct"] // 5)
        print(f"    {row['work_date']}  {row['planned_hours']:>5}h / "
              f"{row['available_hours']}h  ({row['utilisation_pct']:>3}%)  {bar}")

    print("\n  Stock restant apres planification :")
    total = 0
    for row in dal.kpi_remaining_stock():
        if row["stock_restant"] > 0:
            print(f"    {row['product_name']:<20} {row['stock_restant']:>4} u  "
                  f"-> {row['valeur_stock']:>9} EUR")
        total += row["valeur_stock"]
    print(f"    {'TOTAL':<20}        -> {round(total, 2):>9} EUR")


def main():
    run_migration()
    nb_lines = build_plan()
    print(f"Planification terminee : {nb_lines} lignes de plan enregistrees.\n")
    alerts = print_demand_report()
    print_kpis()
    if alerts:
        print(f"\n  => {alerts} demande(s) en alerte : capacite insuffisante "
              f"sur l'horizon, a arbitrer avec le client.")


if __name__ == "__main__":
    main()
