"""Transparent, dynamically reconciled explanations for the active financial scenario."""
from math import isclose
from market import MARKETS, FX, NCR_SUB, MANAGED_RANGES, benchmark
from reports import OPTIONS

CR=10_000_000

def rupees(n):
    return f"₹{n:,.2f}"

def crore(n):
    return f"₹{n/CR:,.2f} Cr"

def pct(n):
    return f"{n:.2%}"

def quantity(n):
    return f"{n:,.2f}".rstrip("0").rstrip(".")

def price_sources(x, city):
    """Separate the published source, conversion and active rate from any override."""
    rent,usd,flex_sf=MARKETS[city]
    r,b,f=benchmark(city,x.area_per_seat)
    scope="NCR-wide proxy; not a local submarket quote." if city in NCR_SUB else "Region-level benchmark; not a particular building quote."
    override=lambda actual,default: "Selected benchmark" if isclose(actual,default,rel_tol=1e-10,abs_tol=.001) else "Manual override — obtain quote/evidence"
    return [
      {"Price":"Purchase (₹/sq ft)","Research benchmark":rupees(b),
       "How the benchmark was obtained":f"USD {usd}/sq ft × ₹{FX:.2f}/USD = ₹{usd*FX:,.2f}/sq ft, rounded to ₹{b:,}.",
       "Source / date":f"JLL Grade A capital values, Dec 2025; RBI Dec 31 2025 exchange rate. {scope}",
       "Selected rate":rupees(x.purchase_price),"Status":override(x.purchase_price,b)},
      {"Price":"Lease (₹/sq ft/month)","Research benchmark":rupees(r),
       "How the benchmark was obtained":f"Published average base rent for {city}: {rupees(r)}/sq ft/month; no conversion.",
       "Source / date":"CBRE occupied-stock weighted average, Q1 2026, via Table Space." if city in NCR_SUB else "JLL Grade A market average, Sep 2026; gross floor area basis.",
       "Selected rate":rupees(x.rent),"Status":override(x.rent,r)},
      {"Price":"Managed (₹/seat/month)","Research benchmark":rupees(f),
       "How the benchmark was obtained":f"₹{flex_sf:,.0f}/sq ft/month × {quantity(x.area_per_seat)} sq ft/seat = {rupees(f)}/seat/month.",
       "Source / date":f"Knight Frank Flexing the Future, 2024, premium managed-office cost profile. {scope} Derived estimate, not a seat quote.",
       "Selected rate":rupees(x.managed_seat),"Status":override(x.managed_seat,f)},
    ]

# This table provides a business rationale, not proof of an actual client-specific value.
WHY={
"seats":"The client's brief confirms 1,000 seats; an edited seat count is a scenario.",
"area_per_seat":"Allows for desks and shared spaces; needs a space plan. CBRE worked example cited by Table Space uses 65 sq ft/seat. The selected area is illustrative.",
"years":"Period over which ABC expects to occupy the premises; unknown until confirmed.",
"budget":"Tests affordability against gross initial cash. Zero means no limit supplied.",
"deadline":"Tests operational feasibility. Zero means no deadline supplied.",
"inflation":"Models increases in utilities, maintenance and service costs; 5% is a scenario, not a forecast.",
"purchase_acquisition":"Allowance for stamp duty, registration and acquisition expenses. 7% is illustrative, not a statutory city-specific rate. Do not count twice.",
"purchase_fitout":"Furniture and interiors. ₹2,650/sq ft is consistent with CBRE illustrative flex-centre fit-out cost cited by Table Space; verify suitability for ABC.",
"lease_fitout":"Same illustrative fit-out benchmark to compare a similar office; verify specifications and quotes.",
"purchase_opex":"CAM, maintenance and utilities. ₹45/sq ft/month is an illustrative combined allowance, not a verified local invoice.",
"lease_opex":"Same illustrative operating allowance used for comparable occupancy; validate actual CAM and electricity.",
"appreciation":"Assumed compound growth in resale value (4% default); neither guaranteed nor a valuation forecast.",
"selling_cost":"Allowance for disposal expenses (2% default), not a quoted broker fee.",
"purchase_fees":"Enter actual advisory and other charges; zero means not included.",
"rental_escalation":"Illustrative annual increase; replace with negotiated escalation and frequency.",
"lease_deposit":"Refundable security deposit calculated in months of initial base rent; 6 months is an assumption.",
"rent_free":"Number of initial rent-free months negotiated; only base rent is waived, operating costs continue.",
"lease_fees":"Enter actual advisory and other fees, excluding separately entered stamp/registration; zero not included.",
"lease_exit":"Enter reinstatement and other exit costs; zero means not included.",
"managed_escalation":"Illustrative annual increase; validate actual managed-office contract.",
"managed_deposit":"Refundable deposit calculated in months of initial managed fee; 3 months is an assumption.",
"managed_setup":"Additional setup not included in operator fee; zero assumes no separate charge.",
"managed_extra":"Services outside the bundled fee; zero assumes none. Verify inclusions to avoid double counting.",
"managed_fees":"Other fees entered separately; zero means not included.",
"managed_exit":"Any contractual exit costs; zero means not included.",
"deposit_recovery":"Assumed proportion refunded at exit; 100% is not guaranteed.",
"ready_buy":"Illustrative completion and fit-out timing; actual availability unknown.",
"ready_lease":"Illustrative lease and fit-out timing; actual availability unknown.",
"ready_flex":"Illustrative operator setup timing; actual availability unknown.",
"gst_rate":"18% standard real-estate services rate from CBIC; selected rate is applied only to modelled taxable items, not completed building/deposits.",
"gst_fitout_recovery":"Depends on eligibility and usable credits. Zero is conservative; fit-out credit may be restricted.",
"gst_recurring_recovery":"Depends on eligible input tax credit and ABC's tax status; zero assumes none recovered.",
"gst_opex_taxable_share":"Not all utilities/services may have equal tax treatment; 100% is illustrative.",
"lease_transaction_charges":"Input quote or legal calculation of agreement charges, separate from advisory fees.",
"managed_transaction_charges":"Input applicable agreement charges separately; zero is not a statutory exemption.",
}

def build_justification(x, name, rows, stat):
    """Decompose the exact run() outputs; component formulas are independently reconciled."""
    rr=[r for r in rows if r["option"]==name]
    area=x.seats*x.area_per_seat
    area_txt=quantity(area)+" sq ft"
    seats_txt=quantity(x.seats)+" seats"
    asset=area*x.purchase_price
    ld=area*x.rent*x.lease_deposit
    md=x.seats*x.managed_seat*x.managed_deposit
    fmt=lambda label,expr,value: {"Component":label,"Calculation":expr,"Amount (₹ crore)":value/CR}
    if name==OPTIONS[0]:
        fit=area*x.purchase_fitout
        upfront=[
            fmt("Property price",f"{area_txt} × {rupees(x.purchase_price)}/sq ft",asset),
            fmt("Acquisition charges",f"{crore(asset)} × {pct(x.purchase_acquisition)}",asset*x.purchase_acquisition),
            fmt("Fit-out",f"{area_txt} × {rupees(x.purchase_fitout)}/sq ft",fit),
            fmt("Other/advisory fees","Entered one-time charge (tax-inclusive)",x.purchase_fees)]
        rent_or_fee=0
        operating=area*x.purchase_opex
        rent_note="No rent on owned property"
        operating_note=f"{area_txt} × {rupees(x.purchase_opex)}/sq ft/month"
        escalation=0
        recovery_formula=f"{crore(asset)} × (1 + {pct(x.appreciation)})^{x.years}"
        exit_formula=f"Gross sale value × {pct(x.selling_cost)}"
    elif name==OPTIONS[1]:
        fit=area*x.lease_fitout
        upfront=[
            fmt("Fit-out",f"{area_txt} × {rupees(x.lease_fitout)}/sq ft",fit),
            fmt("Refundable deposit",f"{area_txt} × {rupees(x.rent)}/sq ft × {quantity(x.lease_deposit)} months",ld),
            fmt("Lease stamp / registration","Entered transaction charge",x.lease_transaction_charges),
            fmt("Other/advisory fees","Entered one-time charge (tax-inclusive)",x.lease_fees)]
        rent_or_fee=area*x.rent
        operating=area*x.lease_opex
        rent_note=f"{area_txt} × {rupees(x.rent)}/sq ft/month"
        operating_note=f"{area_txt} × {rupees(x.lease_opex)}/sq ft/month"
        escalation=x.rental_escalation
        recovery_formula=f"Initial deposit {crore(ld)} × {pct(x.deposit_recovery)}"
        exit_formula="Entered exit / reinstatement charge (tax-inclusive)"
    else:
        fit=x.seats*x.managed_setup
        upfront=[
            fmt("Additional setup",f"{seats_txt} × {rupees(x.managed_setup)}/seat",fit),
            fmt("Refundable deposit",f"{seats_txt} × {rupees(x.managed_seat)}/seat × {quantity(x.managed_deposit)} months",md),
            fmt("Agreement charges","Entered transaction charge",x.managed_transaction_charges),
            fmt("Other/advisory fees","Entered one-time charge (tax-inclusive)",x.managed_fees)]
        rent_or_fee=x.seats*x.managed_seat
        operating=x.seats*x.managed_extra
        rent_note=f"{seats_txt} × {rupees(x.managed_seat)}/seat/month"
        operating_note=f"{seats_txt} × {rupees(x.managed_extra)}/seat/month"
        escalation=x.managed_escalation
        recovery_formula=f"Initial deposit {crore(md)} × {pct(x.deposit_recovery)}"
        exit_formula="Entered exit charge (tax-inclusive)"
    upfront.append(fmt("GST on fit-out/setup",f"{crore(fit)} × {pct(x.gst_rate)}",rr[0]["gst_paid"]))
    assert isclose(sum(r["Amount (₹ crore)"] for r in upfront)*CR,stat["upfront"],abs_tol=.05)
    upfront.append(fmt("Total initial cash","Sum of the above, before GST credits",stat["upfront"]))
    annual=[]
    for y in range(1,x.years+1):
        months=rr[(y-1)*12+1:y*12+1]
        billable=sum(1 for r in months if name!=OPTIONS[1] or r["month"]>x.rent_free)
        annual_rent=billable*rent_or_fee*(1+escalation)**(y-1)
        annual_operating=12*operating*(1+x.inflation)**(y-1)
        gs=sum(r["gst_paid"] for r in months)
        credits=sum(r["gst_credit"] for r in months)
        running=sum(r["recurring"] for r in months)
        assert isclose(annual_rent+annual_operating+gs,running,abs_tol=.05)
        annual.append({"Year":y,"Billed rent/fee months":billable if name!=OPTIONS[0] else 0,
                       "Rent / fee":annual_rent/CR,"Operating / extras":annual_operating/CR,
                       "GST paid":gs/CR,"Gross running cost":running/CR,
                       "GST credit":credits/CR,"Exit cost":sum(r["exit_cost"] for r in months)/CR,
                       "Exit recovery":sum(r["recovery"] for r in months)/CR,
                       "Net cash flow":sum(r["net"] for r in months)/CR})
    total_running=sum(r["recurring"] for r in rr)
    exit_cost=sum(r["exit_cost"] for r in rr)
    steps=[
      fmt("Initial cash","Gross Month 0 payments above",stat["upfront"]),
      fmt("Total running cost",f"Sum of monthly rent/fees, operating and gross GST over {x.years} years",total_running),
      fmt("Exit costs",exit_formula,exit_cost),
      fmt("Gross cash outflow","Initial cash + total running cost + exit costs",stat["gross_outflow"]),
      fmt("Less: expected exit recovery",recovery_formula,-stat["recovery"]),
      fmt("Less: eligible GST credits",f"Fit-out GST × {pct(x.gst_fitout_recovery)}; recurring GST × {pct(x.gst_recurring_recovery)}",-stat["gst_credit"]),
      fmt("Net nominal expenditure","Gross cash outflow − exit recovery − GST credit",stat["net_cost"])]
    bridge=[
      fmt("Initial cash","Month 0: gross upfront payments",stat["upfront"]),
      fmt("Total gross running costs","Sum of all monthly rent/fees, operating costs and GST",total_running),
      fmt("Exit expenses",exit_formula,exit_cost),
      fmt("Less: exit recovery",recovery_formula,-stat["recovery"]),
      fmt("Less: GST credits","Assumed usable credits on fit-out and recurring costs",-stat["gst_credit"])]
    assert isclose(sum(r["Amount (₹ crore)"] for r in bridge)*CR,stat["net_cost"],abs_tol=.05)
    bridge.append(fmt("Net occupancy cost","Sum of the five signed components above",stat["net_cost"]))
    gst_delta=stat["net_gst_cost"]
    assert isclose(stat["net_before_gst"]+gst_delta,stat["net_cost"],abs_tol=.05)
    assert isclose(stat["net_cost"]/(12*x.years*x.seats),stat["average_monthly_per_seat"],abs_tol=.001)
    return dict(upfront=upfront,annual=annual,steps=steps,bridge=bridge,
                rent_note=rent_note,operating_note=operating_note,rent_or_fee=rent_or_fee,operating=operating,
                escalation=escalation,gst_delta=gst_delta,rows=rr)
