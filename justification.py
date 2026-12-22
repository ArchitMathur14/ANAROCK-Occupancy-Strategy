from market import MARKETS, FX, NCR_SUB, benchmark
from model import CR

def price_sources(x,city):
    r,u,f=MARKETS[city]; br,bp,bf=benchmark(city,x.area_per_seat)
    return [
      {'Rate':'Purchase ₹/sq ft','Selected':x.purchase_price,'Benchmark':bp,'Calculation':f'USD {u} × INR {FX} = INR {u*FX:,.2f}, rounded','Source':'JLL Dec 2025 capital values; RBI FX'+(' (NCR proxy)' if city in NCR_SUB else '')},
      {'Rate':'Rent ₹/sq ft/month','Selected':x.rent,'Benchmark':br,'Calculation':f'Published regional rent: {r}','Source':'CBRE Q1 2026 via Table Space' if city in NCR_SUB else 'JLL Sep 2026'},
      {'Rate':'Managed ₹/seat/month','Selected':x.managed_seat,'Benchmark':bf,'Calculation':f'INR {f} × {x.area_per_seat} sq ft/seat','Source':'Knight Frank 2024 premium occupancy cost; derived estimate, not quote'}]

def breakdown(x,r):
    a=x.seats*x.area_per_seat
    return [('Property price',f'{a:,.0f} sq ft × ₹{x.purchase_price:,.2f}' if r['property_cost'] else 'Not applicable',r['property_cost']),('Acquisition charges',f'Property price × {x.acquisition:.2%}',r['charges']),('Fit-out',f'{a:,.0f} sq ft × ₹{x.fitout:,.2f}' if r['option']!='Managed workspace' else 'Not separately included',r['fitout']),('Security deposit','Monthly fee × selected deposit months',r['deposit']),('Initial cash','Sum of the above',r['initial']),('Contract payments',f'₹{r["monthly"]:,.2f}/month × 12 × sum of annual escalation factors for {x.years} years ({x.escalation:.2%}/year)',r['fees']),('Total expenditure','Initial cash + contract payments',r['total'])]
