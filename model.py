from dataclasses import dataclass
OPTIONS=('Purchase','Traditional lease','Managed workspace')
CR=10_000_000
@dataclass
class Inputs:
    seats:int=1000
    area_per_seat:float=65
    years:int=5
    purchase_price:float=12049
    rent:float=95.9
    managed_seat:float=17420
    acquisition:float=0
    fitout:float=0
    lease_deposit:float=0
    managed_deposit:float=0
    escalation:float=0

def run(x):
    area=x.seats*x.area_per_seat
    rows=[]
    for i,name in enumerate(OPTIONS):
        property_cost=area*x.purchase_price if i==0 else 0
        charges=property_cost*x.acquisition
        fitout=area*x.fitout if i<2 else 0
        monthly=[0,area*x.rent,x.seats*x.managed_seat][i]
        deposit=monthly*[0,x.lease_deposit,x.managed_deposit][i]
        initial=property_cost+charges+fitout+deposit
        fees=sum(monthly*12*(1+x.escalation)**y for y in range(x.years))
        rows.append(dict(option=name,property_cost=property_cost,charges=charges,fitout=fitout,deposit=deposit,monthly=monthly,initial=initial,fees=fees,total=initial+fees))
    return rows
