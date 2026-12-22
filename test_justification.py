"""Verify that explanation arithmetic matches the model, including edge cases."""
import unittest
from dataclasses import replace
from model import Inputs,run
from market import benchmark
from justification import build_justification,price_sources,OPTIONS,CR

class JustificationTests(unittest.TestCase):
    def check(self,x):
        rows,stats=run(x)
        for s in stats:
            d=build_justification(x,s["option"],rows,s)
            self.assertAlmostEqual(sum(r["Amount (₹ crore)"] for r in d["bridge"][:-1]),s["net_cost"]/CR,places=7)
            self.assertAlmostEqual(sum(r["Amount (₹ crore)"] for r in d["upfront"][:-1]),s["upfront"]/CR,places=7)
            self.assertAlmostEqual(sum(r["Gross running cost"] for r in d["annual"]),sum(r["recurring"] for r in rows if r["option"]==s["option"])/CR,places=7)
            self.assertAlmostEqual(sum(r["Net cash flow"] for r in d["annual"])+d["rows"][0]["net"]/CR,s["net_cost"]/CR,places=7)
    def test_base(self):
        self.check(Inputs())
    def test_gst(self):
        self.check(replace(Inputs(),area_per_seat=90,managed_seat=24120,gst_rate=.18,gst_fitout_recovery=.25,gst_recurring_recovery=.65,gst_opex_taxable_share=.8,lease_transaction_charges=500000,managed_transaction_charges=100000,managed_setup=300,managed_extra=250,lease_exit=12345,managed_exit=45000,rent_free=15))
    def test_horizon_and_zero_discount(self):
        for y in [1,3,5,10,20]:
            self.check(replace(Inputs(),years=y,discount=0,gst_rate=.18))
    def test_zero_rates_and_refunds(self):
        self.check(replace(Inputs(),years=1,purchase_price=0,rent=0,managed_seat=0,deposit_recovery=0,gst_rate=.18))
    def test_sources(self):
        rent,buy,flex=benchmark("Delhi-NCR",90)
        x=replace(Inputs(),area_per_seat=90,rent=rent,purchase_price=buy,managed_seat=flex)
        self.assertTrue(all(r["Status"]=="Selected benchmark" for r in price_sources(x,"Delhi-NCR")))
        self.assertTrue(price_sources(replace(x,managed_seat=14000),"Delhi-NCR")[2]["Status"].startswith("Manual override"))

if __name__=="__main__":unittest.main()
