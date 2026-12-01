# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
import pickle
from treebo.node import Node
from treebo.containers.node_list import NodeList
from treebo.containers.node_set import NodeSet
from treebo.containers.node_dict import NodeDict, SetKnowingNodeDict
from treebo.containers.archive import DisplacementArchive

class TestNodeDict(unittest.TestCase):

    def test_01_ndict(self):
        nlist = NodeList()
        ndict = NodeDict(nlist)
        nodes = []
        for i in range(3):
            nodes.append(Node({'index': i, 'fitness': 1}))
            nodes.append(Node({'index': i, 'fitness': 0}))
        for node in nodes:
            node.compute()
        ndict.add_nodes(nodes)
        ndict.sort_values()
        self.assertListEqual(list(ndict.nodes_fitness), [0, 1] * 3)
        with self.assertRaises(KeyError):
            _ = ndict[4]

    def test_02_add_n_nodes_stops_after_n_successful_additions(self):
        ndict = NodeDict(index_key="index")
        nodes = [Node(index=0, fitness=0),
                 Node(index=1, fitness=1),
                 Node(index=2, fitness=2)]

        ndict.add_n_nodes(nodes, 2)

        self.assertEqual(len(ndict), 2)
        self.assertEqual(set(ndict.keys()), {0, 1})

    def test_03_prune_values_accepts_per_key_limits(self):
        nodes = [Node(index=0, fitness=fitness)
                 for fitness in (0, 1, 2)]
        nodes += [Node(index=1, fitness=fitness)
                  for fitness in (0, 1, 2)]
        ndict = NodeDict(nodes)

        ndict.prune_values({0: 1, 1: 2})

        self.assertEqual(list(ndict[0].nodes_fitness), [0])
        self.assertEqual(list(ndict[1].nodes_fitness), [0, 1])

    def test_04_set_knowing_node_dict_tracks_membership(self):
        def archive_ctor(new_nodes=None):
            return DisplacementArchive(NodeList(new_nodes or []),
                                       arch_size=2,
                                       arch_key="fitness")

        ndict = SetKnowingNodeDict(subclass=archive_ctor, index_key="index")
        nodes = [Node(index=0, fitness=0), Node(index=1, fitness=1)]
        ndict.add_nodes(nodes)

        self.assertTrue(nodes[0] in ndict)
        self.assertEqual(ndict.frozenset, frozenset(map(id, nodes)))
        ndict.pop()
        self.assertEqual(len(ndict.set), 1)

    def test_05_set_knowing_keyed_pop_updates_membership(self):
        def archive_ctor(new_nodes=None):
            return DisplacementArchive(NodeList(new_nodes or []),
                                       arch_size=2,
                                       arch_key="fitness")

        node = Node(index=0, fitness=0)
        ndict = SetKnowingNodeDict(subclass=archive_ctor, index_key="index")
        ndict.add_nodes([node])

        ndict.pop(key=0)

        self.assertNotIn(node, ndict)
        self.assertFalse(ndict.set)

    def test_06_add_n_nodes_zero_does_not_add(self):
        ndict = NodeDict(index_key="index")

        ndict.add_n_nodes([Node(index=0, fitness=0)], 0)

        self.assertEqual(len(ndict), 0)

    def test_07_pop_supports_nodeset_buckets(self):
        node = Node(index=0, fitness=0)
        ndict = NodeDict(subclass=NodeSet, index_key="index")
        ndict.append(node)

        self.assertIs(ndict.pop(), node)
        self.assertFalse(ndict)

    def test_08_pickling_round_trip_preserves_state(self):
        nodes = [Node(index=i, fitness=i) for i in range(3)]
        ndict1 = NodeDict(index_key="index")
        ndict1.add_n_nodes(nodes, 3)

        # Simulate passing through multiprocessing by pickling and unpickling
        data = pickle.dumps(ndict1)
        ndict2 = pickle.loads(data)

        self.assertEqual(ndict1, ndict2)

    def test_09_pickle_preserves_node_dict_index_key_and_subclass(self):
        slot = NodeDict(subclass=NodeList, index_key="channel")
        slot.add_nodes([Node(channel="A", fitness=0)])

        restored = pickle.loads(pickle.dumps(slot))

        self.assertEqual(restored._index_key, "channel")
        self.assertIs(restored._subclass, NodeList)
        restored.prune_values(1)

if __name__ == '__main__':
    unittest.main()

