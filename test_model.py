import unittest
from dataclasses import replace
from model import Inputs,calculate,timeline,inr
class Tests(unittest.TestCase):
    def test_workbook_reconciliation(self):
        d=calculate(Inputs())
        p,l,m=d["options"]
        self.assertAlmostEqual(d["area"],90000)
        self.assertAlmostEqual(p["base"],906390000)
        self.assertAlmostEqual(p["incl_gst"],969867300) # includes omitted registration
        self.assertAlmostEqual(l["ex_gst"],502411950)
        self.assertAlmostEqual(l["incl_gst"],592030350)
        self.assertAlmostEqual(m["ex_gst"],1163902500)
        self.assertAlmostEqual(m["incl_gst"],1372882500)
    def test_seat_driver(self):
        base=calculate(Inputs())["options"]
        half=calculate(Inputs(seats=500))["options"]
        self.assertAlmostEqual(base[0]["duty"],2*half[0]["duty"])
        self.assertAlmostEqual(base[2]["base"],2*half[2]["base"])
    def test_tax_selection(self):
        a=calculate(Inputs())["options"]; b=calculate(Inputs(include_gst=False))["options"]
        for p,q in zip(a,b):
            self.assertAlmostEqual(p["selected"]-q["selected"],p["gst"])
    def test_years(self):
        x=Inputs()
        a=calculate(x)["options"]; b=calculate(replace(x,years=1))["options"]
        self.assertAlmostEqual(a[1]["base"],5*b[1]["base"])
        self.assertAlmostEqual(a[1]["duty"],b[1]["duty"])
        self.assertAlmostEqual(a[2]["duty"],5*b[2]["duty"])
        self.assertEqual(len(timeline(x)),5)
    def test_negative(self):
        with self.assertRaises(ValueError): calculate(Inputs(years=6))
    def test_rupees(self):
        self.assertEqual(inr(969867300),"₹96,98,67,300")
if __name__=="__main__": unittest.main()
