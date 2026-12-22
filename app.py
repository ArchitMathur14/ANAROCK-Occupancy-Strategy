import streamlit as st
import pandas as pd
from dataclasses import replace
from market import MARKETS,NCR_SUB,SOURCES,MANAGED_RANGES,benchmark
from model import Inputs,run
from reports import OPTIONS, CR, SCOPE, screened, decision_text, excel_report, ppt_report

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
with st.expander("Advanced assumptions (editable; illustrative defaults)",expanded=False):
    st.caption("All other rates are assumptions. Change only the ones you have verified. Fit-out = furnishing and preparing the space; running cost includes maintenance and utility cash expenses.")
    a,b,c=st.columns(3)
    with a:dc=percent("Discount rate (%)",10.,"dc",maxval=30.,help="Time value and opportunity cost of capital.")
    with b:inf=percent("Annual running cost increase (%)",5.,"inf",maxval=30.)
    with c:refund=percent("Refund of security deposit at exit (%)",100.,"refund")
    p,l,f=st.columns(3)
    with p:
        st.markdown("**Purchase assumptions**")
        acq=percent("Acquisition charges (%)",7.,"p_acq",help="Stamp duty, registration and other acquisition costs; illustrative.")
        pf=n("Purchase fit-out (₹/sq ft)",2650,100.,help="Furniture, partitions, lighting and office setup.")
        po=n("Owner running costs (₹/sq ft/mo)",45,1.)
        app=percent("Property price growth per year (%)",4.,"p_app",minval=-30.,maxval=100.)
        sell=percent("Property sale costs (%)",2.,"p_sell")
        pfees=n("Purchase other / advisory fees (₹)",0,10000.)
        pt=n("Purchase readiness (months)",9,1.,help="Estimate; confirm availability and fit-out timeline.")
    with l:
        st.markdown("**Traditional lease assumptions**")
        re=percent("Rent increase per year (%)",5.,"l_re")
        lf=n("Lease fit-out (₹/sq ft)",2650,100.)
        lo=n("Lease running costs (₹/sq ft/mo)",45,1.)
        ld=n("Lease deposit (months' rent)",6,1.)
        free=st.number_input("Rent-free months",0,12*years,0)
        lfees=n("Lease other / advisory fees (₹)",0,10000.)
        lexit=n("Lease exit costs (₹)",0,10000.)
        lt=n("Lease readiness (months)",6,1.)
    with f:
        st.markdown("**Managed workspace assumptions**")
        me=percent("Managed fee increase per year (%)",5.,"m_re")
        md=n("Managed deposit (months' fee)",3,1.)
        ms=n("One-time setup (₹/seat)",0,100.)
        mx=n("Extra services (₹/seat/mo)",0,100.,help="Only enter costs not included in the managed fee.")
        mf=n("Managed other / advisory fees (₹)",0,10000.)
        mex=n("Managed exit costs (₹)",0,10000.)
        mt=n("Managed readiness (months)",3,1.)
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
    st.caption("Purchase stamp duty/registration is already included in Acquisition charges above. No GST on the completed property price or genuinely refundable deposits. Other fees/exit costs are entered inclusive of any applicable taxes. GST rates and credit eligibility must be verified.")
    st.markdown("[CBIC GST rate schedule](https://cbic-gst.gov.in/hindi/gst-goods-services-rates.html) · [CGST Act](https://cbic-gst.gov.in/pdf/CGST-Act-Updated-31082021.pdf)")
x=Inputs(seats=seats,area_per_seat=area,years=years,discount=dc,inflation=inf,purchase_price=purchase,purchase_acquisition=acq,purchase_fitout=pf,purchase_opex=po,appreciation=app,selling_cost=sell,purchase_fees=pfees,rent=rent,rental_escalation=re,lease_fitout=lf,lease_opex=lo,lease_deposit=ld,rent_free=free,lease_fees=lfees,lease_exit=lexit,managed_seat=mr,managed_escalation=me,managed_deposit=md,managed_setup=ms,managed_extra=mx,managed_fees=mf,managed_exit=mex,deposit_recovery=refund,gst_rate=gst if enabled else 0,gst_fitout_recovery=fitcredit,gst_recurring_recovery=recredit,gst_opex_taxable_share=taxshare,lease_transaction_charges=lstamp,managed_transaction_charges=mstamp)
readiness=dict(zip(OPTIONS,(pt,lt,mt)))
rows,stats,winners=screened(x,cap,deadline,readiness)
summary=pd.DataFrame(stats).set_index("option")
st.subheader("2. Financial comparison")
st.caption("GST-inclusive cash payments and NPC after assumed GST credits; corporate income tax not modelled." if enabled and gst>0 else "GST excluded; transaction charges remain included.")
cols=st.columns(3)
for col,(name,row) in zip(cols,summary.iterrows()):
    col.metric(name,f"₹{row.npc/CR:,.2f} Cr",help="Total net occupancy cost in today's money, after estimated sale/refund.")
    col.caption(f"Initial cash: ₹{row.upfront/CR:,.2f} Cr")
metrics={"upfront":"Initial cash","year1_recurring":"Year 1 running costs","gross_outflow":"Gross cash payments","recovery":"Expected exit proceeds/refund","gst_paid":"GST paid (included in gross)","gst_credit":"GST credit recovered","net_cost":f"{years}-year net expenditure","npc":f"{years}-year net present cost"}
display=(summary[list(metrics)]/CR).rename(columns=metrics)
st.dataframe(display.T.style.format("{:,.2f}"),use_container_width=True)
st.caption("Amounts in ₹ crore. Net expenditure subtracts exit proceeds/refund and assumed GST credits; net present cost discounts net cash flows. Initial cash and Year 1 running costs include gross GST.")
st.bar_chart(display[["Initial cash",f"{years}-year net present cost"]])
taxview=summary[["pre_gst_npc","npc"]]/CR
taxview.columns=["NPC before GST (₹ Cr)","NPC after GST and credits (₹ Cr)"]
st.markdown("**GST impact on net present cost**")
st.dataframe(taxview.T.style.format("{:,.2f}"),use_container_width=True)
st.caption("Both scenarios include selected transaction charges; no corporate income-tax shield or exit income tax is modelled.")
st.subheader("3. Recommendation")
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
    df=pd.DataFrame(rows)
    annual=df.assign(year=(df.month+11)//12).groupby(["year","option"],as_index=False)[["upfront","recurring","exit_cost","recovery","net","pv"]].sum()
    st.markdown("**Cumulative cash cost (₹ crore)**")
    st.line_chart((annual.pivot(index="year",columns="option",values="net")/CR).cumsum())
    horizon=[]
    for y in sorted({3,5,10,years}):
        _,ss=run(replace(x,years=y,rent_free=min(x.rent_free,12*y)))
        horizon.extend({"Years":y,"Option":r["option"],"NPC ₹ crore":r["npc"]/CR} for r in ss)
    st.markdown("**Net present cost at different occupancy periods (₹ crore)**")
    st.dataframe(pd.DataFrame(horizon).pivot(index="Years",columns="Option",values="NPC ₹ crore").round(2))
    st.caption("Each period assumes sale/refund at its own end date. Actual lock-ins and renewals must be validated.")
    st.download_button("Download monthly cash flow CSV",df.to_csv(index=False),"cashflows.csv","text/csv")
st.subheader("4. Download the business case")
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
    st.markdown("**Initial cash:** upfront investment and deposits. **Running costs:** recurring rent, fees, maintenance and utilities. **Fit-out:** furnishing and preparing space. **Escalation:** increase in rates over time. **Net present cost:** future net cash outflows expressed in today's money.")
    st.caption(SCOPE)
