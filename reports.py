from io import BytesIO
from model import run,CR
from justification import price_sources,breakdown
from market import SOURCES
import xlsxwriter
from pptx import Presentation
from pptx.util import Inches,Pt

def excel_report(x,city,client,budget=0):
    out=BytesIO(); w=xlsxwriter.Workbook(out,{'in_memory':True}); a=w.add_worksheet('Assumptions'); head=w.add_format({'bold':True,'bg_color':'#17365D','font_color':'white'}); num=w.add_format({'num_format':'#,##0.00'}); a.set_column('A:A',35); a.set_column('B:B',20); a.set_column('C:C',95)
    a.write_row(0,0,['Input','Value','Basis'],head)
    fields=[('Seats',x.seats,'Client input'),('Area per seat',x.area_per_seat,'Planning assumption'),('Years',x.years,'Client input'),('Purchase rate',x.purchase_price,'See market source below'),('Rent',x.rent,'See market source below'),('Managed fee',x.managed_seat,'See market source below'),('Acquisition %',x.acquisition,'Quoted terms only; zero excluded'),('Fit-out rate',x.fitout,'Quoted terms only'),('Lease deposit months',x.lease_deposit,'Quoted terms only'),('Managed deposit months',x.managed_deposit,'Quoted terms only'),('Escalation',x.escalation,'Quoted terms only')]
    for i,v in enumerate(fields,1): a.write_row(i,0,v)
    for i,v in enumerate(price_sources(x,city),14): a.write_row(i,0,[v['Rate'],v['Benchmark'],v['Calculation']+'; '+v['Source']])
    for i,(n,u) in enumerate(SOURCES.items(),19): a.write(i,0,n); a.write_url(i,2,u)
    a.write(28,0,'Scope'); a.write(28,2,'Unquoted costs and taxes excluded; deposits paid included; no refunds assumed.')
    names=['Buy','Lease','Managed']; rows=run(x)
    for i,(name,r) in enumerate(zip(names,rows)):
        s=w.add_worksheet(name); s.set_column('A:A',32); s.set_column('B:B',22); s.write_row(0,0,['Component','INR'],head)
        area='Assumptions!B2*Assumptions!B3'; monthly=['0',area+'*Assumptions!B6','Assumptions!B2*Assumptions!B7'][i]
        formulas=[area+'*Assumptions!B5' if i==0 else '0','B2*Assumptions!B8',area+'*Assumptions!B9' if i<2 else '0',monthly+'*'+['0','Assumptions!B10','Assumptions!B11'][i],'SUM(B2:B5)',monthly,'B7*12*IF(Assumptions!B12=0,Assumptions!B4,((1+Assumptions!B12)^Assumptions!B4-1)/Assumptions!B12)','B6+B8']
        keys=['property_cost','charges','fitout','deposit','initial','monthly','fees','total']
        for j,(label,f,k) in enumerate(zip(['Property price','Acquisition charges','Fit-out','Deposit','Initial cash','Monthly contract fee','Contract payments','Total expenditure'],formulas,keys),1): s.write(j,0,label); s.write_formula(j,1,'='+f,num,r[k])
    s=w.add_worksheet('Comparison'); s.set_column('A:D',28); s.write_row(0,0,['Option','Initial cash ₹ Cr','Contract payments ₹ Cr','Total expenditure ₹ Cr'],head)
    for i,(name,r) in enumerate(zip(names,rows),1):
        s.write(i,0,r['option'])
        for j,(cell,key) in enumerate(zip(['B6','B8','B9'],['initial','fees','total']),1): s.write_formula(i,j,f'={name}!{cell}/{CR}',num,r[key]/CR)
    w.close(); return out.getvalue()

def ppt_report(x,city,client,budget=0):
    p=Presentation(); p.slide_width=Inches(13.33); p.slide_height=Inches(7.5)
    def slide(title,lines):
        s=p.slides.add_slide(p.slide_layouts[5]); s.shapes.title.text=title
        t=s.shapes.add_textbox(Inches(.65),Inches(1.5),Inches(12),Inches(5.6)).text_frame; t.word_wrap=True
        for i,line in enumerate(lines):
            q=t.paragraphs[0] if i==0 else t.add_paragraph(); q.text=line; q.font.size=Pt(20); q.space_after=Pt(12)
    rows=run(x)
    slide('Office occupancy strategy',[f'{client} | {city}',f'{x.seats:,} seats | {x.seats*x.area_per_seat:,.0f} sq ft | {x.years} years','Market benchmark comparison; not a property quotation.'])
    slide('Market pricing',[f"{r['Rate']}: ₹{r['Selected']:,.2f} | {r['Calculation']} | {r['Source']}" for r in price_sources(x,city)])
    for r in rows: slide(r['option'],[f'{n}: ₹{v/CR:,.2f} Cr — {f}' for n,f,v in breakdown(x,r)])
    slide('Financial comparison',[f"{r['option']}: ₹{r['total']/CR:,.2f} Cr total | ₹{r['initial']/CR:,.2f} Cr initial" for r in rows]+['Deposits included as cash paid; no refund assumed.'])
    slide('Scope and limitations',['Unquoted fit-out, acquisition charges, deposits and escalation default to excluded.','Taxes and separate operating expenses excluded.','Purchase retains ownership; no asset value offset.','Obtain property-specific quotations before making a decision.'])
    out=BytesIO(); p.save(out); return out.getvalue()
