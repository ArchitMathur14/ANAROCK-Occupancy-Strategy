import streamlit as st
import pandas as pd
from dataclasses import replace
from market import MARKETS,NCR_SUB,SOURCES,MANAGED_RANGES,benchmark
from model import Inputs,run
from reports import OPTIONS, CR, SCOPE, screened, decision_text, excel_report, ppt_report, assumptions, PCTS
from justification import price_sources, build_justification, WHY, rupees, crore, pct, quantity

st.set_page_config(page_title="ABC Office Occupancy Strategy",page_icon="🏢",layout="wide")
st.title("Office occupancy strategy")
st.caption("ANAROCK business case | Purchase vs traditional lease vs managed workspace")
st.info("ABC requires 1,000 seats. Location, time horizon, budget and financial terms are illustrative until confirmed.")

with st.sidebar:
    st.header("Client requirements")
    client=st.text_input("Client name","ABC",max_chars=60)
    city=st.selectbox("City / office market",list(MARKETS))
    micro=st.text_input("Specific location (optional)",max_chars=100)
    seats=st.number_input("Seats required",min_value=1,max_value=100000,value=1000,step=100)
    area=st.number_input("Office area per seat (sq ft)",20.,300.,65.,5.,help="Chargeable office space including an allowance for shared facilities.")
    years=st.slider("Occupancy period (years)",1,20,5)
    cap=st.number_input("Initial budget (₹ crore)",0.,10000.,0.,1.,help="0 means no confirmed limit. Enter 25 to test the illustrative ₹25 crore scenario.")
    deadline=st.number_input("Move-in deadline (months)",0,60,0,help="0 means unspecified.")

rent0,buy0,flex0=benchmark(city,area)
st.subheader(f"{client or 'ABC'} — {city}")
a,b,c,d=st.columns(4)
a.metric("Seats",f"{seats:,}")
b.metric("Estimated chargeable area",f"{seats*area:,.0f} sq ft")
c.metric("Occupancy period",f"{years} years")
d.metric("Initial budget",f"₹{cap:g} Cr" if cap else "Unspecified")

st.subheader("1. Property pricing")
st.caption("City selection loads research-backed benchmarks. Edit them to match actual property quotations.")
p,l,f=st.columns(3)
with p:
    purchase=st.number_input("Buy price (₹/sq ft)",0.,value=float(buy0),step=100.,key=f"buy_{city}")
    st.caption(f"Benchmark ₹{buy0:,}/sq ft · JLL Dec 2025")
with l:
    rent=st.number_input("Base rent (₹/sq ft/month)",0.,value=float(rent0),step=1.,key=f"rent_{city}")
    st.caption(f"Benchmark ₹{rent0:,.1f}/sq ft/month · "+("CBRE Q1 2026" if city in NCR_SUB else "JLL Sep 2026"))
with f:
    mr=st.number_input("Managed fee (₹/seat/month)",0.,value=float(flex0),step=100.,key=f"flex_{city}_{area}")
    st.caption(f"Derived benchmark ₹{flex0:,.0f}/seat/month · Knight Frank 2024")
if city in NCR_SUB: st.warning("Purchase and managed benchmarks use regional Delhi-NCR proxies. Replace with a verified local quotation.")
if city in MANAGED_RANGES:
    low,high=MANAGED_RANGES[city]
    st.caption(f"Stylework 2026 operator-published managed fee range: ₹{low:,}–₹{high:,}/seat/month. This is an indicative market band, not a binding quote.")
else:st.caption("No comparable 2026 managed-seat range verified for this market. Validate the historical derived estimate.")
with st.expander("Market benchmark sources and methodology"):
    st.dataframe(pd.DataFrame([{"Market":k,"Buy ₹/sq ft":benchmark(k,area)[1],"Lease ₹/sq ft/mo":benchmark(k,area)[0],"Managed estimate ₹/seat/mo":benchmark(k,area)[2],"Purchase/flex scope":"NCR proxy" if k in NCR_SUB else "Market"} for k in MARKETS]),hide_index=True)
    st.markdown("Purchase: JLL December 2025 Grade A capital values converted from USD at RBI's year-end rate of ₹89.92/USD. Managed: earlier Knight Frank premium managed occupancy cost multiplied by selected chargeable area per seat. Rates vary by property and negotiated services.")
    for name,url in SOURCES.items():st.markdown(f"- [{name}]({url})")
def n(label,val,step=1.,key=None,help=None,minval=0.,maxval=None):
    return st.number_input(label,min_value=float(minval),max_value=float(maxval) if maxval is not None else None,value=float(val),step=float(step),key=key,help=help)
def percent(label,val,key=None,minval=0.,maxval=100.,help=None):
    return n(label,val,.5,key,help,minval,maxval)/100
# Fixed baseline assumptions are deliberately not editable on the dashboard.
# They remain fully documented in the justification panel and exported Excel model.
base=Inputs()
inf,refund=base.inflation,base.deposit_recovery
acq,pf,po,app,sell,pfees,pt=(base.purchase_acquisition,base.purchase_fitout,base.purchase_opex,base.appreciation,base.selling_cost,base.purchase_fees,9)
re,lf,lo,ld,free,lfees,lexit,lt=(base.rental_escalation,base.lease_fitout,base.lease_opex,base.lease_deposit,base.rent_free,base.lease_fees,base.lease_exit,6)
me,md,ms,mx,mf,mex,mt=(base.managed_escalation,base.managed_deposit,base.managed_setup,base.managed_extra,base.managed_fees,base.managed_exit,3)
st.caption("The model uses fixed illustrative assumptions for fit-out, operating costs, deposits, escalation and resale. See the justification panel for values and rationale; edit the exported Excel for a customised financial scenario.")
with st.expander("Taxation and transaction charges",expanded=True):
    st.caption("Illustrative GST overlay, before corporate income tax. Enter GST-exclusive prices. Credits are assumed usable in the same month; initial cash is gross before credits.")
    enabled=st.checkbox("Include GST in financial comparison",value=True)
    a,b,c=st.columns(3)
    with a:gst=percent("GST rate (%)",18.,key="gst_rate")
    with b:fitcredit=percent("Fit-out/setup GST recoverable (%)",0.,key="gst_fitcredit",help="Eligibility depends on asset type and the client's tax position; immovable-property construction credits may be restricted.")
    with c:recredit=percent("Recurring GST recoverable (%)",0.,key="gst_recredit",help="Conservative zero-credit scenario until ABC confirms eligibility. Test 100% if appropriate.")
    a,b,c=st.columns(3)
    with a:taxshare=percent("Operating/extras subject to GST (%)",100.,key="gst_opex",help="Illustrative taxable share; electricity and other items may be treated differently.")
    with b:lstamp=n("Lease stamp/registration (₹)",0,10000.,help="Enter separately from other lease fees.")
    with c:mstamp=n("Managed agreement charges (₹)",0,10000.,help="Enter applicable transaction charges, separate from other fees.")
    st.caption("Purchase stamp duty/registration is already included in the fixed 7% acquisition-charge assumption. No GST on the completed property price or genuinely refundable deposits. Other fees/exit costs are entered inclusive of any applicable taxes. GST rates and credit eligibility must be verified.")
    st.markdown("[CBIC GST rate schedule](https://cbic-gst.gov.in/hindi/gst-goods-services-rates.html) · [CGST Act](https://cbic-gst.gov.in/pdf/CGST-Act-Updated-31082021.pdf)")
x=Inputs(seats=seats,area_per_seat=area,years=years,discount=0,inflation=inf,purchase_price=purchase,purchase_acquisition=acq,purchase_fitout=pf,purchase_opex=po,appreciation=app,selling_cost=sell,purchase_fees=pfees,rent=rent,rental_escalation=re,lease_fitout=lf,lease_opex=lo,lease_deposit=ld,rent_free=free,lease_fees=lfees,lease_exit=lexit,managed_seat=mr,managed_escalation=me,managed_deposit=md,managed_setup=ms,managed_extra=mx,managed_fees=mf,managed_exit=mex,deposit_recovery=refund,gst_rate=gst if enabled else 0,gst_fitout_recovery=fitcredit,gst_recurring_recovery=recredit,gst_opex_taxable_share=taxshare,lease_transaction_charges=lstamp,managed_transaction_charges=mstamp)
readiness=dict(zip(OPTIONS,(pt,lt,mt)))
rows,stats,winners=screened(x,cap,deadline,readiness)
summary=pd.DataFrame(stats).set_index("option")
st.subheader("2. Financial comparison")
st.caption("GST-inclusive cash payments and net occupancy cost after assumed GST credits; corporate income tax not modelled." if enabled and gst>0 else "GST excluded; transaction charges remain included.")
cols=st.columns(3)
for col,(name,row) in zip(cols,summary.iterrows()):
    col.metric(name,f"₹{row.net_cost/CR:,.2f} Cr",help="Total cash paid minus estimated sale/refund and GST credit, without discounting.")
    col.caption(f"Initial cash: ₹{row.upfront/CR:,.2f} Cr")
metrics={"upfront":"Initial cash","year1_recurring":"Year 1 running costs","gross_outflow":"Gross cash payments","recovery":"Expected exit proceeds/refund","gst_paid":"GST paid (included in gross)","gst_credit":"GST credit recovered","net_cost":f"{years}-year net expenditure"}
display=(summary[list(metrics)]/CR).rename(columns=metrics)
st.dataframe(display.T.round(2),use_container_width=True)
st.caption("Amounts in ₹ crore. Net expenditure subtracts exit proceeds/refund and assumed GST credits. No discounting; amounts are nominal. Initial cash and Year 1 running costs include gross GST.")
st.bar_chart(display[["Initial cash",f"{years}-year net expenditure"]])
taxview=summary[["net_before_gst","net_cost"]]/CR
taxview.columns=["Net cost before GST (₹ Cr)","Net cost after GST and credits (₹ Cr)"]
st.markdown("**GST impact on net occupancy cost**")
st.dataframe(taxview.T.round(2),use_container_width=True)
st.caption("Both scenarios include selected transaction charges; no corporate income-tax shield or exit income tax is modelled.")
st.subheader("3. Justification: how each amount is calculated")
st.caption("Every explanation below recalculates from the selected city, seat count, price overrides, tax settings and financial assumptions. Market averages are not property quotations.")
st.markdown("**How the three headline net cost figures are calculated (₹ crore)**")
bridge_rows={}
for v0 in stats:
    d0=build_justification(x,v0["option"],rows,v0)
    bridge_rows[v0["option"]]={line["Component"]:line["Amount (₹ crore)"] for line in d0["bridge"]}
st.dataframe(pd.DataFrame(bridge_rows).round(2),use_container_width=True)
st.caption("Add the signed values in each column: initial cash + running and exit costs − exit recovery and GST credits. The last line is exactly the headline net cost (minor displayed rounding differences may occur).")
with st.expander("Where did the property rates come from?",expanded=True):
    for item in price_sources(x,city):
        st.markdown(f"**{item['Price']} — {item['Selected rate']}**")
        st.write(item["How the benchmark was obtained"])
        st.caption(f"{item['Source / date']} · {item['Status']}")
        if item["Status"].startswith("Manual"):
            st.warning(f"The selected input is not the published benchmark of {item['Research benchmark']}. Record the actual quotation/source before relying on it.")
    if city in MANAGED_RANGES:
        low,high=MANAGED_RANGES[city]
        st.caption(f"Operator-published 2026 managed-office indicative range: ₹{low:,}–₹{high:,}/seat/month (Stylework). Check inclusions, negotiated terms, grade and area comparable to Buy/Lease.")
        if not low<=x.managed_seat<=high:
            st.warning("The selected managed fee falls outside the indicative band; it may still be valid for a particular property or specification, but needs evidence.")
    if micro:
        st.warning("A specific micro-market was entered. Regional benchmarks have not been automatically changed to building-level quotes.")
    st.markdown("**Original research and methodology**")
    for name,url in SOURCES.items():st.markdown(f"- [{name}]({url})")
    st.caption("Rates have different source dates and area definitions. The managed number is a derived premium cost profile, not a direct negotiated per-seat tariff. Confirm all three options use comparable premises and service levels.")

with st.expander("Read-only assumptions and their justification"):
    data=[]
    for key,label,value,basis in assumptions(x,client or "ABC",city,micro,cap,deadline,readiness):
        if key in PCTS:value=pct(value)
        elif isinstance(value,(int,float)):value=quantity(value)
        data.append({"Input":label,"Selected value":str(value),"Why / evidence":WHY.get(key,basis)})
    st.dataframe(pd.DataFrame(data),hide_index=True,use_container_width=True)
    st.caption("Only the original 1,000 seats are client-confirmed. Assumptions are illustrative, not legal rates, property quotations or guaranteed returns. Zero fee means omitted, not free.")

opt_col,h_col=st.columns(2)
with opt_col:
    explained_option=st.selectbox("Explain this option",list(OPTIONS),key="explain_option")
with h_col:
    horizons=sorted({3,5,10,years})
    explain_years=st.selectbox("Explain occupancy period (years)",horizons,index=horizons.index(years),key=f"explain_horizon_{years}")
ex=replace(x,years=explain_years,rent_free=min(x.rent_free,12*explain_years))
if explain_years==years:erows,estats=rows,stats
else:erows,estats=run(ex)
v=next(a for a in estats if a["option"]==explained_option)
detail=build_justification(ex,explained_option,erows,v)
st.markdown(f"**{explained_option} — {ex.seats:,} seats × {quantity(ex.area_per_seat)} sq ft = {quantity(ex.seats*ex.area_per_seat)} sq ft, over {ex.years} years**")
a,b,c=st.columns(3)
a.metric("Initial cash",crore(v["upfront"]))
b.metric("Net nominal expenditure",crore(v["net_cost"]))
c.metric("Average monthly cost per seat",rupees(v["average_monthly_per_seat"]))
def explain_table(items):
    t=pd.DataFrame(items)
    st.dataframe(t.round({"Amount (₹ crore)":2}),hide_index=True,use_container_width=True)

st.markdown("**Step 1 — What must ABC pay upfront?**")
explain_table(detail["upfront"])
st.caption("The initial budget screen uses gross payments, including GST, before any assumed input credit. Refundable deposits are cash committed, not a permanent cost.")
st.markdown("**Step 2 — How are the monthly and annual expenses calculated?**")
st.write(f"Initial monthly rent / fee: {detail['rent_note']} = {rupees(detail['rent_or_fee'])}.")
st.write(f"Initial monthly operating / extra costs: {detail['operating_note']} = {rupees(detail['operating'])}.")
st.write(f"Year 1 GST-exclusive monthly recurring amount: {rupees(detail['rent_or_fee']+detail['operating'])}. Rent / fee escalates by {pct(detail['escalation'])} annually, operating expenses by {pct(ex.inflation)}. GST rate {pct(ex.gst_rate)} applies to the rent/fee and {pct(ex.gst_opex_taxable_share)} of operating/extras.")
if ex.rent_free and explained_option=="Traditional lease":st.caption(f"First {ex.rent_free} months of base rent are waived; operating costs still apply.")
st.write(f"Year 1 running cost (including GST): {crore(v['year1_recurring'])}, calculated by summing the first 12 months.")
ann=pd.DataFrame(detail["annual"])
st.dataframe(ann.round({key:2 for key in ann.columns if key not in ("Year","Billed rent/fee months")}),hide_index=True,use_container_width=True)
st.caption("All money columns are ₹ crore. Annual costs exclude Month 0, shown above. Recovery and GST credit are positive receipts; net cash flow subtracts them.")

st.markdown("**Step 3 — Why is the total expenditure this amount?**")
explain_table(detail["steps"])
st.caption(f"GST paid across the entire period = {crore(v['gst_paid'])} (already included in gross cash payments). Assumed GST credits recovered = {crore(v['gst_credit'])}. Do not add GST again.")

st.markdown("**Step 4 — Final net occupancy cost**")
st.success(f"Therefore, the {ex.years}-year net occupancy cost of {explained_option.lower()} is {crore(v['net_cost'])}, with no discounting.")
st.write(f"Net cost before GST {crore(v['net_before_gst'])} + unrecovered GST {crore(detail['gst_delta'])} = net cost including GST and credits {crore(v['net_cost'])}. Both include transaction charges.")
st.write(f"Average monthly cost per seat = {rupees(v['net_cost'])} ÷ {12*ex.years} months ÷ {ex.seats:,} seats = **{rupees(v['average_monthly_per_seat'])}/seat/month**. This includes the assumed exit recovery; it is not a landlord/operator invoice.")

with st.expander("Inspect any individual monthly cash flow"):
    month=st.number_input("Month number",min_value=0,max_value=12*ex.years,value=1,step=1,key=f"explain_month_{ex.years}")
    r=detail["rows"][month]
    st.write(f"Month {month} gross payments: {rupees(r['upfront']+r['recurring']+r['exit_cost'])}; less exit recovery {rupees(r['recovery'])}; less GST credit {rupees(r['gst_credit'])}.")
    st.write(f"Net cash payment = **{rupees(r['net'])}**. Gross GST already included: {rupees(r['gst_paid'])}.")
    st.caption("A negative net cash flow means ABC receives more cash than it pays in that month.")
    st.dataframe(pd.DataFrame(detail["rows"]).drop(columns=["pv","pre_gst_pv"]),hide_index=True,use_container_width=True)
    st.caption("Monthly detail values are in rupees, not crore. Month 0 is upfront; the final month includes exit cost and recovery.")

st.subheader("4. Recommendation")
message=decision_text(winners,cap,deadline)
if not winners:st.warning(message)
else:st.info(message)
st.caption("Financial shortlist only. Confirm the client's requirements and actual commercial terms before making a transaction decision.")
st.dataframe(pd.DataFrame({
  "Criteria":["Asset ownership","Fit-out responsibility","Operational responsibility","Estimated readiness (months)","Budget / move-in screening","Exit flexibility"],
  "Purchase":["Yes","ABC","ABC / vendor",f"{pt:g}",("Unspecified" if not cap and not deadline else "Not excluded") if summary.loc["Purchase","budget_ok"] and summary.loc["Purchase","deadline_ok"] else "Exceeds limit","Requires sale / disposal"],
  "Traditional lease":["No","ABC","ABC / vendor",f"{lt:g}",("Unspecified" if not cap and not deadline else "Not excluded") if summary.loc["Traditional lease","budget_ok"] and summary.loc["Traditional lease","deadline_ok"] else "Exceeds limit","Lease terms"],
  "Managed workspace":["No","Operator, subject to terms","Operator for bundled services",f"{mt:g}",("Unspecified" if not cap and not deadline else "Not excluded") if summary.loc["Managed workspace","budget_ok"] and summary.loc["Managed workspace","deadline_ok"] else "Exceeds limit","Seat commitment terms"]}),hide_index=True)
with st.expander("Scenario analysis and cash flow detail"):
    df=pd.DataFrame(rows).drop(columns=["pv","pre_gst_pv"])
    annual=df.assign(year=(df.month+11)//12).groupby(["year","option"],as_index=False)[["upfront","recurring","exit_cost","recovery","net"]].sum()
    st.markdown("**Cumulative cash cost (₹ crore)**")
    st.line_chart((annual.pivot(index="year",columns="option",values="net")/CR).cumsum())
    horizon=[]
    for y in sorted({3,5,10,years}):
        _,ss=run(replace(x,years=y,rent_free=min(x.rent_free,12*y)))
        horizon.extend({"Years":y,"Option":r["option"],"Net cost ₹ crore":r["net_cost"]/CR} for r in ss)
    st.markdown("**Net occupancy cost at different occupancy periods (₹ crore)**")
    st.dataframe(pd.DataFrame(horizon).pivot(index="Years",columns="Option",values="Net cost ₹ crore").round(2))
    st.caption("Each period assumes sale/refund at its own end date. Actual lock-ins and renewals must be validated.")
    st.download_button("Download monthly cash flow CSV",df.to_csv(index=False),"cashflows.csv","text/csv")
st.subheader("5. Download the business case")
st.caption("Both reports are generated from the current city, requirements and financial assumptions. Change the dashboard inputs and download again to refresh them.")
a,b=st.columns(2)
args=(x,client or "ABC",city,micro,cap,deadline,readiness)
with a:
    st.markdown("**Excel financial model**")
    st.caption("Five sheets: assumptions, buy, lease, managed workspace and comparison. Formulas remain editable.")
    st.download_button("Download Excel (.xlsx)",data=excel_report(*args),file_name="ABC_Occupancy_Business_Case.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary")
with b:
    st.markdown("**Executive presentation**")
    st.caption("Eight editable slides with the selected scenario, financial comparison, strategic trade-offs and conditional recommendation.")
    st.download_button("Download PowerPoint (.pptx)",data=ppt_report(*args),file_name="ABC_Occupancy_Business_Case.pptx",mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",type="primary")
with st.expander("Financial terms and model limitations"):
    st.markdown("**Initial cash:** upfront investment and deposits. **Running costs:** recurring rent, fees, maintenance and utilities. **Fit-out:** furnishing and preparing space. **Escalation:** increase in rates over time. **Net occupancy cost:** all cash payments less refunds, sale proceeds and GST credits; no adjustment for the time value of money.")
    st.caption(SCOPE)
