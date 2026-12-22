"""Source-dated benchmarks; never treat as individual property offers."""
FX = 89.92
# city: September 2026 rent (INR/sf/mo), December 2025 Grade A capital (USD/sf),
# 2024 Knight Frank luxury managed occupancy cost (INR/sf/mo)
MARKETS = {
    "Delhi-NCR": (95.9, 134, 268),
    "Gurugram": (115, 134, 268),
    "Delhi": (210, 134, 268),
    "Noida": (65, 134, 268),
    "Mumbai (MMR)": (150.6, 208, 294),
    "Bengaluru": (102.7, 143, 266),
    "Hyderabad": (84.3, 115, 217),
    "Pune": (83.5, 112, 215),
    "Chennai": (78.6, 130, 211),
    "Kolkata": (72.2, 77, 192),
}
NCR_SUB = {"Gurugram", "Delhi", "Noida"}
# Published 2026 managed-office seat ranges from Stylework. Grouped tier-1
# markets share the published range; Kolkata has no managed-specific range.
MANAGED_RANGES = {
    "Delhi-NCR":(12000,25000), "Gurugram":(12000,25000),
    "Delhi":(12000,25000), "Noida":(12000,25000),
    "Mumbai (MMR)":(14000,30000), "Bengaluru":(13000,28000),
    "Hyderabad":(10000,22000), "Pune":(10000,22000), "Chennai":(10000,22000),
}
SOURCES = {
    "ANAROCK & FICCI, Workplaces 2025 (seven major office regions)": "https://websitemedia.anarock.com/media/Anarock_FICCI_Workplaces_2025_bf6a75974c.pdf#page=8",
    "JLL, India Office Market, Q3 2026, average rent (Sep 2026)": "https://www.bagmanereit.com/media/filer_public/7f/83/7f839647-2872-416f-88d4-0520dc703daf/bagmane_reit_-_industry_report.pdf#page=27",
    "JLL research, December 2025 capital values, Bagmane REIT final offer document p.193": "https://www.bagmanereit.com/media/investor_reports/Final_Offer_Document.pdf#page=193",
    "RBI year-end USD/INR 89.92, Ministry of Finance Lok Sabha response, 16 Mar 2026": "https://sansad.in/getFile/lsapps/loksabhaquestions/annex/187/AU3789_jfVKF5.pdf",
    "Knight Frank, Flexing the Future (2024), Grade A premium managed occupancy cost, press release p.3": "https://www.aprea.asia/images/Files/Strong_Demand_keep_Occupancy_in_Flex_Spaces_over_80_across_markets-_Knight_Frank_India_Report.pdf#page=3",
    "Table Space, citing CBRE Q1 2026: Gurugram/Delhi/Noida rents and 65 sf/seat example": "https://tablespace.com/media/serviced-office-space-in-india-what-it-includes-and-what-it-costs",
    "Stylework 2026 managed seat ranges (operator-published cross-check; not transaction quotes)": "https://stylework.city/blogs/coworking/coworking-space-in-india/",
}
def benchmark(city, sqft_per_seat=65):
    rent, cap_usd, flex_sf = MARKETS[city]
    return rent, round(cap_usd*FX), flex_sf*sqft_per_seat
