# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from example.kro.kroAB100 import KroAB100Node
from treebo.tree import Tree, TreeStorage
from treebo.comparison import Comparison
from treebo.algorithms.lazy_race_tree_search import LazyRaceTreeSearch, LazyRaceTreeSearchLowMem
from random import choice


class ASlottedKroAB100Node(KroAB100Node):
    SLOT_SIZE = 1000
    def compute(self):
        length = len(self["visited_cities"])
        self["lazy_slot"] = int(self["AB"][0] // self.SLOT_SIZE)
        self.fitness = self["AB"]/length
        self["jay"] = self["AB"]
        self["archivable"] = (length == (self.N_CITIES + 1))


class TestMOTSPLRTS(unittest.TestCase):
    NO_PLOTS = True
    def setUp(self):
        self.node0 = ASlottedKroAB100Node.init_at_city(0)
        self.br = 10
        self.be = 50
        self.be_max = 2 * self.be - self.br

        def callback(tree, dep):
            if not self.NO_PLOTS:
                print(f"{dep} : {len(tree.nodes)} / {len(tree.archive.nodes)}")
                if not tree.nodes:
                    tree.show_jay(ref=ASlottedKroAB100Node.REF_SET, n_obj=2)
                
        self.callback = callback

    def test_01_lrts(self):
        compa = Comparison(fitness="mo",
                           jay="mo")
        tree = Tree([self.node0],
                    archive_size=100,
                    archive_key="jay",
                    archive_condition="archivable",
                    comparison=compa)
        algo = LazyRaceTreeSearch(br=self.br,
                                  be=self.be)
        algo.set_callback(self.callback)
        algo.grow(tree)
        print(tree.archive.nodes)
        for nd in tree.archive.nodes:
            a = 0
            b = 0
            for u, v in zip(nd["visited_cities"], nd["visited_cities"][1:]):
                a += KroAB100Node.A_DIST[u, v]
                b += KroAB100Node.B_DIST[u, v]
            self.assertAlmostEqual(a, nd["AB"][0])
            self.assertAlmostEqual(b, nd["AB"][1])

    def test_02_lrts_lm(self):
        compa = Comparison(fitness="mo",
                           jay="mo")
        tree = Tree([self.node0],
                    archive_size=100,
                    archive_key="jay",
                    archive_condition="archivable",
                    comparison=compa)
        
        algo = LazyRaceTreeSearchLowMem(br=self.br,
                                        be=self.be,
                                        be_max=self.be_max)
        algo.set_callback(self.callback)
        algo.grow(tree)
        print(tree.archive.nodes)
        for nd in tree.archive.nodes:
            a = 0
            b = 0
            for u, v in zip(nd["visited_cities"], nd["visited_cities"][1:]):
                a += KroAB100Node.A_DIST[u, v]
                b += KroAB100Node.B_DIST[u, v]
            self.assertAlmostEqual(a, nd["AB"][0])
            self.assertAlmostEqual(b, nd["AB"][1])
            
    def test_03_lrts_hashed_tree(self):
        compa = Comparison(fitness="mo",
                           jay="mo")
        stor = TreeStorage(archive_size=100,
                           archive_key="jay",
                           archive_condition="archivable",
                           hash_idx="hash_idx",
                           hash_size=1)
        
        tree = Tree([self.node0],
                    storage=stor,
                    comparison=compa)
        
        algo = LazyRaceTreeSearch(br=self.br,
                                  be=self.be)
        algo.set_callback(self.callback)
        algo.grow(tree)
        print(tree.archive.nodes)
        for nd in tree.archive.nodes:
            a = 0
            b = 0
            for u, v in zip(nd["visited_cities"], nd["visited_cities"][1:]):
                a += KroAB100Node.A_DIST[u, v]
                b += KroAB100Node.B_DIST[u, v]
            self.assertAlmostEqual(a, nd["AB"][0])
            self.assertAlmostEqual(b, nd["AB"][1])
            
    def test_04_lrts_lm_hashed_tree(self):
        compa = Comparison(fitness="mo",
                           jay="mo")
        tree = Tree([self.node0],
                    archive_size=100,
                    archive_key="jay",
                    archive_condition="archivable",
                    hash_idx="hash_idx",
                    hash_size=1,
                    comparison=compa)
        
        algo = LazyRaceTreeSearchLowMem(br=self.br,
                                        be=self.be,
                                        be_max=self.be_max)
        algo.set_callback(self.callback)
        algo.grow(tree)
        print(tree.archive.nodes)
        for nd in tree.archive.nodes:
            a = 0
            b = 0
            for u, v in zip(nd["visited_cities"], nd["visited_cities"][1:]):
                a += KroAB100Node.A_DIST[u, v]
                b += KroAB100Node.B_DIST[u, v]
            self.assertAlmostEqual(a, nd["AB"][0])
            self.assertAlmostEqual(b, nd["AB"][1])

if __name__ == '__main__':
    unittest.main()

