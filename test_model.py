import unittest
from model import Inputs,run
from market import benchmark
from dataclasses import replace
class Tests(unittest.TestCase):
    def test_market(self):
        self.assertEqual(benchmark("Delhi-NCR",65),(95.9,12049,17420))
        self.assertNotEqual(benchmark("Pune"),benchmark("Mumbai (MMR)"))
    def test_lease(self):
        x=Inputs(seats=1,area_per_seat=10,years=1,discount=0,rent=100,lease_fitout=0,lease_opex=0,lease_deposit=6,rent_free=2)
        _,s=run(x); lease=s[1]
        self.assertEqual(lease["upfront"],6000)
        self.assertEqual(lease["recovery"],6000)
        self.assertEqual(lease["npc"],10000)
    def test_purchase(self):
        x=Inputs(seats=1,area_per_seat=1,years=1,discount=0,purchase_price=100,purchase_acquisition=0,purchase_fitout=0,purchase_opex=0,appreciation=0,selling_cost=0)
        _,s=run(x); self.assertEqual(s[0]["npc"],0)
    def test_managed_escalation(self):
        x=Inputs(seats=1,years=2,discount=0,managed_seat=100,managed_escalation=.1,managed_deposit=0)
        _,s=run(x); self.assertAlmostEqual(s[2]["npc"],2520)
    def test_discounted_equivalence(self):
        x=Inputs(seats=1,years=2,discount=.1,managed_seat=100,managed_escalation=0,managed_deposit=0)
        _,s=run(x); self.assertAlmostEqual(s[2]["equivalent_monthly_per_seat"],100)
if __name__=="__main__": unittest.main()
