# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from treebo.node import Node
from treebo.tree import Tree, TreeStorage



class TestTreeChanneling(unittest.TestCase):
    def setUp(self):
        _nodes = [
            {"channel": "A", "fitness": 0, "hash": 1},
            {"channel": "A", "fitness": 2, "hash": 1},
            {"channel": "A", "fitness": 3, "hash": 2},
            {"channel": "B", "fitness": 1, "hash": 1},
            {"channel": "B", "fitness": 2, "hash": 1},
            {"channel": "B", "fitness": 3, "hash": 2},
            ]
        self.nodes = [Node(n) for n in _nodes]   
        self.tree = Tree(self.nodes, storage=TreeStorage())
        self.hashed_tree = Tree(self.nodes, storage=TreeStorage(hash_idx='hash', hash_comp_key="fitness", hash_size=2))
        self.be1 = {"A": 2, None: 3}
        self.be2 = {"A": 2, None: 1}
        self.tree.channel("channel")
        self.hashed_tree.channel("channel")

    def test_01_channel(self):
        self.assertEqual(len(self.tree.nodes), 6)
        self.assertEqual(list(self.tree.nodes.keys()), ["A", "B"])
        self.assertEqual(len(self.tree.nodes["A"]), 3)
        self.assertEqual(len(self.tree.nodes["B"]), 3)

    def test_02_unchannel(self):
        self.tree.unchannel()
        self.assertEqual(len(self.tree.nodes), 6)
        with self.assertRaises(AttributeError):
            _ = self.tree.nodes.keys()

    def test_03_prune(self):
        self.tree.prune(self.be1)
        self.assertEqual(len(self.tree.nodes), 5)
        self.assertEqual(len(self.tree.nodes["A"]), 2)
        self.assertEqual(len(self.tree.nodes["B"]), 3)
        self.assertTrue(self.nodes[5] in list(self.tree.nodes["B"]))

    def test_04_hashed_channel(self):
        self.assertEqual(len(self.hashed_tree.nodes), 4)
        self.assertEqual(list(self.hashed_tree.nodes.keys()), ["A", "B"])
        self.assertEqual(len(self.hashed_tree.nodes["A"]), 2)
        self.assertEqual(len(self.hashed_tree.nodes["B"]), 2)

    def test_05_hashed_unchannel(self):
        self.hashed_tree.unchannel()
        self.assertEqual(len(self.hashed_tree.nodes), 4)
        self.assertEqual(list(self.hashed_tree.nodes.keys()), [1, 2])

    def test_06_hashed_prune(self):
        self.hashed_tree.prune(self.be2)
        self.assertEqual(len(self.hashed_tree.nodes), 3)
        self.assertEqual(len(self.hashed_tree.nodes["A"]), 2)
        self.assertEqual(len(self.hashed_tree.nodes["B"]), 1)
        self.assertTrue(self.nodes[2] in list(self.hashed_tree.nodes["A"]))

    
if __name__ == '__main__':
    unittest.main()