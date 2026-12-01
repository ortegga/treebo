# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from treebo.node import Node
from treebo.tree import Tree, TreeStorage



class TestSlottedTreeChanneling(unittest.TestCase):
    def setUp(self):
        _nodes = [
            {"channel": "A", "fitness": 0, "hash": 1},
            {"channel": "A", "fitness": 2, "hash": 1},
            {"channel": "A", "fitness": 3, "hash": 2},
            {"channel": "B", "fitness": 1, "hash": 1},
            {"channel": "B", "fitness": 2, "hash": 1},
            {"channel": "B", "fitness": 3, "hash": 2},
            ]

        _nodes = [_nd | {"slot": "slow"} for _nd in _nodes] + [_nd | {"slot": "fast"} for _nd in _nodes]  
        self.nodes = [Node(n) for n in _nodes]   
        self.tree = Tree(self.nodes, storage=TreeStorage(slot_idx='slot'))
        self.hashed_tree = Tree(self.nodes, storage=TreeStorage(slot_idx='slot', hash_idx='hash', hash_comp_key="fitness", hash_size=2))
        self.be1 = {"A": 2, None: 3}
        self.be2 = {"A": 2, None: 1}
        self.tree.channel("channel")
        self.hashed_tree.channel("channel")

    def test_01_channel(self):
        self.assertEqual(len(self.tree.nodes), 12)
        self.assertEqual(list(self.tree.nodes.keys()), ["slow", "fast"])
        self.assertEqual(len(self.tree.nodes["slow"]["A"]), 3)
        self.assertEqual(len(self.tree.nodes["fast"]["A"]), 3)
        self.assertEqual(len(self.tree.nodes["slow"]["B"]), 3)
        self.assertEqual(len(self.tree.nodes["fast"]["B"]), 3)

    def test_02_unchannel(self):
        self.tree.unchannel()
        self.assertEqual(len(self.tree.nodes), 12)
        self.assertEqual(list(self.tree.nodes.keys()), ["slow", "fast"])
        self.assertEqual(len(self.tree.nodes["slow"]), 6)
        self.assertEqual(len(self.tree.nodes["fast"]), 6)

    def test_03_prune(self):
        with self.assertRaises(NotImplementedError):
            self.tree.prune(self.be1)
        self.tree.prune_slots(self.be1)
        self.assertEqual(len(self.tree.nodes), 10)
        self.assertEqual(len(self.tree.nodes["slow"]["A"]), 2)
        self.assertEqual(len(self.tree.nodes["slow"]["B"]), 3)
        self.assertEqual(len(self.tree.nodes["fast"]["A"]), 2)
        self.assertEqual(len(self.tree.nodes["fast"]["B"]), 3)
        self.assertTrue(self.nodes[5] in list(self.tree.nodes["slow"]["B"]))
        self.assertTrue(self.nodes[11] in list(self.tree.nodes["fast"]["B"]))

    def test_04_hashed_channel(self):
        self.assertEqual(len(self.hashed_tree.nodes), 8)
        self.assertEqual(list(self.hashed_tree.nodes.keys()), ["slow", "fast"])
        self.assertEqual(len(self.hashed_tree.nodes["slow"]["A"]), 2)
        self.assertEqual(len(self.hashed_tree.nodes["fast"]["A"]), 2)

    def test_05_hashed_unchannel(self):
        self.hashed_tree.unchannel()
        self.assertEqual(len(self.hashed_tree.nodes), 8)
        self.assertEqual(list(self.hashed_tree.nodes.keys()), ["slow", "fast"])
        self.assertEqual(list(self.hashed_tree.nodes["slow"].keys()), [1, 2])
        self.assertEqual(list(self.hashed_tree.nodes["fast"].keys()), [1, 2])

    def test_06_hashed_prune(self):
        with self.assertRaises(NotImplementedError):
            self.hashed_tree.prune(self.be2)
        self.hashed_tree.prune_slots(self.be2)
        self.assertEqual(len(self.hashed_tree.nodes), 6)
        self.assertEqual(len(self.hashed_tree.nodes["slow"]), 3)
        self.assertEqual(len(self.hashed_tree.nodes["fast"]), 3)
        self.assertEqual(len(self.hashed_tree.nodes["slow"]["A"]), 2)
        self.assertEqual(len(self.hashed_tree.nodes["fast"]["A"]), 2)
        self.assertEqual(len(self.hashed_tree.nodes["slow"]["B"]), 1)
        self.assertEqual(len(self.hashed_tree.nodes["fast"]["B"]), 1)
        self.assertTrue(self.nodes[2] in list(self.hashed_tree.nodes["slow"]["A"]))
        self.assertTrue(self.nodes[8] in list(self.hashed_tree.nodes["fast"]["A"]))
    
if __name__ == '__main__':
    unittest.main()