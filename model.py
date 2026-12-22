"""Pune, ABC occupancy comparison. Amounts are INR, not discounted."""
from dataclasses import dataclass, replace
from math import isfinite
CR = 10_000_000
OPTIONS = ("Purchase", "Conventional lease", "Managed workspace")
@dataclass(frozen=True)
class Inputs:
    seats: int = 1000
    sqft_per_seat: float = 90.0
    years: int = 5
    purchase_psf: float = 10071.0
    rent_psf_month: float = 92.20
    managed_psf_month: float = 215.0
    include_gst: bool = True

# Workbook assumptions, subject to actual agreement and IGR confirmation.
BUY_BASIC = .05
BUY_LOCAL = .01
BUY_METRO = .01
LEASE_ASSESSABLE = .10
LEASE_BASIC = .05
MANAGED_LICENCE = .0025
GST = .18

def calculate(x: Inputs):
    if not isinstance(x.years, int) or not 1 <= x.years <= 5:
        raise ValueError("Single agreements of one to five years only.")
    if x.seats < 1 or any(not isfinite(i) or i <= 0 for i in
                          (x.sqft_per_seat, x.purchase_psf, x.rent_psf_month, x.managed_psf_month)):
        raise ValueError("Positive requirements and prices are required.")
    area = x.seats*x.sqft_per_seat
    property_value = area*x.purchase_psf
    basic = property_value*BUY_BASIC
    local = property_value*BUY_LOCAL
    metro = property_value*BUY_METRO
    reg = min(property_value*.01, 30_000)
    monthly_rent = area*x.rent_psf_month
    monthly_managed = area*x.managed_psf_month
    lease_base = monthly_rent*12*x.years
    managed_base = monthly_managed*12*x.years
    assessable = property_value*LEASE_ASSESSABLE
    lease_stamp = assessable*LEASE_BASIC
    managed_stamp = managed_base*MANAGED_LICENCE
    def line(name, base, duty, registration, gst, monthly, initial):
        return dict(option=name, base=base, duty=duty, registration=registration,
                    gst=gst, monthly=monthly, upfront=initial,
                    ex_gst=base+duty+registration, incl_gst=base+duty+registration+gst,
                    selected=base+duty+registration+(gst if x.include_gst else 0))
    return dict(area=area, property_value=property_value, basic=basic, local=local, metro=metro,
                lease_assessable=assessable, managed_per_seat=x.managed_psf_month*x.sqft_per_seat,
                options=[
                    line(OPTIONS[0],property_value,basic+local+metro,reg,0,0,property_value+basic+local+metro+reg),
                    line(OPTIONS[1],lease_base,lease_stamp,0,lease_base*GST,monthly_rent,lease_stamp),
                    line(OPTIONS[2],managed_base,managed_stamp,0,managed_base*GST,monthly_managed,managed_stamp),
                ])

def timeline(x):
    return [(y, calculate(replace(x, years=y))["options"]) for y in range(1,6)]

def inr(n):
    # Indian digit grouping, rounded to whole rupees.
    s=f"{abs(n):.0f}"
    head=s[:-3]; groups=[]
    while head:
        groups.insert(0,head[-2:]); head=head[:-2]
    return ("−" if n<0 else "")+"₹"+(",".join(groups)+"," if groups else "")+s[-3:]

def crore(n):
    return f"₹{n/CR:,.2f} Cr"
