# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

"""Small beam-search example: minimize a fixed-length sequence sum."""

from treebo.algorithms.beam_search import BeamSearch
from treebo import Node, Tree


class SumNode(Node):
    """Search node for choosing one value at each position.
       A node represents a partial sequence of any length."""
    
    VALUES = (1, 4, 7, 12)

    @classmethod
    def root(cls, first_value):
        """Create and evaluate a root node from its first value."""
        root = cls(path=[first_value])
        root.compute()
        return root

    def compute(self):
        """Compute the partial sequence length and search fitness of a node."""
        self["length"] = len(self["path"])
        self.fitness = sum(self["path"])

    def branch(self, br=None):
        """Create the next partial sequences."""
        values = self.VALUES if br is None else self.VALUES[:br]
        children = []
        for value in values:
            child = SumNode(path=self["path"] + [value])    # Beware of mutable references!
            child.compute()
            children.append(child)
        return children


root = SumNode.root(first_value=1)
tree = Tree([root], archive_size=1)
algo = BeamSearch(br=3, be=4)   # 3 best children per node (branching factor), 4 best nodes per level (beam width)
tree = algo.grow(tree, depth=5)

print(f"Best solution found after {tree.node_count} evaluations:\n", 
      tree.archive.best.pretty())