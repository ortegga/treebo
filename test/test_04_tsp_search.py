# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from example.tsp.tsp import TSPNode
from treebo.tree import Tree
from treebo.algorithms.beam_search import BeamSearch, BeamSearchLowMem
from treebo.comparison import Comparison

from random import choice

class TestTSPSearch(unittest.TestCase):
    def setUp(self):
        self.node0 = TSPNode.init_at_city(0)
        self.br = 10
        self.be = 1000
        self.be_max = 2 * self.be - self.br
        
    def test_01_beam_search(self):
        tree = Tree([self.node0], archive_size=10)
        algo = BeamSearch(br=self.br, be=self.be)
        # algo.set_callback(lambda tree, _: tree.show_jay())
        # algo.set_callback(lambda tree, _: print(len(tree.nodes)))
        algo.grow(tree)
        print(tree.archive.nodes)
        # TODO: asserts..

    def test_02_beam_search_lm(self):
        tree = Tree([self.node0], archive_size=10)
        algo = BeamSearchLowMem(br=self.br, be=self.be, be_max=self.be_max)
        # algo.set_callback(lambda tree, _: tree.show_jay())
        # algo.set_callback(lambda tree, _: print(len(tree.nodes)))
        algo.grow(tree)
        # print(tree.archive.nodes)
        # TODO: asserts..

    def test_03_bs_vs_bslm(self):
        tree = Tree([self.node0], archive_size=10)
        algo = BeamSearch(br=self.br, be=self.be)
        algo.grow(tree)

        tree_lm = Tree([self.node0], archive_size=10)
        algo_lm = BeamSearchLowMem(br=self.br, be=self.be, be_max=self.be_max)
        algo_lm.grow(tree_lm)

        self.assertEqual(list(tree.archive.nodes), list(tree_lm.archive.nodes))

    def test_04_bs_hashed_tree(self):
        tree = Tree([self.node0], archive_size=10, hash_idx='hash_idx')
        algo = BeamSearch(br=self.br, be=self.be)
        # algo.set_callback(lambda tree, _: tree.show_jay())
        # algo.set_callback(lambda tree, _: print(len(tree.nodes)))
        algo.grow(tree)
        # print(tree.archive.nodes)

    def test_05_bslm_hashed_tree(self):
        tree = Tree([self.node0], archive_size=10, hash_idx='hash_idx')
        algo = BeamSearchLowMem(br=self.br, be=self.be)
        # algo.set_callback(lambda tree, _: tree.show_jay())
        # algo.set_callback(lambda tree, _: print(len(tree.nodes)))
        algo.grow(tree)
        # print(tree.archive.nodes)

    def test_06_bs_vs_bslm_on_hashed_tree(self):
        tree = Tree([self.node0], archive_size=10, hash_idx='hash_idx')
        algo = BeamSearch(br=self.br, be=self.be)
        algo.grow(tree)

        tree_lm = Tree([self.node0], archive_size=10, hash_idx='hash_idx')
        algo_lm = BeamSearchLowMem(br=self.br, be=self.be, be_max=self.be_max)
        algo_lm.grow(tree_lm)

        self.assertEqual(list(tree.archive.nodes), list(tree_lm.archive.nodes))

    def test_07_bs_on_preshuffled_container(self):
        compa = Comparison(fitness='preshuffled')
        tree = Tree([self.node0], archive_size=10, comparison=compa)
        algo = BeamSearch(br=self.br, be=self.be)
        # algo.set_callback(lambda tree, _: tree.show_jay())
        # algo.set_callback(lambda tree, _: print(len(tree.nodes)))
        algo.grow(tree)
        # print(tree.archive.nodes)
        # TODO: asserts..

    def test_08_bs_on_preshuffled_hashed_container(self):
        compa = Comparison(fitness='preshuffled')
        tree = Tree([self.node0], archive_size=10, hash_idx='hash_idx', comparison=compa)
        algo = BeamSearch(br=self.br, be=self.be)
        # algo.set_callback(lambda tree, _: tree.show_jay())
        # algo.set_callback(lambda tree, _: print(len(tree.nodes)))
        algo.grow(tree)
        # print(tree.archive)
        # TODO: asserts..

if __name__ == '__main__':
    unittest.main()

