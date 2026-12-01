# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from unittest import mock
from treebo.node import Node
from treebo.tree import Tree, TreeStorage
from treebo.containers.node_list import NodeList
from treebo.algorithms.beam_search import ChanneledBeamSearch, ChanneledBeamSearchLowMem
from treebo.algorithms.lazy_race_tree_search import ChanneledLazyRaceTreeSearch, ChanneledLazyRaceTreeSearchLowMem


class TestNode(Node):
    def branch(self, br: int = None):
        f = 0
        children = []
        for lazy_slot in ["slow", "fast"]:
            for channel in ["A", "B"]:
                for hash in [1, 1, 2]:
                    children.append(TestNode({"lazy_slot": lazy_slot, "channel": channel, "hash": hash, "fitness": f}))
                    f += 1
        return children[:br]


class TestChanneledSearches(unittest.TestCase):
    def setUp(self):
        self.root = TestNode({"lazy_slot": "slow", "channel": "A", "hash": 1, "fitness": 0})
        self.tree = Tree([self.root])
        self.hashed_tree = Tree([self.root], storage=TreeStorage(hash_idx='hash', hash_comp_key="fitness", hash_size=2))
        self.slotted_tree = Tree([self.root], storage=TreeStorage(slot_idx='lazy_slot'))
        self.slotted_hashed_tree = Tree([self.root], storage=TreeStorage(slot_idx='lazy_slot', hash_idx='hash', hash_comp_key="fitness", hash_size=2))
        self.be = {"A": 2, "B": 1}
        self.br = 11
        self.nodes = self.root.branch(br=11)

    def test_01_channeled_beam_search(self):
        algo = ChanneledBeamSearch(br=self.br, 
                                   be=self.be)
        algo.grow(self.tree, depth=1)
        self.assertEqual(len(self.tree.nodes), 3)
        self.assertEqual(set(nd["lazy_slot"] for nd in self.tree.nodes), {"slow"})
        self.assertEqual(set(nd["channel"] for nd in self.tree.nodes), {"A", "B"})
        self.assertEqual(set(nd["fitness"] for nd in self.tree.nodes), {0, 1, 3})

    def test_02_channeled_beam_search_low_mem(self):
        algo = ChanneledBeamSearchLowMem(br=self.br, 
                                         be=self.be,
                                         be_max=6)
        algo.grow(self.tree, depth=1)
        self.assertEqual(len(self.tree.nodes), 3)
        self.assertEqual(set(nd["lazy_slot"] for nd in self.tree.nodes), {"slow"})
        self.assertEqual(set(nd["channel"] for nd in self.tree.nodes), {"A", "B"})
        self.assertEqual(set(nd["fitness"] for nd in self.tree.nodes), {0, 1, 3})

    def test_03_channeled_lazy_race_tree_search(self):
        algo = ChanneledLazyRaceTreeSearch(br=self.br, 
                                           be=self.be)
        algo.grow(self.slotted_tree, depth=1)
        self.assertEqual(len(self.slotted_tree.nodes), 6)
        self.assertEqual(len(self.slotted_tree.nodes["slow"]), 3)
        self.assertEqual(len(self.slotted_tree.nodes["fast"]), 3)
        self.assertEqual(set(nd["channel"] for nd in self.slotted_tree.nodes), {"A", "B"})
        self.assertEqual(set(nd["fitness"] for nd in self.slotted_tree.nodes), {0, 1, 3, 6, 7, 9})

    def test_04_channeled_lazy_race_tree_search_low_mem(self):
        algo = ChanneledLazyRaceTreeSearchLowMem(br=self.br, 
                                                 be=self.be,
                                                 be_max=6)
        algo.grow(self.slotted_tree, depth=1)
        self.assertEqual(len(self.slotted_tree.nodes), 6)
        self.assertEqual(len(self.slotted_tree.nodes["slow"]), 3)
        self.assertEqual(len(self.slotted_tree.nodes["fast"]), 3)
        self.assertEqual(set(nd["channel"] for nd in self.slotted_tree.nodes), {"A", "B"})
        self.assertEqual(set(nd["fitness"] for nd in self.slotted_tree.nodes), {0, 1, 3, 6, 7, 9})

    def test_04b_channeled_low_mem_dispatches_slots(self):
        class RecordingPool:
            def imap_unordered(self, func, iterable, chunksize):
                self.jobs = list(iterable)
                self.chunksize = chunksize
                return map(func, self.jobs)

        tree = Tree(self.nodes, storage=TreeStorage(slot_idx="lazy_slot"))
        algo = ChanneledLazyRaceTreeSearchLowMem(
            be=self.be,
            be_max=1,
            beam_chunksize=1)
        pool = RecordingPool()

        algo._beam_slots(tree, pool=pool)

        self.assertEqual(len(pool.jobs), 2)
        self.assertEqual(pool.chunksize, 1)
        self.assertEqual({job[0] for job in pool.jobs}, {"slow", "fast"})
        for _, slot, slot_ctor, channel_idx, be in pool.jobs:
            self.assertIsInstance(slot, NodeList)
            self.assertIs(slot_ctor, tree.unslottedNodes)
            self.assertEqual(channel_idx, "channel")
            self.assertEqual(be, self.be)
        self.assertFalse(tree.channeled)
        self.assertIsInstance(tree.nodes["slow"], NodeList)
        self.assertEqual(len(tree.nodes["slow"]), 3)
        self.assertEqual(len(tree.nodes["fast"]), 3)

    def test_04c_channeled_low_mem_parallel_workers(self):
        tree = Tree([self.root], storage=TreeStorage(slot_idx="lazy_slot"))
        algo = ChanneledLazyRaceTreeSearchLowMem(
            br=self.br,
            be=self.be,
            be_max=1,
            nproc=2,
            chunksize=1,
            beam_chunksize=1)

        algo.grow(tree, depth=1)

        self.assertEqual(len(tree.nodes), 6)
        self.assertEqual(set(nd["fitness"] for nd in tree.nodes),
                         {0, 1, 3, 6, 7, 9})

    def test_04d_channeled_lazy_race_never_channels_tree(self):
        for algo in (ChanneledLazyRaceTreeSearch(br=self.br, be=self.be),
                     ChanneledLazyRaceTreeSearchLowMem(br=self.br, be=self.be, be_max=1)):
            with self.subTest(algo=type(algo).__name__):
                tree = Tree([self.root], storage=TreeStorage(slot_idx="lazy_slot"))
                with mock.patch.object(Tree, "channel", side_effect=AssertionError("tree channeled")):
                    algo.grow(tree, depth=1)
                self.assertEqual(set(nd["fitness"] for nd in tree.nodes), {0, 1, 3, 6, 7, 9})

    def test_04e_channeled_lazy_race_dispatches_slots_by_policy(self):
        class RecordingPool:
            def imap_unordered(self, func, iterable, chunksize):
                self.jobs = list(iterable)
                return map(func, self.jobs)

        fitting = [TestNode({"lazy_slot": "fit", "channel": channel, "hash": 1, "fitness": f})
                   for f, channel in enumerate("AAB", start=100)]
        cases = ((ChanneledLazyRaceTreeSearch(be=self.be, beam_chunksize=1), "_beam", {"slow", "fast"}),
             (ChanneledLazyRaceTreeSearchLowMem(be=self.be, be_max=1, beam_chunksize=1), "_beam_slots", {"slow", "fast", "fit"}))
        for algo, beam_method, expected_jobs in cases:
            with self.subTest(algo=type(algo).__name__):
                tree = Tree(self.nodes + fitting, storage=TreeStorage(slot_idx="lazy_slot"))
                fit_slot = tree.nodes["fit"]
                pool = RecordingPool()

                getattr(algo, beam_method)(tree, pool=pool)

                self.assertEqual({job[0] for job in pool.jobs}, expected_jobs)
                if beam_method == "_beam":
                    self.assertIs(tree.nodes["fit"], fit_slot)
                self.assertEqual(len(tree.nodes["fit"]), 3)
                self.assertEqual(len(tree.nodes["slow"]), 3)
                self.assertEqual(len(tree.nodes["fast"]), 3)

    def test_04f_channeled_lazy_race_rejects_channeled_tree(self):
        for algo in (ChanneledLazyRaceTreeSearch(br=self.br, be=self.be),
                     ChanneledLazyRaceTreeSearchLowMem(br=self.br, be=self.be, be_max=1)):
            with self.subTest(algo=type(algo).__name__):
                tree = Tree([self.root], storage=TreeStorage(slot_idx="lazy_slot"))
                tree.channel("channel")
                with self.assertRaises(ValueError):
                    algo.grow(tree, depth=1)
        

    def test_05_channeled_beam_search_hashed(self):
        algo = ChanneledBeamSearch(br=self.br, 
                                   be=self.be)
        algo.grow(self.hashed_tree, depth=1)
        self.assertEqual(len(self.hashed_tree.nodes), 3)
        self.assertEqual(set(nd["lazy_slot"] for nd in self.hashed_tree.nodes), {"slow"})
        self.assertEqual(set(nd["channel"] for nd in self.hashed_tree.nodes), {"A", "B"})
        self.assertEqual(set(nd["fitness"] for nd in self.hashed_tree.nodes), {0, 1, 5})
        self.assertEqual(self.hashed_tree.nodes[2][0]["fitness"], 5)


    def test_06_channeled_beam_search_low_mem_hashed(self):
        algo = ChanneledBeamSearchLowMem(br=self.br, 
                                         be=self.be,
                                         be_max=6)
        algo.grow(self.hashed_tree, depth=1)
        self.assertEqual(len(self.hashed_tree.nodes), 3)
        self.assertEqual(set(nd["lazy_slot"] for nd in self.hashed_tree.nodes), {"slow"})
        self.assertEqual(set(nd["channel"] for nd in self.hashed_tree.nodes), {"A", "B"})
        self.assertEqual(set(nd["fitness"] for nd in self.hashed_tree.nodes), {0, 1, 5})
        self.assertEqual(self.hashed_tree.nodes[2][0]["fitness"], 5)

    def test_07_channeled_lazy_race_tree_search_hashed(self):
        algo = ChanneledLazyRaceTreeSearch(br=self.br, 
                                           be=self.be)
        algo.grow(self.slotted_hashed_tree, depth=1)
        self.assertEqual(len(self.slotted_hashed_tree.nodes), 5)
        self.assertEqual(len(self.slotted_hashed_tree.nodes["slow"]), 3)
        self.assertEqual(len(self.slotted_hashed_tree.nodes["fast"]), 2)
        self.assertEqual(set(nd["channel"] for nd in self.slotted_hashed_tree.nodes), {"A", "B"})
        self.assertEqual(set(nd["fitness"] for nd in self.slotted_hashed_tree.nodes), {0, 1, 5, 6, 7})
        self.assertEqual(self.slotted_hashed_tree.nodes["slow"][2][0]["fitness"], 5)

    def test_08_channeled_lazy_race_tree_search_low_mem_hashed(self):
        algo = ChanneledLazyRaceTreeSearchLowMem(br=self.br, 
                                                 be=self.be,
                                                 be_max=6)
        algo.grow(self.slotted_hashed_tree, depth=1)
        self.assertEqual(len(self.slotted_hashed_tree.nodes), 5)
        self.assertEqual(len(self.slotted_hashed_tree.nodes["slow"]), 3)
        self.assertEqual(len(self.slotted_hashed_tree.nodes["fast"]), 2)
        self.assertEqual(set(nd["channel"] for nd in self.slotted_hashed_tree.nodes), {"A", "B"})
        self.assertEqual(set(nd["fitness"] for nd in self.slotted_hashed_tree.nodes), {0, 1, 5, 6, 7})
        self.assertEqual(self.slotted_hashed_tree.nodes["slow"][2][0]["fitness"], 5)

    def test_09_channeled_lazy_race_tree_search_hashed_parallel_beam(self):
        algo = ChanneledLazyRaceTreeSearch(br=self.br,
                                           be=self.be,
                                           nproc=2,
                                           chunksize=1,
                                           beam_chunksize=1)
        algo.grow(self.slotted_hashed_tree, depth=1)
        self.assertEqual(len(self.slotted_hashed_tree.nodes["slow"]), 3)
        self.assertEqual(len(self.slotted_hashed_tree.nodes["fast"]), 2)
        self.assertEqual(set(nd["fitness"] for nd in self.slotted_hashed_tree.nodes), {0, 1, 5, 6, 7})
        self.assertEqual(self.slotted_hashed_tree.nodes["slow"][2][0]["fitness"], 5)
    
    
if __name__ == '__main__':
    unittest.main()