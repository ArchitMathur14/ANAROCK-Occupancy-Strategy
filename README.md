# ABC Pune Occupancy Comparison
A presentation-ready Streamlit dashboard based on ABC_Comparisons(1).xlsx.
## Deployment
Extract every file (including model.py and the optional hidden .streamlit folder) into the GitHub repository root. Replace the existing app.py, model.py and requirements.txt. Commit. In Streamlit Community Cloud, keep the entry point app.py. Old modules are no longer imported. Alternatively run locally: pip install -r requirements.txt, then streamlit run app.py.
## Model
Defaults: 1,000 seats; 90 chargeable sq ft/seat; 5 years; purchase INR 10,071/sq ft, rent INR 92.20/sq ft/month, managed INR 215/sq ft/month. The purchase formula now includes INR 30,000 registration, correcting the supplied total. Local/metro charges recalculate with area and price; managed uses selected seats. Lease/managed duty assumes contracts up to 60 months with no deposits or premium; exact levies and charges pending confirmation. GST may be viewed included/excluded. No resale, exit costs, discounting, escalation, deposits, fit-out or separate operating expenses in the main calculations. Fit-out and broader historical comparable occupancy benchmarks are described separately under Sources & next steps. The app uses the uploaded workbook's Pune scenario, not multi-city defaults.
## Test
Run python -m unittest -v. Dependencies are only needed for app execution; the calculations and tests use the standard library.
