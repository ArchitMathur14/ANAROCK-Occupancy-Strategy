import unittest
from model import Inputs,run
from reports import excel_report,ppt_report
class Test(unittest.TestCase):
 def test_base(self):
  x=Inputs(); a,b,c=run(x); self.assertEqual(a['total'],65000*12049); self.assertAlmostEqual(b['total'],65000*95.9*60); self.assertEqual(c['total'],1000*17420*60)
 def test_terms(self):
  x=Inputs(years=2,lease_deposit=6,escalation=.05); r=run(x)[1]; self.assertAlmostEqual(r['total'],r['monthly']*(6+12+12*1.05))
 def test_exports(self):
  self.assertTrue(excel_report(Inputs(),'Delhi-NCR','ABC').startswith(b'PK')); self.assertTrue(ppt_report(Inputs(),'Delhi-NCR','ABC').startswith(b'PK'))
