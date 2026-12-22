import streamlit as st
import pandas as pd
import altair as alt
from model import Inputs, calculate, timeline, inr, crore, CR, OPTIONS

st.set_page_config(page_title="ABC | Pune office occupancy",layout="wide",initial_sidebar_state="expanded")
st.markdown("""
<style>
.block-container{max-width:1300px;padding-top:2rem;padding-bottom:2rem}
[data-testid="stSidebar"]{background:#eef3f6;border-right:1px solid #dce4e9}
[data-testid="stMetric"]{background:#f4f7f9;border:1px solid #dbe4ea;border-radius:10px;padding:15px 18px}
[data-testid="stMetricValue"]{font-size:2rem;font-weight:650}
h1,h2,h3{color:#16354a;letter-spacing:-.025em}
[data-testid="stMetricLabel"]{color:#385366}
</style>
""",unsafe_allow_html=True)
PALETTE=["#24465e","#397f91","#a47944"]
BUY_URL="https://www.bagmanereit.com/media/investor_reports/Final_Offer_Document.pdf#page=193"
FX_URL="https://sansad.in/getFile/lsapps/loksabhaquestions/annex/187/AU3789_jfVKF5.pdf"
LEASE_URL="https://assets.cushmanwakefield.com/-/media/cw/marketbeat-pdfs/2026/q3/apac-and-gc/india---pune---office---q3-2026.pdf#page=2"
FLEX_URL="https://www.aprea.asia/images/Files/Strong_Demand_keep_Occupancy_in_Flex_Spaces_over_80_across_markets-_Knight_Frank_India_Report.pdf#page=3"
STAMP_URL="https://old-lj.maharashtra.gov.in/Site/Upload/Acts/Act_No_60_of_1958_13-03-2026.pdf"
IGR_URL="https://www.igrmaharashtra.gov.in/"
GST_URL="https://cbic-gst.gov.in/hindi/gst-goods-services-rates.html"
ACT_URL="https://cbic-gst.gov.in/pdf/CGST-Act-Updated-01082021.pdf#page=202"
FIT_URL="https://digital.cushmanwakefield.com/fitoutcostguide-03-2026-apac-regional-en-content-pds-office/24-25/"
PURCHASE_LEVIES="https://www.magicbricks.com/blog/stamp-duty-charges-in-pune/128501.html"

with st.sidebar:
    st.markdown("### Client requirements")
    st.markdown("**ABC · Pune**")
    seats=st.number_input("Seats required", min_value=1,max_value=100000,value=1000,step=100)
    area=st.number_input("Chargeable sq ft per seat",min_value=20.0,max_value=300.0,value=90.0,step=5.0)
    years=st.slider("Occupancy period (years)",1,5,5,help="Limited to single agreements of up to 60 months for the indicative managed licence duty.")
    st.markdown("### Market rates")
    int_price=st.number_input("Purchase (₹/sq ft)",min_value=1.0,value=10071.0,step=100.0)
    rent=st.number_input("Lease (₹/sq ft/month)",min_value=0.01,value=92.20,step=1.0,format="%.2f")
    managed=st.number_input("Managed (₹/sq ft/month)",min_value=0.01,value=215.0,step=5.0,format="%.2f")
    st.caption("Editable quotes. Defaults match the uploaded Pune workbook.")
    tax=st.radio("Comparison basis",["Including GST","Excluding GST"],horizontal=False)
    st.caption("GST exclusion is a comparison view, not a finding of credit eligibility.")

x=Inputs(int(seats),float(area),int(years),float(int_price),float(rent),float(managed),tax=="Including GST")
d=calculate(x)
p,l,m=d["options"]
best=min(d["options"], key=lambda r:r["selected"])
st.caption("ANAROCK BUSINESS CASE  /  CORPORATE OFFICE ADVISORY")
st.title("Buy, lease or managed workspace?")
st.markdown(f"**ABC · Pune · {x.seats:,} seats · {d['area']:,.0f} sq ft · {x.years} years**")
st.caption("Indicative Grade A market benchmarks, not property quotations. Completed property acquisition assumed.")
summary, details, evidence=st.tabs(["Executive comparison","Calculation breakdown","Sources & next steps"])

with summary:
    for c,r in zip(st.columns(3),d["options"]):
        c.metric(r["option"],crore(r["selected"]))
        c.caption("Acquisition + duties + registration" if r is p else f"{crore(r['monthly'])} / month before GST and duty")
    st.info(f"**Lowest included expenditure: {best['option']} ({crore(best['selected'])}).** "
            "This is a preliminary comparison, not a final occupancy recommendation. Purchase retains ownership; managed pricing reflects a broader service package.")
    st.markdown("### Expenditure comparison")
    data=[]
    for r in d["options"]:
        for label,key,idx in [("Property price / contract fees","base",0),("Stamp duty & registration","duty",1),("GST","gst",2)]:
            v=r[key]+(r["registration"] if key=="duty" else 0)
            if key=="gst" and not x.include_gst: v=0
            data.append({"Option":r["option"],"Component":label,"₹ crore":v/CR,"Order":idx})
    df=pd.DataFrame(data)
    chart=alt.Chart(df).mark_bar(size=75,cornerRadiusTopLeft=3,cornerRadiusTopRight=3).encode(
        x=alt.X("Option:N",sort=list(OPTIONS),title=None,axis=alt.Axis(labelAngle=0)),
        y=alt.Y("₹ crore:Q",title="₹ crore",axis=alt.Axis(grid=True)),
        color=alt.Color("Component:N",scale=alt.Scale(domain=["Property price / contract fees","Stamp duty & registration","GST"],range=PALETTE),legend=alt.Legend(orient="bottom")),
        order=alt.Order("Order:Q"),tooltip=["Option","Component",alt.Tooltip("₹ crore:Q",format=",.2f")]
    ).properties(height=300)
    st.altair_chart(chart,use_container_width=True)
    def summary_frame():
        labels=[("Property price / contract fees","base"),("Stamp duty (indicative)","duty"),("Registration included","registration"),("Total excluding GST","ex_gst"),("GST (illustrative)","gst"),("Total including GST","incl_gst")]
        return pd.DataFrame({r["option"]:[round(r[k]/CR,4) for _,k in labels] for r in d["options"]},index=[n for n,_ in labels])
    st.dataframe(summary_frame().style.format("{:,.2f}"),use_container_width=True)
    st.caption("All figures in ₹ crore. Lease and managed registration/local levies not included; no GST on completed-property purchase; 18% modelled on quoted recurring fees assuming GST-exclusive pricing.")
    st.markdown("### Expenditure by occupancy period")
    hist=pd.DataFrame([{"Years":y,"Option":r["option"],"₹ crore":r["selected"]/CR} for y,rs in timeline(x) for r in rs])
    fig=alt.Chart(hist).mark_line(point=True,strokeWidth=3).encode(
        x=alt.X("Years:O",title="Occupancy period (years)"),
        y=alt.Y("₹ crore:Q",title="₹ crore",scale=alt.Scale(zero=True)),
        color=alt.Color("Option:N",scale=alt.Scale(domain=list(OPTIONS),range=PALETTE),legend=alt.Legend(orient="bottom")),
        tooltip=["Option","Years",alt.Tooltip("₹ crore:Q",format=",.2f")]
    ).properties(height=275)
    st.altair_chart(fig,use_container_width=True)
    st.caption("Fresh illustrative 1–5 year agreements, flat contract rates. Not a renewal forecast; no escalation, deposits, fit-out, separate facility costs or sale proceeds.")
    export=summary_frame().reset_index().rename(columns={"index":"Metric (₹ crore)"})
    st.download_button("Download comparison (CSV)",export.to_csv(index=False).encode("utf-8-sig"),"ABC_Pune_comparison.csv","text/csv")

def row(label,formula,value):
    return {"Item":label,"Calculation":formula,"Amount":inr(value)}
def table(rows):
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True,
                 column_config={"Calculation":st.column_config.TextColumn(width="large")})
with details:
    st.markdown("### Purchase")
    table([
        row("Property purchase",f"{d['area']:,.0f} sq ft × ₹{x.purchase_psf:,.2f}",p["base"]),
        row("Basic stamp duty","Property benchmark value × 5%",d["basic"]),
        row("Local body charge (provisional)","Property benchmark value × 1%",d["local"]),
        row("Metro cess (provisional)","Property benchmark value × 1%",d["metro"]),
        row("Total stamp duty","Sum of three components",p["duty"]),
        row("Registration","1% of assumed value, capped at ₹30,000 (workbook scenario)",p["registration"]),
        row("GST","Completed building: outside GST scope",0),
        row("Total included acquisition cost","Price + stamp duty + registration",p["selected"]),
    ])
    st.caption("Assumes one completed property in PMC/PCMC, with transaction value used as the assessable proxy. Confirm actual Ready Reckoner valuation, local levies and registration at IGR.")
    st.markdown("### Conventional lease")
    table([
        row("Monthly base rent",f"{d['area']:,.0f} sq ft × ₹{x.rent_psf_month:,.2f}",l["monthly"]),
        row("Annual base rent","Monthly rent × 12",l["monthly"]*12),
        row("Contract rent",f"Annual rent × {x.years}",l["base"]),
        row("Estimated property value for duty","Area × JLL-derived purchase price (proxy)",d["property_value"]),
        row("Assessable portion","Proxy property value × 10%",d["lease_assessable"]),
        row("Basic stamp duty","Assessable portion × 5% (Art. 36)",l["duty"]),
        row("GST","Contract rent × 18%",l["gst"]),
        row("Total excluding GST","Contract rent + basic duty",l["ex_gst"]),
        row("Total including GST","Contract rent + basic duty + GST",l["incl_gst"]),
    ])
    st.caption("Article 36 scenario assumes a fresh lease of no more than 5 years, no specifically stated renewal extending the term, and no deposits/premiums affecting assessment. Additional levies and registration require a quote.")
    st.markdown("### Managed workspace")
    table([
        row("Derived monthly rate per seat",f"₹{x.managed_psf_month:,.2f} × {x.sqft_per_seat:g} sq ft",d["managed_per_seat"]),
        row("Monthly managed fee",f"Rate per seat × {x.seats:,} seats",m["monthly"]),
        row("Annual managed fee","Monthly fee × 12",m["monthly"]*12),
        row("Contract payments",f"Annual fee × {x.years}",m["base"]),
        row("Indicative licence duty","Contract fee × 0.25% (Art. 36A)",m["duty"]),
        row("GST","Contract fee × 18% (assumed GST-exclusive)",m["gst"]),
        row("Total excluding GST","Contract fee + licence duty",m["ex_gst"]),
        row("Total including GST","Contract fee + licence duty + GST",m["incl_gst"]),
    ])
    st.caption("Only applicable if the contract qualifies as a leave and licence agreement for up to 60 months. Deposits can affect duty; a service agreement may be treated differently.")

with evidence:
    st.markdown("### Price evidence")
    st.markdown(f"""
| Price | Workbook basis | Source |
|---|---|---|
| Purchase ₹10,071/sq ft | US$112 × ₹89.92/USD = ₹10,071.04, rounded | [JLL, Dec 2025, Bagmane REIT p.193]({BUY_URL}); [RBI exchange rate via Parliament]({FX_URL}) |
| Lease ₹92.20/sq ft/month | Stock-weighted Grade A rental | [Cushman & Wakefield, Q3 2026]({LEASE_URL}) |
| Managed ₹215/sq ft/month | Grade A luxury flex occupancy benchmark, 2024 | [Knight Frank cost profiling, p.3]({FLEX_URL}) |
| Area per seat 90 sq ft | Planning assumption from workbook, not an approved layout | ABC requirement to confirm |
""")
    st.caption("Dates and cost bases differ. A manually edited rate is a scenario override, not a published rate.")
    st.markdown("### Why rent alone is not directly comparable with managed occupancy")
    st.markdown(f"Knight Frank's 2024 Pune Grade A cost profile compares standard lease at **₹224** and luxury managed at **₹215** per sq ft per month. These are broader historical occupancy cost profiles, not base rent. [Source]({FLEX_URL}).")
    c1,c2=st.columns(2)
    c1.metric("Standard lease occupancy benchmark", "₹224 / sq ft / mo")
    c2.metric("Managed occupancy benchmark", "₹215 / sq ft / mo")
    st.caption("This paired observation is context only. It is not added to the current workbook figures.")
    st.markdown("### Fit-out cost evidence")
    st.markdown(f"Cushman & Wakefield's 2026 APAC guide gives Pune all-in fit-out benchmarks of US$35 (basic hybrid), US$65 (collaborative hybrid) and US$129 (advanced hybrid) per sq ft. [Source, pp.24–25]({FIT_URL}).")
    fit=pd.DataFrame({"Fit-out standard":["Basic hybrid","Collaborative hybrid","Advanced hybrid"],"USD / sq ft":[35,65,129],"Indicative INR / sq ft at ₹89.92/USD":[35*89.92,65*89.92,129*89.92]})
    st.dataframe(fit.style.format({"Indicative INR / sq ft at ₹89.92/USD":"{:,.0f}"}),hide_index=True,use_container_width=True)
    st.caption("FX is the Dec 2025 reference rate. Actual fit-out area and property delivery condition are unknown; no automatic addition to purchase or lease.")
    st.markdown("### Statutory basis")
    st.markdown(f"""
- [Maharashtra Stamp Act]({STAMP_URL}), Articles 25, 36 and 36A. The purchase 7% split and registration cap are provisional workbook assumptions; [Pune published rate reference]({PURCHASE_LEVIES}) and [IGR Maharashtra]({IGR_URL}) for confirmation.
- [CBIC GST rate schedule]({GST_URL}), Heading 9972; [CGST Act, Schedule III]({ACT_URL}) for completed building sale. The managed contract's GST classification, quote tax basis and ABC's ITC eligibility require confirmation.
""")
    st.markdown("### What ABC should clarify before ANAROCK recommends an option")
    checklist=pd.DataFrame([
      ["Client","Budget, occupancy tenure, location, timeline, expansion needs"],
      ["Purchase","Completed building, valuation, fit-out condition, statutory fees, maintenance, ownership strategy"],
      ["Conventional lease","Actual rent, fit-out, CAM/utilities, deposit, escalation, lock-in, duty and registration"],
      ["Managed workspace","Per-seat quotation, services included, tax basis, deposit, term/lock-in, scalability and contract type"],
    ],columns=["Workstream","Confirmation required"])
    st.dataframe(checklist,hide_index=True,use_container_width=True,column_config={"Confirmation required":st.column_config.TextColumn(width="large")})
    st.success("Next step: obtain comparable 1,000-seat proposals in the same Pune micro-market, then compare the complete costs and commercial terms. No final recommendation should be based on the headline totals alone.")
