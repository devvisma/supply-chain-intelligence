import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from pipeline import analyse, generate_inventory, generate_shipments, quality_checks  # noqa: E402


def test_generation_deterministic():
    a, b = generate_shipments(500), generate_shipments(500)
    assert a.equals(b) and len(a) == 500


def test_delay_consistency():
    df = generate_shipments(1000)
    assert ((df["actual_days"] - df["promised_days"]) == df["delay_days"]).all()
    assert (df["delay_days"] >= 0).all()


def test_unreliable_carrier_detected():
    metrics, by_carrier, _ = analyse(generate_shipments(), generate_inventory())
    assert metrics["worst_carrier"] == "RoadRunner"
    assert by_carrier.loc["RoadRunner", "on_time_pct"] < by_carrier.loc["AirBridge", "on_time_pct"]


def test_quality_checks_pass():
    checks = quality_checks(generate_shipments(1000), generate_inventory())
    assert all(checks.values())


def test_stockout_risk_flag():
    inv = generate_inventory()
    assert (inv.loc[inv["stockout_risk"], "stock_on_hand"]
            < inv.loc[inv["stockout_risk"], "reorder_point"]).all()
