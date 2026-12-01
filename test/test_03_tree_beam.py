# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import copy
import unittest
from treebo.node import Node
from treebo.tree import Tree
from random import shuffle

class TestTreeBeam(unittest.TestCase):
    def setUp(self):
        nodes = []
        for i in range(20):
            node = Node({'fitness': i,
                         'slot': 1. / (i // 2 + 1)})
            node.compute()
            nodes.append(node)
        self.t_beam_id_ref = frozenset(map(id, nodes[:10]))
        self.st_beam_id_ref = frozenset(map(id, nodes[0::2]))
        self.best_node = nodes[0]
        shuffle(nodes)
        self.t = Tree(nodes)
        self.st = copy.copy(self.t)
        self.st.slotify(slot_idx='slot')
        
    def test_01_beam(self):
        self.t.prune(10)
        self.st.nodes.prune_values(1)
        self.t_beam_id = frozenset(map(id, self.t.nodes))
        self.st_beam_id = frozenset(map(id, self.st.nodes))
        self.assertEqual(self.t_beam_id_ref, self.t_beam_id)
        self.assertEqual(self.st_beam_id_ref, self.st_beam_id)
        
    def test_02_archive(self):
        self.t.archive_tree()
        self.st.archive_tree()
        self.assertListEqual(list(self.t.archive.nodes), list(self.st.archive.nodes))
        self.assertEqual(list(self.t.archive.nodes), [self.best_node])

if __name__ == '__main__':
    unittest.main()
