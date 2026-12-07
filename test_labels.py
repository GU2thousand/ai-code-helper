import unittest
from capacity import describe_capacity

class LabelTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(describe_capacity(0), "Capacity: 0")
