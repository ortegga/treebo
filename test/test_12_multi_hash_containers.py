# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
import pickle

from treebo.algorithms.beam_search import BeamSearch
from treebo.algorithms.lazy_race_tree_search import LazyRaceTreeSearch
from treebo.containers.archive import DisplacementArchive
from treebo.containers.multi_hashed import MultiHashed
from treebo.containers.node_set import NodeSet
from treebo.node import Node
from treebo.tree import Tree, TreeStorage


class SearchNode(Node):
    def branch(self, br=1):
        return [SearchNode(fitness=self.fitness + offset,
                           h1=self["h1"],
                           h2=self["h2"],
                           lazy_slot=self.get("lazy_slot", 0) + 1)
                for offset in range(1, br + 1)]


def nodes_with_hashes():
    return [Node(h1="A", h2=1, fitness=3),
            Node(h1="A", h2=2, fitness=1),
            Node(h1="B", h2=1, fitness=2),
            Node(h1="B", h2=2, fitness=4)]


class TestMultiHashContainers(unittest.TestCase):
    def test_01_displacement_archive_keeps_best_nodes(self):
        archive = DisplacementArchive(NodeSet(), arch_size=2, arch_key="fitness")
        nodes = [Node(fitness=3), Node(fitness=1), Node(fitness=2)]

        displaced = archive.add_nodes(nodes)

        self.assertEqual(list(archive.nodes_fitness), [1, 2])
        self.assertEqual(displaced, [nodes[0]])

    def test_02_displacement_archive_append_reports_displacement(self):
        archive = DisplacementArchive(NodeSet(), arch_size=1, arch_key="fitness")
        best = Node(fitness=0)
        worse = Node(fitness=1)
        archive.append(best)

        self.assertEqual(archive.append(worse), [worse])
        self.assertIs(archive.best, best)

    def test_03_nodeset_supports_identity_membership_and_best_pop(self):
        nodes = [Node(fitness=2), Node(fitness=0), Node(fitness=1)]
        node_set = NodeSet(nodes)

        best = node_set.pop_best(2)

        self.assertEqual([node.fitness for node in best], [0, 1])
        self.assertEqual(len(node_set), 1)
        self.assertIn(nodes[0], node_set)

    def test_04_pickled_nodeset_rebuilds_identity_keys(self):
        nodes = [Node(fitness=0), Node(fitness=1)]
        restored = pickle.loads(pickle.dumps(NodeSet(nodes)))

        self.assertTrue(all(node in restored for node in restored))
        self.assertEqual(set(restored.keys()), {id(node) for node in restored})

    def test_05_multihash_indexes_all_nodes(self):
        nodes = nodes_with_hashes()
        multi_hash = MultiHashed(nodes, hash_idx=["h1", "h2"], hash_size=2)

        self.assertEqual(len(multi_hash), 4)
        self.assertEqual(multi_hash.intersection_ids,
                         set(map(id, nodes)))

    def test_06_pickled_multihash_rebuilds_all_identity_keys(self):
        restored = pickle.loads(pickle.dumps(MultiHashed(nodes_with_hashes(),
                                                          hash_idx=["h1", "h2"],
                                                          hash_size=2)))

        self.assertEqual(restored.intersection_ids,
                         {id(node) for node in restored})
        for container in restored._containers.values():
            self.assertEqual(container.set, {id(node) for node in container})
            for archive in container.values():
                self.assertEqual(set(archive.nodes.keys()),
                                 {id(node) for node in archive.nodes})
                self.assertTrue(all(node in archive.nodes for node in archive.nodes))

    def test_08_multihash_displaces_worse_nodes_across_indexes(self):
        best = Node(h1="A", h2=1, fitness=0)
        worse = Node(h1="A", h2=1, fitness=1)
        multi_hash = MultiHashed([worse], hash_idx=["h1", "h2"], hash_size=1)

        multi_hash.append(best)

        self.assertIn(best, multi_hash)
        self.assertNotIn(worse, multi_hash)
        self.assertEqual(len(multi_hash), 1)
        self.assertEqual(multi_hash.intersection_ids, {id(best)})

    def test_09_multihash_prune_reaches_requested_size(self):
        multi_hash = MultiHashed(nodes_with_hashes(),
                                 hash_idx=["h1", "h2"],
                                 hash_size=2)

        multi_hash.prune(2)

        self.assertEqual(len(multi_hash), 2)
        self.assertEqual([node.fitness for node in multi_hash], [1, 2])
        self.assertEqual(multi_hash.intersection_ids,
                         {id(node) for node in multi_hash})

    def test_10_multihash_sorted_insertion_is_deterministic(self):
        nodes = nodes_with_hashes()
        multi_hash = MultiHashed(nodes,
                                 hash_idx=["h1", "h2"],
                                 hash_size=2,
                                 add_sorted=True,
                                 add_sort_key="fitness")

        self.assertEqual([node.fitness for node in multi_hash], [1, 2, 3, 4])

    def test_11_multihash_intersection_rebuilds_master_nodes(self):
        multi_hash = MultiHashed(nodes_with_hashes(),
                                 hash_idx=["h1", "h2"],
                                 hash_size=2)

        multi_hash.intersect_containers()

        self.assertEqual(multi_hash.intersection_ids,
                         {id(node) for node in multi_hash})

    def test_12_multihash_zero_prune_is_empty(self):
        multi_hash = MultiHashed(nodes_with_hashes(),
                                 hash_idx=["h1", "h2"],
                                 hash_size=2)

        multi_hash.prune(0)

        self.assertEqual(len(multi_hash), 0)

    def test_13_multihash_without_displacement_SO_key_sorted_insertion(self):
        worse = Node(h1="A", h2=1, fitness=1)
        best = Node(h1="A", h2=1, fitness=0)
        multi_hash = MultiHashed([best],
                                 hash_idx=["h1", "h2"],
                                 hash_size=1,
                                 displacement=False)

        multi_hash.append(worse)

        self.assertNotIn(worse, multi_hash)
        self.assertEqual(multi_hash.intersection_ids,
                         {id(best)})

    def test_14_beam_search_iterates_over_multihash_tree(self):
        initial = SearchNode(fitness=0, h1="A", h2=1)
        tree = Tree([initial],
                    storage=TreeStorage(hash_idx=["h1", "h2"],
                                        hash_size=2,
                                        multi_hash=True,
                                        archive_size=-1))

        BeamSearch(br=2, be=1).grow(tree, depth=1)

        self.assertEqual(len(tree.nodes), 1)
        self.assertEqual(next(iter(tree.nodes)).fitness, 1)

    def test_15_lrts_iterates_over_slots(self):
        initial = SearchNode(fitness=0, h1="A", h2=1, lazy_slot=0)
        tree = Tree([initial], archive_size=-1)

        LazyRaceTreeSearch(br=2, be=1).grow(tree, depth=1)

        self.assertFalse(tree.slotted)
        self.assertEqual(len(tree.nodes), 1)
        self.assertEqual(next(iter(tree.nodes)).fitness, 1)


if __name__ == '__main__':
    unittest.main()