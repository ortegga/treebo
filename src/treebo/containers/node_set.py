# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from typing import Iterable
from collections import UserDict
import pygmo as pg
import numpy as np
from treebo.node import Node, FITNESS
from treebo.containers.base import NodeContainer


def _rebuild_node_set(cls, nodes):
    return cls(nodes)


class NodeSet(UserDict, NodeContainer):
    """
    NodeContainer that stores nodes in a dictionary with their id as key, allowing for fast membership testing and removal.
    """
    def __init__(self, nodes: Iterable[Node] = None):
        """Create an identity-based node set.

        Args:
            nodes: Optional initial nodes.
        """
        super().__init__()
        if nodes is not None:
            self.add_nodes(nodes)

    def __reduce_ex__(self, protocol):
        return (_rebuild_node_set, (self.__class__, list(self.values())))
            
    def add_nodes(self,
                  nodes:Iterable[Node]):
        """Add nodes, keyed internally by object identity."""
        for node in nodes:
            self.append(node)

    def append(self, node:Node):
        """Add one node to the set.

        Args:
            node: Node to add, tracked by object identity.
        """
        self[node.id] = node

    def sort_nodes(self,
                   node_key:str=FITNESS,
                   reverse:bool=False) -> None:
        """Reorder stored nodes according to the active comparison.

        Args:
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.
        """
        self.data = {nd.id: nd for nd in self.comparison.sorted(nodes=self,
                                                                 node_key=node_key,
                                                                 reverse=reverse)}
    
    def prune(self,
              n:int,
              node_key:str=FITNESS) -> None:
        """Keep the best ``n`` nodes.

        Args:
            n: Maximum number of nodes to retain.
            node_key: Node field used for comparison.
        """
        self.data = {nd.id: nd for nd in self.comparison.selected(nodes=self,
                                                                   n=n,
                                                                   node_key=node_key)}
    
    def pop_best(self,
                 n:int=1,
                 node_key=FITNESS) -> list[Node]:
        """Remove and return the best ``n`` nodes.

        Args:
            n: Number of nodes to remove.
            node_key: Node field used for comparison.

        Returns:
            The removed nodes in comparison order.
        """
        self.sort_nodes(node_key=node_key)
        retval= list(self.values())[:n]
        for nd in retval:
            del self[nd.id]
        return retval

    def pop(self, key=None):
        if key is None:
            return self.data.popitem()[1]
        return self.data.pop(key)

    def items(self):
        return self.data.items()

    def keys(self):
        return self.data.keys()

    def values(self):
        return self.data.values()

    def clear(self):
        self.data.clear()

    def __iter__(self):
        """
        Iterates over the nodes contained in the NodeContainer values.
        """
        return iter(self.data.values())

    def __contains__(self, node: Node):
        return node.id in self.data
    
    def remove(self, node: Node):
        """Remove ``node`` by identity if present."""
        self.data.pop(node.id, None)

if __name__ == "__main__":
    # simple test
    from treebo.node import Node
    from treebo.comparison.base import BaseComparison

    nodes = [Node(fitness=i) for i in range(10)]
    ns = NodeSet()
    ns.add_nodes(nodes)
    print("Before sorting:", ns)
    ns.sort_nodes(node_key=FITNESS, reverse=True)
    print("After sorting:", ns)
    ns.prune(n=5, node_key=FITNESS)
    print("After pruning:", ns)