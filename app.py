import streamlit as st
import pandas as pd
from dataclasses import asdict,replace
from market import MARKETS,NCR_SUB,SOURCES,MANAGED_RANGES,benchmark
from model import Inputs,run

st.set_page_config(page_title="Corporate Occupancy Strategy", page_icon="🏢",layout="wide")
st.title("Corporate Occupancy Strategy")
st.caption("ANAROCK assignment • ABC occupier mandate • Independent analytical prototype")
st.info("Market benchmarks are dated estimates, not binding offers. Only 1,000 seats are confirmed. All other assumptions require client and transaction validation.")
with st.sidebar:
    st.header("Client requirements")
    client=st.text_input("Client","ABC")
    city=st.selectbox("Office market",list(MARKETS))
    micro=st.text_input("Micro-market / property (optional)")
    seats=st.number_input("Required seats",min_value=1,max_value=100000,value=1000,step=100)
    area=st.number_input("Chargeable sq. ft. per seat",min_value=20.,max_value=300.,value=65.,step=5.)
    years=st.slider("Occupancy horizon (years)",1,20,5)
    dc=st.number_input("Discount rate (% effective annual)",0.,30.,10.,.5)/100
    inf=st.number_input("Annual operating-cost inflation (%)",0.,30.,5.,.5)/100
    cap=st.number_input("Maximum upfront cash (₹ crore; 0 = unspecified)",0.,10000.,0.,1.)
    deadline=st.number_input("Occupancy deadline (months; 0 = unspecified)",0,60,0)
rent0,buy0,flex0=benchmark(city,area)
st.subheader(f"{client} | {city}"+(f" · {micro}" if micro else ""))
a,b,c,d=st.columns(4)
a.metric("Required seats",f"{seats:,}")
b.metric("Modelled chargeable area",f"{seats*area:,.0f} sq ft")
c.metric("Horizon",f"{years} years")
d.metric("Discount rate",f"{dc:.1%}")
st.subheader("City benchmarks")
a,b,c=st.columns(3)
a.metric("Purchase benchmark",f"₹{buy0:,}/sq ft")
b.metric("Base rent benchmark",f"₹{rent0:,.1f}/sq ft/mo")
c.metric("Managed benchmark",f"₹{flex0:,.0f}/seat/mo")
st.caption("Purchase: JLL Grade A, Dec 2025, USD converted at 89.92 INR/USD. Rent: JLL Sep 2026, except NCR submarkets (CBRE Q1 2026 via Table Space). Managed: Knight Frank 2024 premium managed occupancy cost × selected area/seat; derived estimate, not a direct seat quote.")
if city in MANAGED_RANGES:
    low,high=MANAGED_RANGES[city]
    st.caption(f"2026 Stylework published managed-office range: ₹{low:,}–₹{high:,}/seat/month (grouped market band where applicable). Cross-check only; override the historical derived benchmark with a comparable actual proposal.")
else:
    st.caption("No 2026 managed-specific range verified for Kolkata; the historical derived benchmark requires particular caution.")
if city in NCR_SUB:
    st.warning("Purchase and managed benchmarks are regional Delhi-NCR proxies, not verified city-specific transactions. Override with a local quote.")
with st.expander("Compare all benchmark markets and sources"):
    st.dataframe(pd.DataFrame([{"Market":k,"Rent ₹/sf/mo":benchmark(k,area)[0],"Purchase ₹/sf":benchmark(k,area)[1],"Managed estimate ₹/seat/mo":benchmark(k,area)[2],"Capital/flex scope":"NCR proxy" if k in NCR_SUB else "Market"} for k in MARKETS]),hide_index=True)
    for name,url in SOURCES.items(): st.markdown(f"- [{name}]({url})")
st.subheader("Commercial inputs")
st.caption("Editable price overrides. Non-market cost defaults are illustrative assumptions. CAM, utilities, maintenance and tax cash costs should be entered without duplication; managed fees are assumed inclusive unless extras are specified.")
p,l,f=st.columns(3)
def num(label,val,step=1.,key=None,minval=0.):
    return st.number_input(label,min_value=float(minval),value=float(val),step=float(step),key=key)
def pct(label,val,key=None,minval=0.):
    return num(label,val,.5,key,minval)/100
with p:
    st.markdown("#### Purchase")
    purchase=num("Capital value (₹/sq ft)",buy0,100.,f"buy_{city}")
    acq=pct("Acquisition charges (% of asset)",7.,"acq")
    pf=num("Purchase fit-out (₹/sq ft)",2650,100.)
    po=num("Owner operating costs (₹/sq ft/month)",45,1.)
    app=pct("Annual property appreciation (%)",4.,"app",-30.)
    sell=pct("Selling costs (% of sale value)",2.,"sell")
    pfees=num("Purchase advisory / other fees (₹)",0,10000.)
    pt=num("Purchase readiness (months; estimate)",9,1.)
with l:
    st.markdown("#### Traditional lease")
    rent=num("Base rent (₹/sq ft/month)",rent0,1.,f"rent_{city}")
    re=pct("Annual rent escalation (%)",5.,"re")
    lf=num("Lease fit-out (₹/sq ft)",2650,100.)
    lo=num("Lease CAM + other operating costs (₹/sq ft/month)",45,1.)
    ld=num("Lease deposit (months of base rent)",6,1.)
    free=st.number_input("Rent-free months",0,12*years,0)
    lfees=num("Lease advisory / other fees (₹)",0,10000.)
    lexit=num("Lease reinstatement & exit costs (₹)",0,10000.)
    lt=num("Lease readiness (months; estimate)",6,1.)
with f:
    st.markdown("#### Managed workspace")
    mr=num("All-in fee (₹/seat/month)",flex0,100.,f"flex_{city}_{area}")
    me=pct("Annual managed fee escalation (%)",5.,"me")
    md=num("Managed deposit (months of fee)",3,1.)
    ms=num("One-time setup (₹/seat)",0,100.)
    mx=num("Extra services (₹/seat/month)",0,100.)
    mf=num("Managed advisory / other fees (₹)",0,10000.)
    mex=num("Managed exit costs (₹)",0,10000.)
    mt=num("Managed readiness (months; estimate)",3,1.)
recovery=st.slider("Deposit recovery at expiry (%)",0,100,100)/100
x=Inputs(seats=seats,area_per_seat=area,years=years,discount=dc,inflation=inf,purchase_price=purchase,purchase_acquisition=acq,purchase_fitout=pf,purchase_opex=po,appreciation=app,selling_cost=sell,purchase_fees=pfees,rent=rent,rental_escalation=re,lease_fitout=lf,lease_opex=lo,lease_deposit=ld,rent_free=free,lease_fees=lfees,lease_exit=lexit,managed_seat=mr,managed_escalation=me,managed_deposit=md,managed_setup=ms,managed_extra=mx,managed_fees=mf,managed_exit=mex,deposit_recovery=recovery)
rows,stats=run(x)
df=pd.DataFrame(rows)
summary=pd.DataFrame(stats).set_index("option")
readiness={"Purchase":pt,"Traditional lease":lt,"Managed workspace":mt}
summary["budget_ok"]=[cap==0 or row.upfront<=cap*1e7 for row in summary.itertuples()]
summary["deadline_ok"]=[deadline==0 or readiness[name]<=deadline for name in summary.index]
feasible=summary[summary.budget_ok & summary.deadline_ok]
t1,t2,t3,t4=st.tabs(["Executive comparison","Cash flow detail","Horizon sensitivity","Strategic assessment"])
with t1:
    st.markdown("### Financial comparison")
    cols=st.columns(3)
    for col,(name,r) in zip(cols,summary.iterrows()):
        col.metric(name,f"₹{r.npc/1e7:,.2f} Cr",help="Present value of net occupancy costs after deposit recovery or property sale.")
        col.caption(f"Upfront cash: ₹{r.upfront/1e7:,.2f} Cr")
    if feasible.empty: st.error("None of the options pass the specified budget and timing filters.")
    else: st.success(f"Lowest modelled net present cost among options passing entered filters: {feasible.npc.idxmin()}. This is a financial result, not a final transaction recommendation.")
    st.caption("I'm not a financial advisor. Obtain property quotations, contract terms, legal, accounting and tax review before acting.")
    display=summary[["upfront","year1_recurring","gross_outflow","recovery","net_cost","npc"]]/1e7
    display.columns=["Upfront cash","Year 1 operating cost","Gross outflow","Exit recovery","Net nominal cost","Net present cost"]
    st.dataframe(display.round(2),use_container_width=True)
    st.caption("Table in ₹ crore. Exit recovery includes property resale or security deposit; selling cost is in gross outflow.")
    st.bar_chart(display[["Upfront cash","Net present cost"]])
    st.dataframe(summary[["equivalent_monthly_per_seat","budget_ok","deadline_ok"]].rename(columns={"equivalent_monthly_per_seat":"Equivalent discounted cost ₹/seat/month","budget_ok":"Budget filter passed","deadline_ok":"Timing filter passed"}).round(2))
with t2:
    annual=df.assign(year=(df.month+11)//12).groupby(["year","option"],as_index=False)[["upfront","recurring","exit_cost","recovery","net","pv"]].sum()
    st.line_chart((annual.pivot(index="year",columns="option",values="net")/1e7).cumsum())
    st.caption("Cumulative nominal net cost (₹ crore), including initial cash and assumed terminal recovery.")
    st.dataframe(annual.round(2),hide_index=True)
    st.download_button("Download monthly cash flow CSV",df.to_csv(index=False),"cashflows.csv","text/csv")
with t3:
    records=[]
    for y in range(1,21):
        _,ss=run(replace(x,years=y,rent_free=min(x.rent_free,12*y)))
        for r in ss: records.append({"Years":y,"Option":r["option"],"NPC ₹ crore":r["npc"]/1e7})
    sensitivity=pd.DataFrame(records)
    st.line_chart(sensitivity.pivot(index="Years",columns="Option",values="NPC ₹ crore"))
    st.caption("Each horizon assumes a sale or refund at its own end date; contract lock-ins and renewals must be confirmed.")
    st.dataframe(sensitivity.pivot(index="Years",columns="Option",values="NPC ₹ crore").round(2))
with t4:
    st.markdown("### Client-driven qualitative assessment")
    st.caption("Set weights and scores after discussion with ABC. Starter scores are illustrative, not market findings. Higher is better.")
    criteria=[("Capital preservation",25,[1,3,5]),("Speed to occupancy",20,[2,3,5]),("Customisation and control",20,[5,4,3]),("Expansion and exit flexibility",20,[1,3,4]),("Operational simplicity",15,[2,2,5])]
    s=[]
    for label,w,defaults in criteria:
        cc=st.columns(4)
        weight=cc[0].number_input(label+" weight",0,100,w,key=label+"w")
        for j,name in enumerate(summary.index):
            v=cc[j+1].slider(label+" · "+name,1,5,defaults[j],key=label+name)
            s.append({"criterion":label,"option":name,"weight":weight,"score":v,"weighted":weight*v})
    score=pd.DataFrame(s).groupby("option")[["weight","weighted"]].sum()
    if score.weight.max(): st.bar_chart(score.weighted/score.weight)
    else: st.warning("Enter at least one non-zero weight.")
    st.caption("Financial ranking and qualitative scores remain separate so unsupported weights cannot silently determine the outcome.")
with st.expander("Model scope, assumptions and limitations"):
    st.markdown("Unlevered, pre-income-tax nominal occupancy cash flows. Cash outflows at month 0 or month-end; annual increases at each anniversary; terminal sale/refund at horizon. No debt, depreciation tax shields, capital-gains tax, GST treatment, renewals, expansion or replacement capex modelled explicitly. Enter applicable nonrecoverable taxes and other cash expenses in the relevant fee/cost field. Occupancy readiness is a separate illustrative feasibility filter; no pre-occupancy carrying/ramp-up costs. Contract commitments are not verified. Financial prices use different source dates and the managed estimate is density-dependent. Formula: discounted cost = sum(net cash outflow / (1 + annual discount rate)^(month/12)).")
st.download_button("Download assumptions and market metadata",pd.DataFrame([{"client":client,"city":city,"micro_market":micro,"source_rent":rent0,"source_capital":buy0,"derived_managed":flex0,**asdict(x)}]).to_csv(index=False),"assumptions.csv","text/csv")
st.download_button("Download financial summary CSV",summary.to_csv(),"summary.csv","text/csv")
