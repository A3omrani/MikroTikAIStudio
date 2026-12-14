import unittest
from core import validate_plan
class PlanTests(unittest.TestCase):
    def test_allowed(self):
        p,steps=validate_plan({'report':'ok','changes':[{'operation':'dns_cache_kib','value':4096},{'operation':'disable_service','value':'ftp'}]})
        self.assertEqual(len(steps),2); self.assertTrue(steps[0][2]('4096KiB')); self.assertTrue(steps[1][2]('true'))
    def test_analysis(self): self.assertEqual(validate_plan({'report':'ok','changes':[]})[1],[])
    def test_reject(self):
        for op,value in [('disable_service','ssh'),('disable_service','ftp; /system reset-configuration'),('dns_cache_kib',True),('dns_cache_kib',999999),('raw','/system reboot')]:
            with self.assertRaises(ValueError): validate_plan({'report':'x','changes':[{'operation':op,'value':value}]})
    def test_duplicate(self):
        with self.assertRaises(ValueError): validate_plan({'report':'x','changes':[{'operation':'dns_cache_kib','value':1024},{'operation':'dns_cache_kib','value':2048}]})
if __name__=='__main__': unittest.main()
