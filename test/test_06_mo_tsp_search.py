# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from example.kro.kroAB100 import KroAB100Node
from treebo.tree import Tree
from treebo.comparison import Comparison
from treebo.algorithms.beam_search import BeamSearch, BeamSearchLowMem
from random import choice



class TestMOTSPSearch(unittest.TestCase):
    NO_PLOTS = True
    def setUp(self):
        self.node0 = KroAB100Node.init_at_city(0)
        self.br = 10
        self.be = 100
        self.be_max = 2 * self.be - self.br

        def callback(tree, dep):
            if dep == 100 and not self.NO_PLOTS:
                tree.show_jay(ref=KroAB100Node.REF_SET, n_obj=2)
                print(f'{dep} : {len(tree.nodes)}')

        self.callback = callback

    def test_01_mobs(self):
        compa = Comparison(fitness='mo')
        tree = Tree([self.node0],
                    archive_size=100,
                    comparison=compa)
        algo = BeamSearch(br=self.br, be=self.be)
        algo.set_callback(self.callback)
        algo.grow(tree)
        print(tree.archive.nodes)

    def test_02_mobs_lm(self):
        compa = Comparison(fitness='mo')
        tree = Tree([self.node0],
                    archive_size=100,
                    comparison=compa)
        algo = BeamSearchLowMem(br=self.br, be=self.be, be_max=self.be_max)
        algo.set_callback(self.callback)
        algo.grow(tree)
        print(tree.archive.nodes)
        # TODO: asserts..

    def test_03_mobs_vs_mobs_lm(self):
        compa = Comparison(fitness='mo')
        tree = Tree([self.node0],
                    archive_size=100,
                    comparison=compa)

        algo = BeamSearch(br=self.br, be=self.be)
        algo.grow(tree)

        tree_lm = Tree([self.node0],
                       archive_size=100,
                       comparison=compa)
        algo_lm = BeamSearchLowMem(br=self.br, be=self.be, be_max=self.be_max)
        algo_lm.grow(tree_lm)

    def test_04_mobs_hashed_tree(self):
        compa = Comparison(fitness='mo')
        tree = Tree([self.node0],
                    archive_size=100,
                    hash_idx='hash_idx',
                    hash_size=5,
                    comparison=compa)
        algo = BeamSearch(br=self.br, be=self.be)
        # algo.set_callback(self.callback)
        algo.grow(tree)
        # print(tree.archive.nodes)
        
    def test_05_mobs_lm_hashed_tree(self):
        compa = Comparison(fitness='mo')
        tree = Tree([self.node0],
                    archive_size=100,
                    hash_idx='hash_idx',
                    hash_size=5,
                    comparison=compa)
        algo = BeamSearchLowMem(br=self.br, be=self.be, be_max=self.be_max)
#         algo.set_callback(self.callback)
        algo.grow(tree)
        # print(tree.archive.nodes)

    def test_07_mobs_pareto_preshuffled(self):
        compa = Comparison(fitness='pareto_preshuffled')
        tree = Tree([self.node0],
                    archive_size=100,
                    comparison=compa)
        algo = BeamSearch(br=self.br, be=self.be)
        algo.set_callback(self.callback)
        algo.grow(tree)
        print(tree.archive.nodes)

    def test_09_mobs_pareto_preshuffle_hash_1(self):
        compa = Comparison(fitness='pareto_preshuffled')
        tree = Tree([self.node0],
                    hash_idx='hash_idx',
                    hash_size=10,
                    archive_size=100,
                    comparison=compa)
        algo = BeamSearch(br=self.br, be=self.be)
        algo.set_callback(self.callback)
        algo.grow(tree)
        print(tree.archive.nodes)

if __name__ == '__main__':
    unittest.main()

