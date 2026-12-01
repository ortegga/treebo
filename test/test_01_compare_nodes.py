# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from treebo.node import Node


class TestCompareNodes(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c, self.d = (Node(), Node(), Node(), Node())
        self.a.fitness, self.b.fitness, self.c.fitness = (1, 1, 2)
        
    def test_01_eq(self):
        self.assertTrue(self.a.fitness == self.b.fitness)
        self.assertFalse(self.b.fitness == self.c.fitness)
        self.assertFalse(self.c.fitness == self.a.fitness)

    def test_02_lt(self):
        self.assertFalse(self.a.fitness < self.b.fitness)
        self.assertTrue(self.b.fitness < self.c.fitness)
        self.assertFalse(self.c.fitness < self.a.fitness)

    def test_03_gt(self):
        self.assertFalse(self.a.fitness > self.b.fitness)
        self.assertFalse(self.b.fitness > self.c.fitness)
        self.assertTrue(self.c.fitness > self.a.fitness)

if __name__ == '__main__':
    unittest.main()
