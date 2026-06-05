import dal


def build_plan():
    demands = dal.get_demands()
    stock = {row["product_id"]: row["quantity_on_hand"] for row in dal.get_inventory()}
    days = [
        {"date": row["work_date"], "remaining": float(row["available_hours"])}
        for row in dal.get_capacity()
    ]

    plan_lines = []

    for d in demands:
        product = d["product_id"]
        hours_per_unit = float(d["hours_per_unit"])
        qty_needed = d["quantity"]

        from_stock = min(stock.get(product, 0), qty_needed)
        if from_stock > 0:
            stock[product] -= from_stock
            qty_needed -= from_stock
            plan_lines.append(
                (d["demand_id"], product, None, from_stock, 0, "stock")
            )

        for day in days:
            if qty_needed == 0:
                break
            max_units = int(day["remaining"] // hours_per_unit)
            units = min(qty_needed, max_units)
            if units > 0:
                hours = round(units * hours_per_unit, 2)
                day["remaining"] = round(day["remaining"] - hours, 2)
                qty_needed -= units
                plan_lines.append(
                    (d["demand_id"], product, day["date"], units, hours, "production")
                )

    dal.save_plan(plan_lines)
    return len(plan_lines)
