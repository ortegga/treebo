# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from typing import Union, Iterable
from treebo.comparison.abstract import AbstractComparison
from treebo.node import Node, FITNESS
from treebo.comparison.base import BaseComparison
from treebo.comparison.mo import EnergyComparison, MOComparison, ParetoComparison, RicciardiComparison
from treebo.comparison.preshuffle import PreShuffleComparison

class Comparison(AbstractComparison):
    """
    Object that registers and manages all comparison types applied in a search for the different node keys.
    """
    _COMPARISON_TYPE = Union[AbstractComparison, type(AbstractComparison)]
    DEFAULT_COMPARISON = BaseComparison
    NAMED_COMPARISONS = {'so': BaseComparison,
                         'lexicographic': BaseComparison,
                         'mo': MOComparison,
                         'nsga': MOComparison,
                         'pareto': ParetoComparison,
                         'ricciardi': RicciardiComparison,
                         'energy': EnergyComparison,
                         }
    NAMED_COMPARISONS.update({k + '_preshuffled': PreShuffleComparison(v) for k, v in NAMED_COMPARISONS.items()})
    NAMED_COMPARISONS.update({"preshuffled": PreShuffleComparison(BaseComparison),})
        
    def __init__(self, **node_key_comparison_map: dict[str:Union[str, _COMPARISON_TYPE]]):
        """Create comparison rules keyed by node field.

        Args:
            **node_key_comparison_map: Mapping from node fields to named or
                comparison implementations.
        """
        self.__comparison_map = {}
        self.update_comparison_map(node_key_comparison_map=node_key_comparison_map)
        
    def reset(self):
        """Remove all explicitly configured comparison rules."""
        self.__comparison_map = {}
    
    def get_comparison(self, node_key: str):
        """
        Get the comparison rules associated to a node_key, defaulting to BaseComparison (real-valued or lexicographic)

        Args:
            node_key: Node field whose comparison rules are requested.

        Returns:
            The configured comparison implementation, or the default one.
        """
        # TODO: consider logging a warning the first time an undeclared comparison is asked?
        return self.__comparison_map.get(node_key, self.DEFAULT_COMPARISON)
    
    def update_comparison_map(self, node_key_comparison_map: dict[str:Union[str, _COMPARISON_TYPE]]):
        """Update comparison rules, overwriting existing entries.

        Args:
            node_key_comparison_map: Mapping from node fields to comparison
                types or registered names.

        Raises:
            ValueError: If a comparison name or value is invalid.
        """
        for _node_key, _comparison in node_key_comparison_map.items():
            if isinstance(_comparison, str):
                _comparison_lc = _comparison.lower()
                if _comparison_lc in self.NAMED_COMPARISONS:
                    self.__comparison_map[_node_key] = self.NAMED_COMPARISONS[_comparison_lc]
                else:
                    raise ValueError(f"Unknown comparison {_comparison} provided for {_node_key}")
            elif isinstance(_comparison, self._COMPARISON_TYPE):
                self.__comparison_map[_node_key] = _comparison
            else:
                raise ValueError(f"Wrong comparison value provided for {_node_key}")
    
    def sort(self,
             nodelist:list[Node],
             node_key:str=FITNESS,
             reverse:bool=False) -> None:
        """
        Inplace sorting.
        
        Parameters
        ----------
        nodelist : list[Node]
            The list of nodes to sort.
        node_key : str, optional
            The key to use for sorting, by default FITNESS
        reverse : bool, optional
            If True, sort in descending order, by default False
        """
        self.get_comparison(node_key).sort(nodelist=nodelist,
                                           node_key=node_key,
                                           reverse=reverse)
    def sorted(self,
               nodes:Iterable[Node],
               node_key:str=FITNESS,
               reverse:bool=False) -> list[Node]:
        """
        Return a sorted list from an iterable.

        Parameters
        ----------
        nodes : Iterable[Node]
            The iterable of nodes to sort.
        node_key : str, optional
            The key to use for sorting, by default FITNESS
        reverse : bool, optional
            If True, sort in descending order, by default False
        
        Returns
        -------
        list[Node]
            A new list containing the sorted nodes.
        """
        return self.get_comparison(node_key).sorted(nodes=nodes,
                                                    node_key=node_key,
                                                    reverse=reverse)
        
    def prune(self,
              nodelist:list[Node],
              n:int,
              node_key:str=FITNESS) -> None:
        """
        Inplace pruning.
        
        Parameters
        ----------
        nodelist : list[Node]
            The list of nodes to prune.
        n : int
            The number of nodes to keep.
        node_key : str, optional
            The key to use for pruning, by default FITNESS
        """
        self.get_comparison(node_key).prune(nodelist=nodelist,
                                            n=n,
                                            node_key=node_key)
        
    def selected(self,
                 nodes:Iterable[Node],
                 n:int,
                 node_key:str=FITNESS) -> list[Node]:
        """
        Return a list of the best nodes from an iterable.

        Parameters
        ----------
        nodes : Iterable[Node]
            The iterable of nodes to select from.
        n : int
            The number of nodes to select.
        node_key : str, optional
            The key to use for selection, by default FITNESS

        Returns
        -------
        list[Node]
            A new list containing the selected nodes.
        """
        return self.get_comparison(node_key).selected(nodes=nodes,
                                                      n=n,
                                                      node_key=node_key)
    
    def pop_best(self,
                 nodelist:list[Node],
                 n:int=1,
                 node_key:str=FITNESS) -> list[Node]:
        """
        Pop the best items by some key, list is sorted inplace.

        Parameters
        ----------
        nodelist : list[Node]
            The list of nodes to pop from.
        n : int, optional
            The number of nodes to pop, by default 1
        node_key : str, optional
            The key to use for popping, by default FITNESS

        Returns
        -------
        list[Node]
            A new list containing the popped nodes.
        """
        return self.get_comparison(node_key).pop_best(nodelist=nodelist,
                                                      n=n,
                                                      node_key=node_key)

    def reference(self,
                  nodes:Iterable[Node],
                  node_key:str=FITNESS) -> list[Node]:
        """
        Return a list of reference nodes.

        Parameters
        ----------
        nodes : Iterable[Node]
            The iterable of nodes to reference.
        node_key : str, optional
            The key to use for referencing, by default FITNESS

        Returns
        -------
        list[Node]
            A new list containing the reference nodes.
        """
        return self.get_comparison(node_key).reference(nodes=nodes,
                                                       node_key=node_key)
    
    def __repr__(self):
        """Return a representation containing configured comparison rules."""
        return f"{self.__class__.__name__}({self.__comparison_map})"