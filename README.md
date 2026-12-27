# Supply Chain Digital Intelligence

**Status:** MVP built and running (Day 3, 27 Dec 2026). Project 5 of 10 data projects. Synthetic data (seed 42) — no real shipments.

Shipment and inventory analytics: on-time delivery, delay drivers by
carrier/route/warehouse, shipping cost, and stockout-risk SKUs.

## Architecture
```
generate_shipments()  -> 6,000 synthetic shipments (one carrier deliberately unreliable)
generate_inventory()  -> 300 SKUs with demand, lead time, reorder point
analyse()             -> on-time %, carrier/route breakdowns, stockout risk
quality_checks()      -> output/data_quality_report.md (5 checks)
main()                -> output/dashboard.html, shipments.csv, inventory_risk.csv, supply_chain.db
```

## Results (synthetic, seed 42)
- 6,000 shipments · **78.5% on-time** · 1,290 late, avg delay 3.47 days
- Total shipping cost ₹49,04,629
- Worst carrier **RoadRunner** (42.6% on-time vs 95% for the best) — the
  injected unreliable carrier is correctly identified as the top delay driver
- Worst route Mumbai->Bengaluru
- **82/300 SKUs** below reorder point (stockout risk)
- Data-quality checks: 5/5 PASS

## Run it
```bash
pip install pandas pytest
python src/pipeline.py
pytest -q
open output/dashboard.html
```

## Design decisions
- A known-bad carrier is injected on purpose, so the analysis has a
  verifiable ground truth: if the pipeline doesn't flag RoadRunner, it's wrong.
- Reorder point = daily demand × lead time × 1.2 (20% safety stock);
  stockout risk = stock below reorder point.
- SQLite now for portability; tables are plain SQL, ready for PostgreSQL.

## 60-second interview explanation
"I generated 6,000 synthetic shipments across 5 warehouses and 4 carriers,
with one carrier deliberately unreliable. The pipeline computes on-time
percentage overall and by carrier and route, so it pinpoints RoadRunner at
42.6% on-time as the delay driver. Separately it checks 300 SKUs against a
reorder point of demand × lead time plus safety stock and flags 82 at
stockout risk. Five data-quality checks guard consistency, and tests verify
the bad carrier is actually detected."

## Roadmap
- [x] Shipment/inventory pipeline + dashboard + quality checks + tests
- [ ] Real public logistics dataset; Power BI dashboard
- [ ] Delay prediction model; carrier scorecard with cost-vs-reliability trade-off
- [ ] Airflow schedule, Docker, GitHub Actions CI

## Honesty note
Scaffolded with AI assistance; built and explained incrementally by visma rai.
Data is synthetic and labelled as such; metrics above are from the seed-42 run.
