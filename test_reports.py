"""Regression checks for outputs, without optional spreadsheet-reader dependencies."""
import unittest
from dataclasses import replace
from io import BytesIO
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from pptx import Presentation
from model import Inputs,run
from market import benchmark
from reports import excel_report,ppt_report,screened,OPTIONS,CR

NS={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
READINESS=dict(zip(OPTIONS,[9,6,3]))

class ReportTests(unittest.TestCase):
    def check(self,x,city,budget,deadline):
        args=(x,"ABC",city,"",budget,deadline,READINESS)
        _,stats,winners=screened(x,budget,deadline,READINESS)
        with ZipFile(BytesIO(excel_report(*args))) as z:
            wb=ET.fromstring(z.read("xl/workbook.xml"))
            self.assertEqual([s.attrib["name"] for s in wb.findall("s:sheets/s:sheet",NS)],["Assumptions","Buy","Lease","Managed","Comparison"])
            compare=ET.fromstring(z.read("xl/worksheets/sheet5.xml"))
            for col,r in zip("CDE",stats):
                for rn,key in [(10,"upfront"),(11,"year1_recurring"),(12,"gross_outflow"),(13,"recovery"),(14,"net_cost"),(15,"net_gst_cost")]:
                    cell=compare.find(f".//s:c[@r='{col}{rn}']",NS)
                    self.assertIsNotNone(cell.find("s:f",NS))
                    self.assertAlmostEqual(float(cell.find("s:v",NS).text),r[key]/CR,places=8)
        p=Presentation(BytesIO(ppt_report(*args)))
        self.assertEqual(len(p.slides),8)
        charts=[s.chart for s in p.slides[6].shapes if s.has_chart]
        self.assertEqual(len(charts),1)
        cats=list(charts[0].plots[0].categories)
        i=[str(c.label) for c in cats].index(f"{x.years} years")
        for s,r in zip(charts[0].series,stats):
            self.assertAlmostEqual(s.values[i],r["net_cost"]/CR)
            # The GST summary remains linked to the option builds.
        with ZipFile(BytesIO(excel_report(*args))) as z:
            compare=ET.fromstring(z.read("xl/worksheets/sheet5.xml"))
            for col,r in zip("CDE",stats):
                for rn,key in [(37,"net_before_gst"),(38,"gst_paid"),(39,"gst_credit"),(40,"net_cost")]:
                    cell=compare.find(f".//s:c[@r='{col}{rn}']",NS)
                    self.assertIsNotNone(cell.find("s:f",NS))
                    self.assertAlmostEqual(float(cell.find("s:v",NS).text),r[key]/CR,places=8)
        return winners

    def test_base(self):
        self.assertEqual(self.check(Inputs(),"Delhi-NCR",25,0),["Traditional lease"])
    def test_pune_custom(self):
        rent,buy,managed=benchmark("Pune",80)
        x=replace(Inputs(),seats=700,area_per_seat=80,years=10,rent=rent,purchase_price=buy,managed_seat=managed,deposit_recovery=.6,rent_free=3,managed_extra=150,lease_exit=10000)
        self.assertEqual(self.check(x,"Pune",0,3),["Managed workspace"])
    def test_20_years_discount_zero(self):
        self.check(replace(Inputs(),years=20,discount=0),"Delhi-NCR",0,0)
    def test_gst_partial_credit(self):
        x=replace(Inputs(),gst_rate=.18,gst_fitout_recovery=.25,gst_recurring_recovery=.65,gst_opex_taxable_share=.5,lease_transaction_charges=500000,managed_transaction_charges=100000)
        self.check(x,"Delhi-NCR",25,0)
    def test_report_ignores_legacy_discount(self):
        self.check(replace(Inputs(),discount=.10,gst_rate=.18),"Delhi-NCR",0,0)
    def test_no_feasible(self):
        self.assertEqual(self.check(replace(Inputs(),years=1),"Delhi-NCR",1,1),[])

if __name__=="__main__":
    unittest.main()
