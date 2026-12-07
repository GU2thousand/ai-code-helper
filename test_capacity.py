import unittest
from capacity import effective_capacity

class CapacityTests(unittest.TestCase):
    def test_default(self):
        self.assertEqual(effective_capacity(None), 4)

    def test_positive(self):
        self.assertEqual(effective_capacity(7), 7)

    def test_explicit_zero(self):
        self.assertEqual(effective_capacity(0), 0)
