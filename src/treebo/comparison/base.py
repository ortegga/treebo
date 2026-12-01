# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from typing import Iterable
from treebo.node import Node, FITNESS
from treebo.comparison.abstract import AbstractComparison

class BaseComparison(AbstractComparison):
    """
    Class containing the base comparison rules to be applied to a list of nodes for its single-objective manipulation,
    can also be used with tuple keys for lexicographic comparison.
    """
    # TODO: might need to remove defaults if they are at higher level
    @classmethod
    def sort(cls,
             nodelist:list[Node],
             node_key:str=FITNESS,
             reverse:bool=False) -> None:
        """
        Sort a node list in place.

        Args:
            nodelist: List to reorder.
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.

        Returns:
            ``None``.
        """
        nodelist.sort(key=lambda _node: _node[node_key], reverse=reverse)
    
    @classmethod
    def sorted(cls,
               nodes:Iterable[Node],
               node_key:str=FITNESS,
               reverse:bool=False) -> list[Node]:
        """
        Return a sorted list from an iterable.

        Args:
            nodes: Nodes to order.
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.

        Returns:
            A new sorted list.
        """
        return sorted(nodes, key=lambda _node: _node[node_key], reverse=reverse)
    
    @classmethod
    def prune(cls,
              nodelist:list[Node],
              n:int,
              node_key:str=FITNESS) -> None:
        """
        Prune a node list in place.

        Args:
            nodelist: List to truncate.
            n: Maximum nodes to keep.
            node_key: Node field used for comparison.

        Returns:
            ``None``.
        """
        cls.sort(nodelist=nodelist, node_key=node_key)
        del nodelist[n:]
    
    @classmethod
    def selected(cls,
                 nodes:Iterable[Node],
                 n:int,
                 node_key:str=FITNESS) -> list[Node]:
        """
        Return a pruned list from an iterable.

        Args:
            nodes: Nodes from which to select.
            n: Maximum nodes to return.
            node_key: Node field used for comparison.

        Returns:
            A new list containing the best nodes.
        """
        return cls.sorted(nodes=nodes, node_key=node_key)[:n]
    
    @classmethod
    def pop_best(cls,
                 nodelist:list[Node],
                 n:int=1,
                 node_key:str=FITNESS) -> list[Node]:
        """
        Pop the best items by some key after sorting in place.

        Args:
            nodelist: List to mutate.
            n: Number of nodes to remove.
            node_key: Node field used for comparison.

        Returns:
            The removed nodes.
        """
        # TODO: if not important that nodelist stays sorted, might be better to sort reverse and pop ?
        cls.sort(nodelist=nodelist,
                 node_key=node_key)
        retval = nodelist[:n]
        del nodelist[:n]
        return retval
    
    @classmethod
    def reference(cls,
                  nodes:Iterable[Node],
                  node_key:str=FITNESS) -> list[Node]:
        """
        Return the single best node as a one-element list.

        Args:
            nodes: Nodes to inspect.
            node_key: Node field used for comparison.

        Returns:
            A one-element list containing the best node.
        """
        return [min(nodes, key=lambda _nd: _nd[node_key])] if nodes else []