"""Supply Chain Digital Intelligence MVP (synthetic data, seed 42).

Generates shipments + inventory, then analyses on-time delivery, delay
drivers (carrier / route / warehouse), shipping cost, and stockout risk.
Outputs: output/dashboard.html, output/data_quality_report.md,
output/shipments.csv, output/inventory_risk.csv, SQLite output/supply_chain.db.
"""
import os
import random
import sqlite3
from datetime import date, timedelta

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WAREHOUSES = ["Bengaluru", "Mumbai", "Delhi", "Chennai", "Pune"]
CARRIERS = ["SwiftKart", "MetroFreight", "RoadRunner", "AirBridge"]
# One carrier is deliberately unreliable so delay-driver analysis finds a real signal.
CARRIER_DELAY = {"SwiftKart": 0.15, "MetroFreight": 0.10, "RoadRunner": 0.55, "AirBridge": 0.05}


def generate_shipments(n=6000, seed=42):
    rng = random.Random(seed)
    start = date(2026, 10, 1)
    rows = []
    for i in range(n):
        origin, dest = rng.sample(WAREHOUSES, 2)
        carrier = rng.choice(CARRIERS)
        promised = rng.randint(1, 5)
        late = rng.random() < CARRIER_DELAY[carrier]
        delay = rng.randint(1, 6) if late else 0
        ship_date = start + timedelta(days=rng.randint(0, 89))
        weight = round(rng.uniform(0.5, 50), 2)
        rows.append(dict(
            shipment_id=f"SHP{i:06d}", ship_date=ship_date, origin=origin,
            destination=dest, route=f"{origin}->{dest}", carrier=carrier,
            weight_kg=weight, promised_days=promised,
            actual_days=promised + delay, delay_days=delay,
            shipping_cost=round(120 + weight * rng.uniform(18, 30) * (1.6 if carrier == "AirBridge" else 1), 2),
        ))
    return pd.DataFrame(rows)


def generate_inventory(n_skus=300, seed=42):
    rng = random.Random(seed + 1)
    rows = []
    for i in range(n_skus):
        daily_demand = round(rng.uniform(2, 80), 1)
        lead_time = rng.randint(2, 14)
        stock = int(daily_demand * rng.uniform(0.5, 30))
        rows.append(dict(
            sku=f"SKU{i:04d}", warehouse=rng.choice(WAREHOUSES),
            stock_on_hand=stock, avg_daily_demand=daily_demand,
            lead_time_days=lead_time,
            days_of_cover=round(stock / daily_demand, 1),
            reorder_point=int(daily_demand * lead_time * 1.2),  # 20% safety stock
        ))
    df = pd.DataFrame(rows)
    df["stockout_risk"] = df["stock_on_hand"] < df["reorder_point"]
    return df


def analyse(shipments, inventory):
    shipments = shipments.copy()
    shipments["on_time"] = shipments["delay_days"] == 0
    by_carrier = shipments.groupby("carrier").agg(
        shipments=("shipment_id", "count"), on_time_pct=("on_time", "mean"),
        avg_delay=("delay_days", "mean"), total_cost=("shipping_cost", "sum")).round(3)
    by_route = shipments.groupby("route").agg(
        shipments=("shipment_id", "count"), on_time_pct=("on_time", "mean"),
        avg_delay=("delay_days", "mean")).sort_values("on_time_pct").round(3)
    metrics = dict(
        shipments=len(shipments),
        on_time_pct=round(float(shipments["on_time"].mean()) * 100, 1),
        late=int((~shipments["on_time"]).sum()),
        avg_delay_late=round(float(shipments.loc[~shipments["on_time"], "delay_days"].mean()), 2),
        total_shipping_cost=round(float(shipments["shipping_cost"].sum()), 2),
        worst_carrier=str(by_carrier["on_time_pct"].idxmin()),
        worst_carrier_on_time=round(float(by_carrier["on_time_pct"].min()) * 100, 1),
        worst_route=str(by_route.index[0]),
        skus=len(inventory),
        stockout_risk_skus=int(inventory["stockout_risk"].sum()),
    )
    return metrics, by_carrier, by_route


def quality_checks(shipments, inventory):
    return {
        "no duplicate shipment ids": shipments["shipment_id"].is_unique,
        "actual_days >= promised_days": bool((shipments["actual_days"] >= shipments["promised_days"]).all()),
        "delay_days consistent": bool(((shipments["actual_days"] - shipments["promised_days"]) == shipments["delay_days"]).all()),
        "positive shipping cost": bool((shipments["shipping_cost"] > 0).all()),
        "non-negative stock": bool((inventory["stock_on_hand"] >= 0).all()),
    }


def main():
    shipments, inventory = generate_shipments(), generate_inventory()
    metrics, by_carrier, by_route = analyse(shipments, inventory)
    checks = quality_checks(shipments, inventory)
    out = os.path.join(ROOT, "output")
    os.makedirs(out, exist_ok=True)
    shipments.to_csv(os.path.join(out, "shipments.csv"), index=False)
    inventory[inventory["stockout_risk"]].to_csv(os.path.join(out, "inventory_risk.csv"), index=False)
    con = sqlite3.connect(os.path.join(out, "supply_chain.db"))
    shipments.to_sql("shipments", con, if_exists="replace", index=False)
    inventory.to_sql("inventory", con, if_exists="replace", index=False)
    con.close()
    report = "# Data quality report\n\n" + "\n".join(
        f"- {'PASS' if ok else 'FAIL'}: {name}" for name, ok in checks.items()) + "\n"
    open(os.path.join(out, "data_quality_report.md"), "w").write(report)
    html = f"""<html><head><title>Supply Chain Intelligence</title></head>
<body style="font-family:sans-serif;max-width:900px;margin:2rem auto">
<h1>Supply Chain Digital Intelligence</h1>
<p>Synthetic data (seed 42). Shipments: {metrics['shipments']:,} · On-time: {metrics['on_time_pct']}% ·
Late: {metrics['late']:,} (avg delay {metrics['avg_delay_late']} days) ·
Total shipping cost: ₹{metrics['total_shipping_cost']:,.0f}</p>
<p>Worst carrier: <b>{metrics['worst_carrier']}</b> ({metrics['worst_carrier_on_time']}% on-time) ·
Worst route: <b>{metrics['worst_route']}</b> ·
SKUs at stockout risk: {metrics['stockout_risk_skus']}/{metrics['skus']}</p>
<h2>By carrier</h2>{by_carrier.to_html()}
<h2>Worst routes</h2>{by_route.head(10).to_html()}
</body></html>"""
    open(os.path.join(out, "dashboard.html"), "w").write(html)
    print(metrics)
    print("checks:", checks)
    return metrics


if __name__ == "__main__":
    main()
