# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from abc import ABC, abstractmethod
from typing import Iterable
from treebo.node import Node, FITNESS

class AbstractComparison(ABC):
    """
    Template for comparison rules.
    """
    MO = False

    @abstractmethod
    def sort(self,
             nodelist: list[Node],
             node_key: str = FITNESS,
             reverse: bool = False) -> None:
        """
        Inplace sorting.

        Args:
            nodelist: List to reorder in place.
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.

        Returns:
            ``None``. The input list is mutated.
        """
    
    @abstractmethod
    def sorted(self,
               nodes: Iterable[Node],
               node_key: str = FITNESS,
               reverse: bool = False) -> list[Node]:
        """
        Return a sorted list from an iterable.

        Args:
            nodes: Nodes to order.
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.

        Returns:
            A new ordered list.
        """
    
    @abstractmethod
    def prune(self,
              nodelist: list[Node],
              n: int,
              node_key: str = FITNESS) -> None:
        """
        Inplace pruning.

        Args:
            nodelist: List to prune in place.
            n: Maximum number of nodes to keep.
            node_key: Node field used for comparison.

        Returns:
            ``None``. The input list is mutated.
        """
    
    @abstractmethod
    def selected(self,
                 nodes: Iterable[Node],
                 n: int,
                 node_key: str = FITNESS) -> list[Node]:
        """
        Return a pruned list from an iterable.

        Args:
            nodes: Nodes from which to select.
            n: Maximum number of nodes to return.
            node_key: Node field used for comparison.

        Returns:
            A new list containing selected nodes.
        """
    
    @abstractmethod
    def pop_best(self,
                 nodelist: list[Node],
                 n: int = 1,
                 node_key: str = FITNESS) -> list[Node]:
        """
        Pop the best items by some key, list is sorted inplace.

        Args:
            nodelist: List to mutate.
            n: Number of nodes to remove.
            node_key: Node field used for comparison.

        Returns:
            The removed nodes.
        """
    
    @abstractmethod
    def reference(self,
                  nodes: Iterable[Node],
                  node_key: str = FITNESS) -> list[Node]:
        """
        Return the comparison reference set.

        Args:
            nodes: Nodes to inspect.
            node_key: Node field used for comparison.

        Returns:
            A list containing the best node for single-objective comparison,
            or the non-dominated nodes for multi-objective comparison.
        """

    @classmethod
    def get_comparison(cls, node_key: str) -> "AbstractComparison":
        """
        Return a comparison object for a given node key.
        """
        return cls

    @classmethod
    def is_mo(cls) -> bool:
        """
        Return True if the comparison is multi-objective.
        """
        return cls.MO