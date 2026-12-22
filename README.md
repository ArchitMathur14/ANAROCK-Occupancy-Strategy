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

Version 3: Adds an optional GST overlay (app defaults to 18% with zero assumed credits), taxable operating-expense share, separate input-credit assumptions for fit-out and recurring costs, and editable lease/managed transaction charges. Purchase acquisition charges already cover stamp/registration. Gross initial and operating cash include GST; net expenditure and NPC subtract eligible credits assumed usable in the same month. The comparison includes NPC before GST (still including transaction charges) and after GST/credits. The PPT contains eight slides, including a tax-impact slide. Completed property prices and refundable deposits are not charged GST in the model; other fees and exit costs are assumed tax-inclusive. Income tax, financing, capital-gains tax and credit-timing lags excluded. Confirm actual tax eligibility and quotations.

Version 4: Adds a live justification panel to Streamlit. It distinguishes sourced market benchmarks (and their conversion formulas) from manual overrides and illustrative assumptions; explains each option over the selected or 3/5/10-year horizon; reconciles initial cash, yearly recurring costs, GST, exit recovery, nominal expenditure, net present cost and equivalent monthly cost per seat; includes individual monthly cash flow inspection. No change to the financial engine or existing Excel/PPT formats.
The Advanced Assumptions input panel is removed from the dashboard; its underlying model defaults are fixed and documented in the read-only justification panel. Taxation and client/market controls remain editable, and the Excel assumptions tab remains editable.

Version 5: Dashboard, workbook and presentation compare nominal net occupancy costs rather than discounted figures. No discount rate or present-value schedule is exposed. Cash payments, GST credits and exit recovery are added/subtracted at their nominal values; average monthly cost = net expenditure / months / seats. The legacy optional discount calculation in model.py is retained for future use but is not used in the dashboard, reports or recommendation. This simplified model does not measure opportunity cost of capital.
