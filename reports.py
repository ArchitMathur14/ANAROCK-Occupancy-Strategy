"""On-demand Office exports for the Streamlit app. No external services required."""
from io import BytesIO
from dataclasses import asdict, replace
import math
import xlsxwriter
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_DATA_LABEL_POSITION
from model import run
TAX_SOURCES={"CBIC GST service rates (Heading 9972)":"https://cbic-gst.gov.in/hindi/gst-goods-services-rates.html","CGST Act (credit restrictions, deposits, completed property)":"https://cbic-gst.gov.in/pdf/CGST-Act-Updated-31082021.pdf"}
from market import MARKETS, NCR_SUB, SOURCES, benchmark

CR=10_000_000
OPTIONS=("Purchase","Traditional lease","Managed workspace")
TABS=("Buy","Lease","Managed")
NAVY="#233B50"; BLUE="#336B87"; PALE="#E8F0F4"; GOLD="#FFF2CC"; GRAY="#637582"
SCOPE="Illustrative, unlevered, pre-income-tax nominal cash flows; no time-value-of-money adjustment. Property is sold at the selected horizon; deposits are recovered at the selected rate. GST on fit-out/setup and taxable recurring expenses only, with same-month assumed credit; completed property and refundable deposits excluded. Fees and exit costs entered tax-inclusive. No financing, corporate/exit income tax, replacement fit-out, renewal or pre-occupancy costs. Confirm actual tax eligibility, terms and equivalent area definitions."

def screened(x,budget,deadline,readiness):
    rows,stats=run(x)
    for a in stats:
        a["budget_ok"]=budget==0 or a["upfront"]<=budget*CR
        a["deadline_ok"]=deadline==0 or readiness[a["option"]]<=deadline
    eligible=[a for a in stats if a["budget_ok"] and a["deadline_ok"]]
    best=min((a["net_cost"] for a in eligible),default=None)
    winners=[a["option"] for a in eligible if math.isclose(a["net_cost"],best,rel_tol=0,abs_tol=.01)] if best is not None else []
    return rows,stats,winners

def decision_text(winners,budget,deadline):
    if not winners: return "None meets the entered budget and timing limits"
    if len(winners)>1: return "Tied lowest modelled cost: "+", ".join(winners)
    return ("Lowest modelled cost among screened options: " if budget or deadline else "Lowest modelled cost (budget and timing unspecified): ")+winners[0]

def assumptions(x,client,city,micro,budget,deadline,readiness):
    r,p,f=benchmark(city,x.area_per_seat)
    cap_scope="NCR regional proxy for capital and managed rates." if city in NCR_SUB else "Market-level benchmark."
    rent_source="CBRE Q1 2026 via Table Space." if city in NCR_SUB else "JLL Sep 2026."
    return [
      ("client","Client",client,"Assignment"),
      ("city","Office market",city,"Change market in the dashboard and re-export. " + cap_scope),
      ("micro","Micro-market",micro or "Unspecified","Client input"),
      ("seats","Seats",x.seats,"ABC requirement: 1,000 initially; editable scenario"),
      ("area_per_seat","Chargeable area per seat (sq ft)",x.area_per_seat,"Illustrative; validate against layout"),
      ("years","Occupancy horizon (years)",x.years,"Illustrative; 1–20 years"),
      ("budget","Upfront cash limit (₹ crore)",budget,"0 = unspecified; illustrative if entered"),
      ("deadline","Occupancy deadline (months)",deadline,"0 = unspecified"),
      ("inflation","Annual operating cost increase",x.inflation,"Illustrative"),
      ("purchase_price","Purchase price (₹/sq ft)",x.purchase_price,f"Used rate. Benchmark ₹{p:,.0f}; JLL Dec 2025 USD converted at RBI 89.92. {cap_scope}"),
      ("purchase_acquisition","Purchase acquisition charges (% of price)",x.purchase_acquisition,"Includes stamp duty/registration; illustrative, do not add again"),
      ("purchase_fitout","Purchase fit-out (₹/sq ft)",x.purchase_fitout,"Illustrative fit-out and furnishings"),
      ("purchase_opex","Owner running costs (₹/sq ft/month)",x.purchase_opex,"Illustrative; CAM, utilities and property operating cash costs"),
      ("appreciation","Annual property appreciation",x.appreciation,"Illustrative; resale value uncertain"),
      ("selling_cost","Sale expenses (% of gross sale)",x.selling_cost,"Illustrative"),
      ("purchase_fees","Purchase advisory / other fees (₹)",x.purchase_fees,"Quote needed; 0 means none modelled"),
      ("rent","Base rent (₹/sq ft/month)",x.rent,f"Used rate. Benchmark ₹{r:,.2f}. {rent_source}"),
      ("rental_escalation","Annual rental increase",x.rental_escalation,"Illustrative; actual lease terms may differ"),
      ("lease_fitout","Lease fit-out (₹/sq ft)",x.lease_fitout,"Illustrative"),
      ("lease_opex","Lease running costs (₹/sq ft/month)",x.lease_opex,"Illustrative; CAM, utilities etc."),
      ("lease_deposit","Lease deposit (months of base rent)",x.lease_deposit,"Illustrative; refundable subject to contract"),
      ("rent_free","Rent-free months",x.rent_free,"Only base rent waived, operating costs continue"),
      ("lease_fees","Lease advisory / other fees (₹)",x.lease_fees,"Quote needed; 0 means none modelled"),
      ("lease_exit","Lease exit costs (₹)",x.lease_exit,"Illustrative; reinstatement etc."),
      ("managed_seat","Managed fee (₹/seat/month)",x.managed_seat,f"Used rate. Derived benchmark ₹{f:,.0f}; Knight Frank 2024 cost/sq ft × area per seat. {cap_scope}"),
      ("managed_escalation","Annual managed fee increase",x.managed_escalation,"Illustrative"),
      ("managed_deposit","Managed deposit (months of fee)",x.managed_deposit,"Illustrative"),
      ("managed_setup","Managed setup charge (₹/seat)",x.managed_setup,"Illustrative; additional setup only"),
      ("managed_extra","Extra services (₹/seat/month)",x.managed_extra,"Illustrative; avoid double counting bundled services"),
      ("managed_fees","Managed advisory / other fees (₹)",x.managed_fees,"Quote needed; 0 means none modelled"),
      ("managed_exit","Managed exit costs (₹)",x.managed_exit,"Illustrative"),
      ("deposit_recovery","Deposit recovery at exit",x.deposit_recovery,"Illustrative"),
      ("ready_buy","Purchase readiness (months)",readiness[OPTIONS[0]],"Estimate only; property availability unverified"),
      ("ready_lease","Lease readiness (months)",readiness[OPTIONS[1]],"Estimate only"),
      ("ready_flex","Managed readiness (months)",readiness[OPTIONS[2]],"Estimate only"),
      ("gst_rate","GST rate (0% excludes GST)",x.gst_rate,"Illustrative GST-exclusive inputs; standard real estate services rate 18% per CBIC"),
      ("gst_fitout_recovery","Fit-out/setup GST recovery",x.gst_fitout_recovery,"Client-specific; restrictions apply. Credit assumed usable in same month"),
      ("gst_recurring_recovery","Recurring GST recovery",x.gst_recurring_recovery,"Client-specific eligible credit assumed usable in same month"),
      ("gst_opex_taxable_share","Operating/extras taxable share",x.gst_opex_taxable_share,"Illustrative; operating costs may include differently taxed or exempt items"),
      ("lease_transaction_charges","Lease stamp / registration (₹)",x.lease_transaction_charges,"Enter applicable charges, separate from other fees"),
      ("managed_transaction_charges","Managed agreement charges (₹)",x.managed_transaction_charges,"Enter applicable transaction charges, separate from other fees"),
    ]

PCTS={"inflation","purchase_acquisition","appreciation","selling_cost","rental_escalation","managed_escalation","deposit_recovery","gst_rate","gst_fitout_recovery","gst_recurring_recovery","gst_opex_taxable_share"}
def excel_report(x,client,city,micro,budget,deadline,readiness):
    rows,stats,winners=screened(x,budget,deadline,readiness)
    by_name={r["option"]:r for r in stats}
    by_month={(r["option"],r["month"]):r for r in rows}
    data=assumptions(x,client,city,micro,budget,deadline,readiness)
    buf=BytesIO()
    w=xlsxwriter.Workbook(buf,{"in_memory":True,"strings_to_formulas":False,"strings_to_urls":False})
    fmt=lambda **kw:w.add_format({"font_name":"Arial","font_size":10,"valign":"vcenter",**kw})
    title=fmt(bold=True,font_size=14,font_color=NAVY,bottom=1,bottom_color=BLUE)
    subtitle=fmt(italic=True,font_color=GRAY)
    header=fmt(bold=True,bg_color="#F2F2F2",font_color=NAVY,align="center",text_wrap=True)
    bar=fmt(bold=True,bg_color=NAVY,font_color="white")
    plain=fmt(); note=fmt(font_color=GRAY,text_wrap=True)
    inp=fmt(bg_color=GOLD,font_color="#0000FF",num_format="#,##0.00;(#,##0.00);-")
    input_text=fmt(bg_color=GOLD,font_color="#0000FF")
    pct=fmt(bg_color=GOLD,font_color="#0000FF",num_format="0.0%")
    num=fmt(num_format="#,##0.00;(#,##0.00);-")
    integer=fmt(num_format="#,##0")
    linked=fmt(font_color="#008000",num_format="#,##0.00;(#,##0.00);-")
    total=fmt(bold=True,bg_color=PALE,num_format="#,##0.00;(#,##0.00);-")
    status=fmt(align="right")
    link=fmt(font_color="#0563C1",underline=1)
    def setup(sheet,name,end=4):
        sheet.hide_gridlines(2); sheet.set_default_row(14); sheet.set_column(0,0,2)
        sheet.set_landscape(); sheet.set_margins(.25,.25,.25,.25)
        sheet.write(1,1,name,title)
        for c in range(2,end+1): sheet.write_blank(1,c,None,title)
        sheet.write(2,1,sheet.name,subtitle)
    a=w.add_worksheet("Assumptions"); builds=[w.add_worksheet(t) for t in TABS]; s=w.add_worksheet("Comparison")
    s.activate(); s.set_first_sheet(); s.set_tab_color(NAVY); a.set_tab_color(BLUE)
    setup(a,f"{client}: selected scenario and assumptions",3)
    a.set_column("B:B",46);a.set_column("C:C",26);a.set_column("D:D",86)
    a.write_row(4,1,["Input","Selected value","Basis / source"],header);a.set_row(4,25)
    ar={}
    for i,(key,label,val,basis) in enumerate(data,5):
        ar[key]=i+1
        a.write(i,1,label,plain);a.write(i,2,val,pct if key in PCTS else inp if isinstance(val,(int,float)) else plain if key=="city" else input_text)
        a.write(i,3,basis,note);a.set_row(i,28 if len(basis)>90 else 20)
    # Protect against impossible changes, preserve zero for unspecified optional inputs.
    for key,lo,hi in [("seats",1,100000),("area_per_seat",20,300),("years",1,20),("deposit_recovery",0,1),("appreciation",-.30,1),("rent_free",0,240),("selling_cost",0,1),("purchase_acquisition",0,1),("gst_rate",0,1),("gst_fitout_recovery",0,1),("gst_recurring_recovery",0,1),("gst_opex_taxable_share",0,1),("lease_transaction_charges",0,1e12),("managed_transaction_charges",0,1e12)]:
        rr=ar[key]-1
        a.data_validation(rr,2,rr,2,{"validate":"integer" if key in ("seats","years","rent_free") else "decimal","criteria":"between","minimum":lo,"maximum":hi})
    sources={**SOURCES,**TAX_SOURCES}
    pos=len(data)+7;a.write_row(pos,1,["Market and tax sources","URL"],bar)
    for i,(name,url) in enumerate(sources.items(),pos+1):
        a.write(i,1,name,note);a.write_url(i,2,url,link,"Open source");a.set_row(i,44)
    a.write(pos+len(sources)+2,1,"Model limitations",bar)
    a.merge_range(pos+len(sources)+3,1,pos+len(sources)+6,3,SCOPE,note)
    a.freeze_panes(5,0)
    A=lambda key:f"'Assumptions'!$C${ar[key]}"
    # Formula-based cash schedule, fixed capacity of 20 years. All rows beyond the selected horizon contribute zero.
    n=12*x.years; area=x.seats*x.area_per_seat; asset=area*x.purchase_price
    deposit_l=area*x.rent*x.lease_deposit;deposit_m=x.seats*x.managed_seat*x.managed_deposit
    first=16;last=first+240
    for index,(ws,name) in enumerate(zip(builds,OPTIONS)):
        setup(ws,f"{name}: financial model (₹ unless noted)",16)
        ws.set_column("B:B",34); ws.set_column("C:M",17);ws.set_column("N:N",14);ws.set_column("O:Q",19)
        v=by_name[name]
        for i,label in enumerate(["Metric (₹ crore unless noted)","Upfront cash","Year 1 running cost","Total gross cash outflow","Expected exit recovery","Net nominal expenditure","Unrecovered GST (included in net)","Average monthly cost (₹/seat)"],4):
            ws.write(i,1,label,header if i==4 else plain)
        start=first+1;end=last+1; up=f"SUM(C{start}:G{start})+O{start}"; year1=f"SUM(H{start+1}:I{start+12})+SUM(O{start+1}:O{start+12})"
        for i,(f,cache) in enumerate([
            (f"=({up})/10000000",v["upfront"]/CR),
            (f"=({year1})/10000000",v["year1_recurring"]/CR),
            (f"=(SUM(C{start}:J{end})+SUM(O{start}:O{end}))/10000000",v["gross_outflow"]/CR),
            (f"=SUM(K{start}:K{end})/10000000",v["recovery"]/CR),
            (f"=SUM(L{start}:L{end})/10000000",v["net_cost"]/CR),
            (f"=SUM(N{start}:N{end})/10000000",v["net_gst_cost"]/CR),
            (f"=ROUND(SUM(L{start}:L{end})/({A('years')}*12*{A('seats')}),2)",round(v["average_monthly_per_seat"],2))
        ],5):ws.write_formula(i,2,f,total if i==9 else num,cache)
        ws.merge_range("E5:G5","GST impact (₹ crore)",header)
        for row,label,formula,cache in [(5,"Gross GST paid",f"=SUM(O{start}:O{end})/10000000",v["gst_paid"]/CR),(6,"GST credit recovered",f"=SUM(P{start}:P{end})/10000000",v["gst_credit"]/CR),(7,"Net cost before GST",f"=SUM(Q{start}:Q{end})/10000000",v["net_before_gst"]/CR),(8,"Net cost after GST and credit","=C10",v["net_cost"]/CR)]:
            ws.merge_range(row,4,row,5,label,plain);ws.write_formula(row,6,formula,num,cache)
        ws.write(13,1,"Gross upfront, running costs and payments include GST; net subtracts exit recovery and credits.",subtitle)
        ws.write(14,1,"Month 0 = initial cash. Months beyond selected horizon = zero.",subtitle)
        ws.write_row(15,1,["Month","Property purchase","Acquisition / transaction","Fit-out / setup","Deposit","Other upfront fees","Rent / seat fee","Operating / extras","Exit costs","Recovery","Net outflow","Gross cash payment","Unrecovered GST","GST paid","GST credit","Net cost before GST"],header);ws.set_row(15,30)
        for m in range(241):
            row=first+m; er=row+1; ws.write_number(row,1,m,integer)
            active=0<m<=n; annual=(m-1)//12 if m else 0; zero=0
            a0=[0.0]*9
            area_expr=f"{A('seats')}*{A('area_per_seat')}"
            af=f"INT((B{er}-1)/12)"
            gate=f"AND(B{er}>0,B{er}<={A('years')}*12)"
            terminal=f"B{er}={A('years')}*12"
            if index==0:
                formulas=[f"=IF(B{er}=0,{area_expr}*{A('purchase_price')},0)",
                          f"=C{er}*{A('purchase_acquisition')}",
                          f"=IF(B{er}=0,{area_expr}*{A('purchase_fitout')},0)","=0",
                          f"=IF(B{er}=0,{A('purchase_fees')},0)","=0",
                          f"=IF({gate},{area_expr}*{A('purchase_opex')}*(1+{A('inflation')})^{af},0)",
                          f"=K{er}*{A('selling_cost')}",
                          f"=IF({terminal},{area_expr}*{A('purchase_price')}*(1+{A('appreciation')})^{A('years')},0)"]
                if m==0:a0[:5]=[asset,asset*x.purchase_acquisition,area*x.purchase_fitout,0,x.purchase_fees]
                if active:a0[6]=area*x.purchase_opex*(1+x.inflation)**annual
                if m==n:a0[8]=asset*(1+x.appreciation)**x.years;a0[7]=a0[8]*x.selling_cost
            elif index==1:
                formulas=["=0",f"=IF(B{er}=0,{A('lease_transaction_charges')},0)",f"=IF(B{er}=0,{area_expr}*{A('lease_fitout')},0)",
                          f"=IF(B{er}=0,{area_expr}*{A('rent')}*{A('lease_deposit')},0)",
                          f"=IF(B{er}=0,{A('lease_fees')},0)",
                          f"=IF(AND({gate},B{er}>{A('rent_free')}),{area_expr}*{A('rent')}*(1+{A('rental_escalation')})^{af},0)",
                          f"=IF({gate},{area_expr}*{A('lease_opex')}*(1+{A('inflation')})^{af},0)",
                          f"=IF({terminal},{A('lease_exit')},0)",
                          f"=IF({terminal},$F${start}*{A('deposit_recovery')},0)"]
                if m==0:a0[:5]=[0,x.lease_transaction_charges,area*x.lease_fitout,deposit_l,x.lease_fees]
                if active:a0[5]=area*x.rent*(1+x.rental_escalation)**annual if m>x.rent_free else 0;a0[6]=area*x.lease_opex*(1+x.inflation)**annual
                if m==n:a0[7]=x.lease_exit;a0[8]=deposit_l*x.deposit_recovery
            else:
                formulas=["=0",f"=IF(B{er}=0,{A('managed_transaction_charges')},0)",f"=IF(B{er}=0,{A('seats')}*{A('managed_setup')},0)",
                          f"=IF(B{er}=0,{A('seats')}*{A('managed_seat')}*{A('managed_deposit')},0)",
                          f"=IF(B{er}=0,{A('managed_fees')},0)",
                          f"=IF({gate},{A('seats')}*{A('managed_seat')}*(1+{A('managed_escalation')})^{af},0)",
                          f"=IF({gate},{A('seats')}*{A('managed_extra')}*(1+{A('inflation')})^{af},0)",
                          f"=IF({terminal},{A('managed_exit')},0)",
                          f"=IF({terminal},$F${start}*{A('deposit_recovery')},0)"]
                if m==0:a0[:5]=[0,x.managed_transaction_charges,x.seats*x.managed_setup,deposit_m,x.managed_fees]
                if active:a0[5]=x.seats*x.managed_seat*(1+x.managed_escalation)**annual;a0[6]=x.seats*x.managed_extra*(1+x.inflation)**annual
                if m==n:a0[7]=x.managed_exit;a0[8]=deposit_m*x.deposit_recovery
            for c,(formula,cache) in enumerate(zip(formulas,a0),2):ws.write_formula(row,c,formula,num,cache)
            cf=by_month.get((name,m),{"net":0,"pv":0,"gst_paid":0,"gst_credit":0,"pre_gst_pv":0})
            gst=(a0[2]+a0[5]+a0[6]*x.gst_opex_taxable_share)*x.gst_rate
            credit=gst*(x.gst_fitout_recovery if m==0 else x.gst_recurring_recovery)
            assert math.isclose(gst,cf["gst_paid"],abs_tol=.01) and math.isclose(credit,cf["gst_credit"],abs_tol=.01),(name,m)
            assert math.isclose(sum(a0[:8])-a0[8]+gst-credit,cf["net"],abs_tol=.01), (name,m)
            ws.write_formula(row,14,f"=(E{er}+H{er}+I{er}*{A('gst_opex_taxable_share')})*{A('gst_rate')}",num,gst)
            ws.write_formula(row,15,f"=O{er}*IF(B{er}=0,{A('gst_fitout_recovery')},{A('gst_recurring_recovery')})",num,credit)
            ws.write_formula(row,16,f"=SUM(C{er}:J{er})-K{er}",num,sum(a0[:8])-a0[8])
            ws.write_formula(row,11,f"=SUM(C{er}:J{er})+O{er}-K{er}-P{er}",num,cf["net"])
            ws.write_formula(row,12,f"=SUM(C{er}:J{er})+O{er}",num,sum(a0[:8])+gst)
            ws.write_formula(row,13,f"=O{er}-P{er}",num,gst-credit)
        ws.freeze_panes(first,2)
        ws.autofilter(15,1,last,16)
    setup(s,f"{client}: occupancy decision comparison",4)
    s.set_column("B:B",43);s.set_column("C:E",23)
    s.write(4,1,"Selected market",plain);s.write_formula(4,2,f"={A('city')}",plain,city)
    s.write(5,1,"Occupancy period (years)",plain);s.write_formula(5,2,f"={A('years')}",integer,x.years)
    s.write(6,1,"Required seats",plain);s.write_formula(6,2,f"={A('seats')}",integer,x.seats)
    s.write(7,1,"Estimated chargeable area (sq ft)",plain);s.write_formula(7,2,f"={A('seats')}*{A('area_per_seat')}",integer,area)
    s.write_row(8,1,["Metric (₹ crore unless noted)",*OPTIONS],header);s.set_row(8,30)
    labels=["Upfront cash","Year 1 running cost","Total gross cash outflow","Expected exit recovery","Net nominal expenditure","Unrecovered GST (included in net)","Average monthly cost (₹/seat)"]
    keys=["upfront","year1_recurring","gross_outflow","recovery","net_cost","net_gst_cost","average_monthly_per_seat"]
    for i,(label,key) in enumerate(zip(labels,keys),9):
        s.write(i,1,label,plain)
        for j,(tab,name) in enumerate(zip(TABS,OPTIONS),2):
            cache=by_name[name][key] if key=="average_monthly_per_seat" else by_name[name][key]/CR
            s.write_formula(i,j,f"='{tab}'!C{i-3}",total if key=="net_cost" else num,round(cache,2) if key=="average_monthly_per_seat" else cache)
    s.write(16,1,"GST credits (subtracted in net costs)",plain)
    for j,(tab,name) in enumerate(zip(TABS,OPTIONS),2):s.write_formula(16,j,f"='{tab}'!G7",num,by_name[name]["gst_credit"]/CR)
    for i,label in enumerate(["Readiness estimate (months)","Upfront budget screen","Deadline screen","Eligible net occupancy cost"],17):s.write(i,1,label,plain)
    for j,name in enumerate(OPTIONS,2):
        col=chr(65+j);v=by_name[name];budget_ok=v["budget_ok"];deadline_ok=v["deadline_ok"]
        s.write_formula(17,j,f"={A(['ready_buy','ready_lease','ready_flex'][j-2])}",integer,readiness[name])
        s.write_formula(18,j,f'=IF({A("budget")}=0,"Unspecified",IF({col}10<={A("budget")},"Pass","Exceeds limit"))',status,"Unspecified" if not budget else "Pass" if budget_ok else "Exceeds limit")
        s.write_formula(19,j,f'=IF({A("deadline")}=0,"Unspecified",IF({col}18<={A("deadline")},"Pass","Exceeds limit"))',status,"Unspecified" if not deadline else "Pass" if deadline_ok else "Exceeds limit")
        s.write_formula(20,j,f'=IF(AND({col}19<>"Exceeds limit",{col}20<>"Exceeds limit"),{col}14,"")',num,v["net_cost"]/CR if budget_ok and deadline_ok else "")
    s.write(22,1,"Financial preference (conditional)",bar)
    s.merge_range(23,1,24,4,"",fmt(bold=True,bg_color=PALE,text_wrap=True))
    dec_fmt=fmt(bold=True,bg_color=PALE,text_wrap=True)
    dec='=IF(COUNT(C21:E21)=0,"None meets entered limits",IF(COUNTIFS(C21:E21,">="&MIN(C21:E21),C21:E21,"<="&(MIN(C21:E21)+0.000000001),C21:E21,"<>")>1,"Tie: review equally priced options",INDEX(C9:E9,1,MATCH(MIN(C21:E21),C21:E21,0))))'
    s.write_formula(23,1,dec,dec_fmt,"None meets entered limits" if not winners else "Tie: review equally priced options" if len(winners)>1 else winners[0])
    s.merge_range(26,1,27,4,"Lowest nominal net cost among options passing entered limits. Unspecified limits do not exclude an option. Confirm capital, timetable, market quotes and contract terms before deciding.",note)
    s.merge_range(29,1,33,4,SCOPE,note)
    s.write_row(35,1,["GST comparison (₹ crore)",*OPTIONS],header);s.set_row(35,30)
    for i,(label,key,ref) in enumerate([("Net cost before GST","net_before_gst","G8"),("Gross GST paid","gst_paid","G6"),("GST credits recovered","gst_credit","G7"),("Net cost after GST and credits","net_cost","G9")],36):
        s.write(i,1,label,plain)
        for j,(tab,name) in enumerate(zip(TABS,OPTIONS),2):s.write_formula(i,j,f"='{tab}'!{ref}",total if key=="net_cost" else num,by_name[name][key]/CR)
    s.conditional_format("C19:E20",{"type":"text","criteria":"containing","value":"Exceeds limit","format":fmt(bg_color="#FCE4D6",font_color="#9C0006")})
    chart=w.add_chart({"type":"column"})
    for r,color in [(9,NAVY),(13,BLUE)]:
        chart.add_series({"name":["Comparison",r,1],"categories":["Comparison",8,2,8,4],"values":["Comparison",r,2,r,4],"fill":{"color":color},"border":{"none":True}})
    chart.set_title({"name":"Upfront cash versus net occupancy cost (₹ crore)"});chart.set_legend({"position":"bottom"})
    chart.set_y_axis({"major_gridlines":{"visible":True,"line":{"color":"#E5E7EB"}}});chart.set_x_axis({"major_gridlines":{"visible":False}})
    chart.set_size({"width":720,"height":330});s.insert_chart("B42",chart)
    w.close();return buf.getvalue()

def rgb(c): return RGBColor.from_string(c.lstrip("#"))
def textbox(slide,x,y,w,h,text,size=18,color=NAVY,bold=False,align=PP_ALIGN.LEFT):
    sh=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)); tf=sh.text_frame
    tf.clear();tf.word_wrap=True;tf.margin_left=Pt(0);tf.margin_right=Pt(0);tf.margin_top=Pt(0);tf.margin_bottom=Pt(0)
    p=tf.paragraphs[0];p.text=str(text);p.alignment=align
    for r in p.runs:r.font.name="Arial";r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=rgb(color)
    return sh
def box(slide,x,y,w,h,fill):
    s=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h));s.fill.solid();s.fill.fore_color.rgb=rgb(fill);s.line.fill.background();return s
def header(prs,title,subtitle="",footer="Illustrative scenario; validate client requirements and commercial terms."):
    s=prs.slides.add_slide(prs.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=rgb("#FFFFFF")
    box(s,0,0,13.333,.12,BLUE)
    textbox(s,.60,.42,12.1,.58,title,30,bold=True)
    if subtitle:textbox(s,.60,1.10,12.1,.52,subtitle,16,color=GRAY)
    textbox(s,.60,7.05,11.9,.27,footer,10,color=GRAY)
    return s
def notes(slide,lines,source_urls=()):
    tf=slide.notes_slide.notes_text_frame
    tf.text="Notes\n"+ "\n".join(lines)+ ("\n\nSources\n"+"\n".join(source_urls) if source_urls else "")
def table(slide,x,y,w,h,headers,rows,widths=None,size=17):
    tbl=slide.shapes.add_table(len(rows)+1,len(headers),Inches(x),Inches(y),Inches(w),Inches(h)).table
    if widths:
        for i,cw in enumerate(widths):tbl.columns[i].width=Inches(cw)
    for i,row in enumerate([headers]+rows):
        for j,val in enumerate(row):
            c=tbl.cell(i,j);c.text=str(val);c.fill.solid();c.fill.fore_color.rgb=rgb(NAVY if i==0 else "#F1F5F9" if i%2 else "#FFFFFF")
            c.margin_top=Pt(5);c.margin_bottom=Pt(5);c.margin_left=Pt(9);c.margin_right=Pt(9);c.vertical_anchor=MSO_ANCHOR.MIDDLE
            p=c.text_frame.paragraphs[0];p.alignment=PP_ALIGN.LEFT
            for r in p.runs:r.font.name="Arial";r.font.size=Pt(size);r.font.bold=(i==0);r.font.color.rgb=rgb("#FFFFFF" if i==0 else NAVY)
    return tbl
def money(v):return f"₹{v/CR:,.2f} Cr"
def ppt_report(x,client,city,micro,budget,deadline,readiness):
    _,stats,winners=screened(x,budget,deadline,readiness); st={a["option"]:a for a in stats}
    prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
    # 1. Cover
    s=prs.slides.add_slide(prs.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=rgb(NAVY)
    box(s,.72,1.25,.10,4.6,BLUE)
    textbox(s,1.05,1.25,11.1,.45,"CORPORATE REAL ESTATE ADVISORY",16,"#B9D5E1",True)
    textbox(s,1.05,2.04,11.2,1.65,f"{client[:60]}: office occupancy business case",32 if len(client)>26 else 42,"#FFFFFF",True)
    textbox(s,1.05,4.0,10.9,.6,"Purchase vs traditional lease vs managed workspace",23,"#FFFFFF")
    textbox(s,1.05,4.92,11.1,.55,f"{city}  |  {x.seats:,} seats  |  {x.years}-year horizon",21,"#B9D5E1")
    textbox(s,1.05,6.55,11,.35,"Illustrative business case prepared for discussion",13,"#D9E4EA")
    notes(s,["Only the original 1,000-seat requirement is confirmed. The selected scenario reflects user-entered assumptions."])
    # 2. inputs
    s=header(prs,"Client requirements and assumptions","Selected scenario and commercial rates","Sources: JLL Sep 2026 / Dec 2025; RBI Dec 2025; Knight Frank 2024. NCR submarket rent: CBRE Q1 2026 via Table Space.")
    table(s,.60,1.8,12.1,4.45,["Requirement","Selected assumption","Commercial driver","Selected rate"],[
        ["Office market",city,"Purchase price",f"₹{x.purchase_price:,.0f}/sq ft"],
        ["Seats",f"{x.seats:,}","Monthly base rent",f"₹{x.rent:,.2f}/sq ft"],
        ["Chargeable area",f"{x.seats*x.area_per_seat:,.0f} sq ft","Managed fee",f"₹{x.managed_seat:,.0f}/seat/month"],
        ["Occupancy horizon",f"{x.years} years","Purchase / lease fit-out",f"₹{x.purchase_fitout:,.0f} / ₹{x.lease_fitout:,.0f} per sq ft"],
        ["Upfront budget","Unspecified" if not budget else f"₹{budget:,.2f} Cr","Rent/fee escalation",f"{x.rental_escalation:.1%} / {x.managed_escalation:.1%}"],
        ["Occupancy deadline","Unspecified" if not deadline else f"{deadline} months","Inflation (running costs)",f"{x.inflation:.1%}"],
    ],widths=[2.55,3.25,3,3.3],size=16)
    txt="Managed fee is a derived 2024 occupancy benchmark unless overridden. "
    if city in NCR_SUB:txt+="Purchase and managed benchmarks are regional NCR proxies."
    else:txt+="Rates are market benchmarks unless overridden."
    textbox(s,.60,6.48,12,.42,txt,13,GRAY)
    notes(s,["Area: selected seats × chargeable sq ft/seat. Market prices may use different dates and scope. Validate actual property offers and area conventions.",f"Micro-market: {micro or 'unspecified'}.", "Refer to the Excel assumptions for every selected input."],list(SOURCES.values()))
    # 3. alternatives
    s=header(prs,"Commercial structure of the three options","Costs are compared on the same seating requirement and occupancy period")
    table(s,.60,1.8,12.1,4.65,["Cost / feature","Purchase","Traditional lease","Managed workspace"],[
      ["Upfront cash","Asset purchase, fit-out, fees","Fit-out and deposit","Setup and deposit"],
      ["Recurring costs",f"₹{x.purchase_opex:,.0f}/sq ft/month",f"Rent + ₹{x.lease_opex:,.0f}/sq ft/month",f"Fee + ₹{x.managed_extra:,.0f}/seat/month"],
      ["Escalation",f"{x.inflation:.1%} running cost",f"{x.rental_escalation:.1%} rent",f"{x.managed_escalation:.1%} seat fee"],
      ["Deposit","None modelled",f"{x.lease_deposit:g} months' rent",f"{x.managed_deposit:g} months' fee"],
      ["Exit",f"Sale; {x.appreciation:.1%} annual appreciation","Deposit recovery, exit costs","Deposit recovery, exit costs"],
      ["Control","Owner controls fit-out","Tenant controls fit-out","Agreement determines scope"]
    ],widths=[2.25,3.25,3.3,3.3],size=16)
    notes(s,["Assumed resale costs: {:.1%}. Deposit recovery: {:.1%}. Rent-free months: {}.".format(x.selling_cost,x.deposit_recovery,x.rent_free),"Advisory, setup, additional charges and exit expenses are documented on Excel Assumptions."])
    # 4. financial results
    s=header(prs,f"{x.years}-year financial comparison","₹ crore except per-seat row; nominal cash flows, before corporate income tax")
    table(s,.60,1.75,12.1,4.35,["Measure",*OPTIONS],[
        ["Upfront cash",*[money(st[o]["upfront"]) for o in OPTIONS]],
        ["Year 1 running cost",*[money(st[o]["year1_recurring"]) for o in OPTIONS]],
        ["Gross cash outflow",*[money(st[o]["gross_outflow"]) for o in OPTIONS]],
        ["Exit proceeds / deposits",*[money(st[o]["recovery"]) for o in OPTIONS]],
        ["GST credits recovered",*[money(st[o]["gst_credit"]) for o in OPTIONS]],
        ["Net occupancy cost",*[money(st[o]["net_cost"]) for o in OPTIONS]],
        ["Average monthly cost / seat",*[f"₹{st[o]['average_monthly_per_seat']:,.0f}" for o in OPTIONS]],
    ],widths=[3.4,2.85,2.85,3],size=16)
    textbox(s,.60,6.35,12,.48,"Gross cash includes GST paid; net costs subtract estimated exit proceeds and eligible GST credits.",14,GRAY)
    notes(s,["All results use the same monthly model as the workbook. GST credits reduce net cash flows; upfront budget screens use gross cash including GST. Purchase assumes a sale at the horizon; deposits are refundable at the selected percentage.","The ranking can change with market quotes, appreciation, contract terms and budget."])
    # 5. tax impact
    s=header(prs,"GST and transaction charges","₹ crore; before corporate income tax", "Sources: CBIC GST rate schedule, CGST Act; selected assumptions are illustrative.")
    table(s,.60,1.75,12.1,3.35,["Measure",*OPTIONS],[
      ["Net cost before GST",*[money(st[o]["net_before_gst"]) for o in OPTIONS]],
      ["GST paid (gross)",*[money(st[o]["gst_paid"]) for o in OPTIONS]],
      ["GST credits recovered",*[money(st[o]["gst_credit"]) for o in OPTIONS]],
      ["Net cost after GST and credit",*[money(st[o]["net_cost"]) for o in OPTIONS]],
    ],widths=[3.4,2.85,2.85,3],size=17)
    textbox(s,.60,5.35,12,.48,f"GST: {x.gst_rate:.1%}  |  Fit-out credit: {x.gst_fitout_recovery:.1%}  |  Recurring credit: {x.gst_recurring_recovery:.1%}  |  Taxable operating share: {x.gst_opex_taxable_share:.1%}",15,bold=True)
    textbox(s,.60,5.92,12,.85,f"Purchase acquisition charges: {x.purchase_acquisition:.1%} (incl. stamp/registration). Lease transaction charges: {money(x.lease_transaction_charges)}; managed agreement charges: {money(x.managed_transaction_charges)}. Credits assumed used in the same month; confirm actual eligibility.",14,GRAY)
    notes(s,[SCOPE,"Net cost before GST still includes selected acquisition and transaction charges. All amounts are nominal; no adjustment for timing of payment. Verify GST-exclusive quotations and recoverability before making a decision."],list(TAX_SOURCES.values()))
    # 6. strategic
    s=header(prs,"Strategic trade-offs","Consider affordability, time to occupancy and flexibility separately from cost")
    def budget_status(o):return "Unspecified" if budget==0 else "Pass" if st[o]["budget_ok"] else "Exceeds budget"
    def deadline_status(o):return "Unspecified" if deadline==0 else "Pass" if st[o]["deadline_ok"] else "Exceeds deadline"
    table(s,.60,1.80,12.1,4.65,["Criteria",*OPTIONS],[
        ["Budget screen",*[budget_status(o) for o in OPTIONS]],
        ["Readiness (estimate)",*[f"{readiness[o]:g} months" for o in OPTIONS]],
        ["Deadline screen",*[deadline_status(o) for o in OPTIONS]],
        ["Asset ownership","Yes","No","No"],
        ["Expansion / exit","Requires sale or sublease","Subject to lease terms","Subject to seat commitment"],
        ["Operations","Client manages","Client or vendor manages","Operator manages bundled services"],
    ],widths=[2.65,3.15,3.15,3.15],size=16)
    notes(s,["Readiness is illustrative, not an availability confirmation. Expansion and exit rights depend on the actual contract."])
    # 6. scenarios
    s=header(prs,"Occupancy horizon sensitivity analysis","Net occupancy cost (₹ crore), including GST and credits; exit at each horizon")
    horizons=sorted({3,5,10,x.years})
    vals={o:[] for o in OPTIONS}
    for y in horizons:
        _,tmp=run(replace(x,years=y,rent_free=min(x.rent_free,12*y)))
        for a in tmp:vals[a["option"]].append(a["net_cost"]/CR)
    data=CategoryChartData();data.categories=[f"{y} years" for y in horizons]
    for o in OPTIONS:data.add_series(o,vals[o])
    chart=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(.75),Inches(2.25),Inches(11.9),Inches(4.30),data).chart
    chart.has_legend=False
    for xpos,label,color in [(3.0,"Purchase",NAVY),(5.05,"Traditional lease",BLUE),(7.9,"Managed workspace","#3B9387")]:
        box(s,xpos,1.78,.18,.18,color)
        textbox(s,xpos+.26,1.73,2.65,.36,label,15)
    chart.category_axis.tick_labels.font.name="Arial";chart.category_axis.tick_labels.font.size=Pt(14)
    chart.value_axis.tick_labels.font.name="Arial";chart.value_axis.tick_labels.font.size=Pt(12)
    chart.value_axis.tick_labels.number_format='0'
    for ser,c in zip(chart.series,[NAVY,BLUE,"#3B9387"]):ser.format.fill.solid();ser.format.fill.fore_color.rgb=rgb(c)
    chart.plots[0].has_data_labels=True;chart.plots[0].data_labels.number_format="0.0";chart.plots[0].data_labels.font.name="Arial";chart.plots[0].data_labels.font.size=Pt(11);chart.plots[0].data_labels.position=XL_DATA_LABEL_POSITION.OUTSIDE_END
    notes(s,["Sensitivity holds other assumptions constant and models sale/refund at the end of each horizon. No renewal, expansion, or lock-in constraints are modelled; actual contract rights could invalidate a shorter horizon."])
    # 7. decision
    s=header(prs,"Financial recommendation and next steps","Conditional on selected assumptions and entered feasibility limits")
    title=decision_text(winners,budget,deadline)
    box(s,.60,1.8,12.1,.93,PALE)
    textbox(s,.83,2.00,11.6,.62,title,23,bold=True)
    if len(winners)==1:
        win=st[winners[0]]
        conclusion=f"Estimated upfront cash: {money(win['upfront'])}. Estimated net occupancy cost: {money(win['net_cost'])}."
    else:conclusion="Review the budget, timing constraints and comparable quotations before selecting an option."
    textbox(s,.65,3.0,12,.72,conclusion,20)
    textbox(s,.65,4.03,5.9,.43,"What could change the decision",19,bold=True)
    textbox(s,.65,4.56,5.9,1.8,"• Actual term sheet and workspace quote\n• Capital available and occupancy horizon\n• Resale value, lease escalation and exit rights",17)
    textbox(s,7.0,4.03,5.4,.43,"Next steps",19,bold=True)
    textbox(s,7.0,4.56,5.4,1.8,"• Confirm ABC's budget and required move-in date\n• Obtain comparable property/operator offers\n• Validate legal, technical and tax terms",17)
    notes(s,["This is a financial shortlist result, not an unconditional client instruction. If budget or timing is unspecified, the financial ranking does not establish feasibility.",SCOPE])
    b=BytesIO();prs.save(b);return b.getvalue()
