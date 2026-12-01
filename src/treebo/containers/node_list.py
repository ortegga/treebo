# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from typing import Iterable
import pygmo as pg
import numpy as np
from treebo.node import Node, FITNESS
from treebo.containers.base import NodeContainer

class NodeList(list, NodeContainer):
    """
    This NodeContainer represents a flat list of nodes. It is the basic brick of nodes comparisons since all containers
    will need to compare their nodes as an iterable no matter how they store them internally.
    """
    def add_nodes(self,
                  nodes:Iterable[Node]):
        """Extend the list with nodes.

        Args:
            nodes: Iterable of nodes to append.
        """
        self.extend(nodes)
    
    def sort_nodes(self,
                   node_key:str=FITNESS,
                   reverse:bool=False) -> None:
        """Sort nodes in place using the active comparison.

        Args:
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.
        """
        self.comparison.sort(nodelist=self,
                        node_key=node_key,
                        reverse=reverse)
    
    def prune(self,
              n:int,
              node_key:str=FITNESS) -> None:
        """Keep the best ``n`` nodes in place.

        Args:
            n: Maximum number of nodes to retain.
            node_key: Node field used for comparison.
        """
        self.comparison.prune(nodelist=self,
                              n=n,
                              node_key=node_key)
    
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
        return self.comparison.pop_best(nodelist=self,
                                        n=n,
                                        node_key=node_key)
