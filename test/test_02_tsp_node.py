# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from example.tsp.tsp import TSPNode
from random import choice

class TestTSPNode(unittest.TestCase):
    def setUp(self):
        self.node = TSPNode.init_at_city(0)
        
    def test_01_init_at_0(self):
        self.assertEqual(self.node['fitness'], 0)
        self.assertEqual(self.node['visited_cities'], [0])
        self.assertEqual(self.node['non_visited_cities'], set(range(1, len(self.node.DISTANCE_MATRIX))))
    
    def test_02_branch(self):
        children = self.node.branch()
        grandchildren = []
        for child in children:
            grandchildren.extend(child.branch())
        
        # pick a random node
        node_to_check = choice(grandchildren)
        (city0, city1, city2) = node_to_check['visited_cities']
        
        self.assertEqual(len(children), 12)
        self.assertEqual(len(grandchildren), 12*11)

        self.assertEqual(len(node_to_check['visited_cities']), 3)
        self.assertEqual(len(node_to_check['non_visited_cities']), 10)
        
        self.assertEqual(node_to_check['fitness'],
                         TSPNode.DISTANCE_MATRIX[city0][city1] + TSPNode.DISTANCE_MATRIX[city1][city2])
        for city in node_to_check['visited_cities']:
            self.assertIn(city, list(range(13)))
            self.assertNotIn(city, node_to_check['non_visited_cities'])

if __name__ == '__main__':
    unittest.main()

        