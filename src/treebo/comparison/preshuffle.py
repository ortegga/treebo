# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from typing import Iterable, Type
from random import shuffle
from treebo.comparison.base import BaseComparison
from treebo.node import Node, FITNESS

class PreShuffleComparison(BaseComparison):
    """
    Instantiable comparison class that takes as argument another comparison class or object and pre-shuffles before
    any kind of sorting, as to add randomness.
    """
    def __init__(self, comparison: BaseComparison | Type[BaseComparison]):
        """Wrap a comparison and shuffle candidates before each operation.

        Args:
            comparison: Comparison class or object to delegate to.
        """
        self.__comparison = comparison
        
    def sort(self,
             nodelist: list[Node],
             node_key: str = FITNESS,
             reverse: bool = False) -> None:
        """
        Shuffle and sort a node list in place.

        Args:
            nodelist: List to shuffle and reorder.
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.

        Returns:
            ``None``.
        """
        shuffle(nodelist)
        self.__comparison.sort(nodelist=nodelist,
                               node_key=node_key,
                               reverse=reverse)
    
    def sorted(self,
               nodes: Iterable[Node],
               node_key: str = FITNESS,
               reverse: bool = False) -> list[Node]:
        """
        Return a sorted list from an iterable.

        Args:
            nodes: Nodes to shuffle and order.
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.

        Returns:
            A new shuffled-then-sorted list.
        """
        _nodes = list(nodes)
        shuffle(_nodes)
        return self.__comparison.sorted(nodes=_nodes,
                                        node_key=node_key,
                                        reverse=reverse)
    
    def prune(self,
              nodelist: list[Node],
              n: int,
              node_key: str = FITNESS):
        """
        Shuffle and prune a node list in place.

        Args:
            nodelist: List to shuffle and truncate.
            n: Maximum nodes to keep.
            node_key: Node field used for comparison.

        Returns:
            ``None``.
        """
        shuffle(nodelist)
        self.__comparison.prune(nodelist=nodelist,
                                n=n,
                                node_key=node_key)
    
    def selected(self,
                 nodes: Iterable[Node],
                 n: int,
                 node_key: str = FITNESS) -> list[Node]:
        """
        Return a pruned list from an iterable.

        Args:
            nodes: Nodes to shuffle and select from.
            n: Maximum nodes to return.
            node_key: Node field used for comparison.

        Returns:
            A new shuffled-then-selected list.
        """
        _nodes = list(nodes)
        shuffle(_nodes)
        return self.__comparison.selected(nodes=_nodes,
                                          n=n,
                                          node_key=node_key)
    
    def pop_best(self,
                 nodelist: list[Node],
                 n: int = 1,
                 node_key: str = FITNESS) -> list[Node]:
        """
        Shuffle, sort, and remove the best items.

        Args:
            nodelist: List to mutate.
            n: Number of nodes to remove.
            node_key: Node field used for comparison.

        Returns:
            The removed nodes.
        """
        shuffle(nodelist)
        return self.__comparison.pop_best(nodelist=nodelist,
                                          n=n,
                                          node_key=node_key)
    
    def reference(self,
                  nodes: Iterable[Node],
                  node_key: str = FITNESS) -> list[Node]:
        """
        Return the very best item.

        Args:
            nodes: Nodes to shuffle and inspect.
            node_key: Node field used for comparison.

        Returns:
            The reference set returned by the wrapped comparison.
        """
        _nodes = list(nodes)
        shuffle(_nodes)
        return self.__comparison.reference(nodes=_nodes,
                                           node_key=node_key)
    
    def get_comparison(self, node_key: str = FITNESS) -> BaseComparison:
        """Return this preshuffling comparison wrapper.

        Args:
            node_key: Ignored; retained for comparison-interface compatibility.

        Returns:
            This comparison object.
        """
        return self

    def is_mo(self) -> bool:
        """Return whether the wrapped comparison is multi-objective.

        Returns:
            ``True`` when the wrapped comparison is multi-objective.
        """
        return self.__comparison.is_mo()
    
    def __repr__(self):
        return f"{self.__class__.__name__}({self.__comparison})"
