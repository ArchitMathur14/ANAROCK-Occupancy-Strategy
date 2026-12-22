# Corporate Occupancy Strategy — ABC
Independent assignment prototype; not an official ANAROCK product.

Run:
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python -m streamlit run app.py

The default 1,000 seats are confirmed; other requirements and financial inputs are adjustable.
Market source URLs and dates are in market.py and visible in the app. Seven core office regions follow ANAROCK's Workplaces 2025 report; three NCR submarkets use CBRE rent benchmarks and explicit NCR capital and managed proxies. Managed pricing is a derived cost estimate from Knight Frank 2024 premium managed occupancy cost × selected area per seat, not an actual per-seat quotation. Purchase capital value is JLL December 2025 USD converted at that date's RBI rate. Lease regional basis is JLL September 2026, except the NCR city-specific options which use CBRE Q1 2026. Other input defaults are illustrative. Replace with actual signed/quoted terms, validate equivalent area definitions, lock-in, included services and tax treatment. No live market feed. Exported Excel and PowerPoint reflect the active scenario.

Core calculation and export tests: python -m unittest -v

Version 2: Simplified dashboard with advanced assumptions collapsed. Generates a five-sheet editable Excel model and seven-slide editable PowerPoint using the active scenario. The Excel contains formula-linked monthly schedules (up to 20 years); PowerPoint is a scenario snapshot, so re-download after changing assumptions. The application generates these files in memory using XlsxWriter and python-pptx; it needs no external document service.
