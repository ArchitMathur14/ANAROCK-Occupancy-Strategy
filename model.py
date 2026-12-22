"""Unlevered nominal cash flow model in INR, positive values are costs."""
from dataclasses import dataclass, replace
@dataclass
class Inputs:
    seats:int=1000
    area_per_seat:float=65
    years:int=5
    discount:float=.10
    inflation:float=.05
    purchase_price:float=12049
    purchase_acquisition:float=.07
    purchase_fitout:float=2650
    purchase_opex:float=45
    appreciation:float=.04
    selling_cost:float=.02
    purchase_fees:float=0
    rent:float=95.9
    rental_escalation:float=.05
    lease_fitout:float=2650
    lease_opex:float=45
    lease_deposit:float=6
    rent_free:int=0
    lease_fees:float=0
    lease_exit:float=0
    managed_seat:float=17420
    managed_escalation:float=.05
    managed_deposit:float=3
    managed_setup:float=0
    managed_extra:float=0
    managed_fees:float=0
    managed_exit:float=0
    deposit_recovery:float=1
def run(x):
    area=x.seats*x.area_per_seat
    n=12*x.years
    asset=area*x.purchase_price
    ld=area*x.rent*x.lease_deposit
    md=x.seats*x.managed_seat*x.managed_deposit
    initial={"Purchase":asset*(1+x.purchase_acquisition)+area*x.purchase_fitout+x.purchase_fees,
             "Traditional lease":area*x.lease_fitout+ld+x.lease_fees,
             "Managed workspace":x.seats*x.managed_setup+md+x.managed_fees}
    rows=[]
    for name, upfront in initial.items():
        rows.append(dict(option=name,month=0,upfront=upfront,recurring=0,exit_cost=0,recovery=0,net=upfront,pv=upfront))
        for m in range(1,n+1):
            year=(m-1)//12
            inf=(1+x.inflation)**year
            exit_cost=recovery=0
            if name=="Purchase":
                recurring=area*x.purchase_opex*inf
                if m==n:
                    sale=asset*(1+x.appreciation)**x.years
                    exit_cost=sale*x.selling_cost
                    recovery=sale
            elif name=="Traditional lease":
                recurring=area*x.lease_opex*inf
                if m>x.rent_free:
                    recurring+=area*x.rent*(1+x.rental_escalation)**year
                if m==n:
                    exit_cost=x.lease_exit
                    recovery=ld*x.deposit_recovery
            else:
                recurring=x.seats*(x.managed_seat*(1+x.managed_escalation)**year+x.managed_extra*inf)
                if m==n:
                    exit_cost=x.managed_exit
                    recovery=md*x.deposit_recovery
            net=recurring+exit_cost-recovery
            rows.append(dict(option=name,month=m,upfront=0,recurring=recurring,exit_cost=exit_cost,recovery=recovery,net=net,pv=net/(1+x.discount)**(m/12)))
    annuity=sum((1+x.discount)**(-m/12) for m in range(1,n+1))
    stats=[]
    for name in initial:
        rr=[r for r in rows if r["option"]==name]
        npc=sum(r["pv"] for r in rr)
        stats.append(dict(option=name,upfront=initial[name],year1_recurring=sum(r["recurring"] for r in rr[1:13]),
                          gross_outflow=sum(r["upfront"]+r["recurring"]+r["exit_cost"] for r in rr),
                          recovery=sum(r["recovery"] for r in rr),net_cost=sum(r["net"] for r in rr),
                          npc=npc,equivalent_monthly_per_seat=npc/annuity/x.seats))
    return rows,stats
