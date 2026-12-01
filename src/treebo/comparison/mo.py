# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from typing import Iterable
from treebo.comparison.base import BaseComparison
from treebo.node import Node, FITNESS
from pygmo import sort_population_mo, select_best_N_mo, fast_non_dominated_sorting
from numpy import argmin, argsort, array, inf, unique, nan, delete, newaxis, full_like, divide, column_stack, einsum
from numpy.linalg import norm

class MOComparison(BaseComparison):
    """
    Class containing the base comparison rules to be applied to a list of nodes for its multi-objective manipulation,
    it defaults to NSGA-like sorting, i.e. based on (Pareto dominance index, crowding distance) lexicographically.
    """
    MO = True

    @classmethod
    def sort(cls,
             nodelist:list[Node],
             node_key:str=FITNESS,
             reverse:bool=False) -> None:
        """
        Sort nodes in place using multi-objective ordering.

        Args:
            nodelist: List to reorder.
            node_key: Field containing objective vectors.
            reverse: Whether to reverse the ordering.

        Returns:
            ``None``.
        """
        nodelist[:] = cls.sorted(nodes=nodelist, node_key=node_key, reverse=reverse)
    
    @classmethod
    def sorted(cls,
               nodes:Iterable[Node],
               node_key:str=FITNESS,
               reverse:bool=False) -> list[Node]:
        """
        Return a sorted list from an iterable.

        Args:
            nodes: Nodes to order.
            node_key: Field containing objective vectors.
            reverse: Whether to reverse the ordering.

        Returns:
            A new ordered list.
        """
        _nodes = nodes if isinstance(nodes, list) else list(nodes)
        if len(_nodes) > 1:
            sort_values = [_nd[node_key] for _nd in _nodes]
            sort_idx = sort_population_mo(points=sort_values)
            return [_nodes[i] for i in (sort_idx if not reverse else sort_idx[::-1])]
        else:
            return _nodes
    
    @classmethod
    def prune(cls,
              nodelist:list[Node],
              n:int,
              node_key:str=FITNESS):
        """
        Inplace pruning.
        """
        nodelist[:] = cls.selected(nodes=nodelist, n=n, node_key=node_key)
    
    @classmethod
    def selected(cls,
                 nodes:Iterable[Node],
                 n:int,
                 node_key:str=FITNESS) -> list[Node]:
        """
        Return up to ``n`` nodes selected by multi-objective ranking.

        Args:
            nodes: Nodes from which to select.
            n: Maximum nodes to return.
            node_key: Field containing objective vectors.

        Returns:
            A new list of selected nodes.
        """
        _nodes = nodes if isinstance(nodes, list) else list(nodes)
        if len(_nodes) > n:
            sort_values = [_nd[node_key] for _nd in _nodes]
            select_idx = select_best_N_mo(points=sort_values, N=n)
            return [_nodes[i] for i in select_idx]
        else:
            return _nodes
        
    @classmethod
    def reference(cls,
                  nodes:Iterable[Node],
                  node_key:str=FITNESS) -> list[Node]:
        """
        Return the non-dominated nodes in a Pareto sense.

        Args:
            nodes: Nodes to inspect.
            node_key: Field containing objective vectors.

        Returns:
            The first Pareto front as a list of nodes.
        """
        _nodes = nodes if isinstance(nodes, list) else list(nodes)
        if len(_nodes) > 1:
            sort_values = [_nd[node_key] for _nd in _nodes]
            ndf, _, _, _ = fast_non_dominated_sorting(sort_values)
            return [_nodes[i] for i in ndf[0]]
        else:
            return _nodes
    
class ParetoComparison(MOComparison):
    """
    Multi-objective comparison based only on Pareto dominance: sorts by non-domination rank in a stable fashion.
    """
    @classmethod
    def selected(cls,
                 nodes:Iterable[Node],
                 n:int,
                 node_key:str=FITNESS) -> list[Node]:
        """
        Return a pruned list from an iterable.
        """
        _nodes = nodes if isinstance(nodes, list) else list(nodes)
        if len(_nodes) > 1:
            sort_values = [_nd[node_key] for _nd in _nodes]
            _, _, _, select_idx = fast_non_dominated_sorting(sort_values)
            select_idx = argsort(select_idx)[:n]
            return [_nodes[i] for i in select_idx]
        else:
            return _nodes
    
    @classmethod
    def sorted(cls,
               nodes:Iterable[Node],
               node_key:str=FITNESS,
               reverse:bool=False) -> list[Node]:
        """
        Return a sorted list from an iterable.
        """
        _nodes = nodes if isinstance(nodes, list) else list(nodes)
        if len(_nodes) > 1:
            sort_values = [_nd[node_key] for _nd in _nodes]
            _, _, _, sort_idx = fast_non_dominated_sorting(sort_values)
            sort_idx = argsort(sort_idx)
            return [_nodes[i] for i in (sort_idx if not reverse else sort_idx[::-1])]
        else:
            return _nodes


class RicciardiComparison(MOComparison):
    """
    Multi-objective comparison based on Ricciardi's energy-based archiving. Only greedy selection is considered.
    Ricciardi, L.A., Vasile, M. (2019). Improved Archiving and Search Strategies for Multi Agent Collaborative Search. https://doi.org/10.1007/978-3-319-89988-6_26
    """
    TOL = 1e-12
    SQUARE_DISTANCE = True
    @classmethod
    def selected(cls,
                 nodes:Iterable[Node],
                 n:int,
                 node_key:str=FITNESS) -> list[Node]:
        """
        Return a sorted list from an iterable.
        """
        _nodes = nodes if isinstance(nodes, list) else list(nodes)
        if len(_nodes) > n:
            nodes_fitness = array([_nd[node_key] for _nd in _nodes])
            ndfs, _, _, _ = fast_non_dominated_sorting(nodes_fitness)
            remaining = n
            selected = []
            for ndf in ndfs:
                if len(ndf) <= remaining:
                    remaining -= len(ndf)
                    selected.extend(ndf)
                    continue
                else:
                    last_selected = []
                    ndf_fitness = nodes_fitness[ndf]
                    n_obj = ndf_fitness.shape[1]
                    front_extrema = unique(argmin(ndf_fitness, axis=0))
                    if len(front_extrema) >= remaining:
                        selected.extend(ndf[front_extrema[:remaining]])
                        break
                    else:
                        last_selected.extend(ndf[front_extrema])
                        remaining -= len(front_extrema)

                        ndf = delete(ndf, front_extrema)
                        ndf_fitness = nodes_fitness[ndf]
                        ls_fitness = nodes_fitness[last_selected]
                        # TODO: scaling?
                        diff = ndf_fitness[:, newaxis, :] - ls_fitness[newaxis, :, :]
                        if cls.SQUARE_DISTANCE:
                            norms = einsum('ijk,ijk->ij', diff, diff)
                        else:
                            norms = norm(diff, axis=2)
                        distances = full_like(norms, inf, dtype=float)
                        divide(1.0, norms, out=distances, where=norms > cls.TOL)
                        energies = distances.sum(axis=1)
                        while remaining > 0:
                            next_idx = argmin(energies)
                            next_node = ndf[next_idx]
                            last_selected.append(next_node)
                            remaining -= 1
                            if remaining == 0:
                                break
                            ndf = delete(ndf, next_idx)
                            ndf_fitness = nodes_fitness[ndf]
                            ls_fitness = nodes_fitness[last_selected]
                            # distances = delete(distances, next_idx, axis=0)
                            energies = delete(energies, next_idx)
                            diff = ndf_fitness[:, newaxis, :] - ls_fitness[[-1]][newaxis, :, :]
                            if cls.SQUARE_DISTANCE:
                                new_norms_col = einsum('ijk,ijk->ij', diff, diff)
                            else:
                                new_norms_col = norm(diff, axis=2)
                            new_distances_col = full_like(new_norms_col, inf, dtype=float)
                            divide(1.0, new_norms_col, out=new_distances_col, where=new_norms_col > cls.TOL)
                            # distances = column_stack((distances, new_distances_col))
                            energies += new_distances_col[:, 0]
                        selected.extend(last_selected)
            return [_nodes[i] for i in selected]
        else:
            return _nodes # cls.sorted(_nodes) ?
            
    @classmethod
    def sorted(cls,
               nodes:Iterable[Node],
               node_key:str=FITNESS,
               reverse:bool=False) -> list[Node]:
        """
        Return a sorted list from an iterable.
        """
        _nodes = nodes if isinstance(nodes, list) else list(nodes)
        # TODO: refactor duplicate code wrt selected
        if len(_nodes) > 1:
            nodes_fitness = array([_nd[node_key] for _nd in _nodes])
            ndfs, _, _, _ = fast_non_dominated_sorting(nodes_fitness)
            remaining = len(_nodes)
            selected = []
            for ndf in ndfs:
                last_selected = []
                ndf_fitness = nodes_fitness[ndf]
                n_obj = ndf_fitness.shape[1]
                front_extrema = unique(argmin(ndf_fitness, axis=0))

                last_selected.extend(ndf[front_extrema])
                remaining -= len(front_extrema)

                ndf = delete(ndf, front_extrema)
                ndf_fitness = nodes_fitness[ndf]
                ls_fitness = nodes_fitness[last_selected]
                # TODO: scaling?
                diff = ndf_fitness[:, newaxis, :] - ls_fitness[newaxis, :, :]
                if cls.SQUARE_DISTANCE:
                    norms = einsum('ijk,ijk->ij', diff, diff)
                else:
                    norms = norm(diff, axis=2)
                distances = full_like(norms, inf, dtype=float)
                divide(1.0, norms, out=distances, where=norms > cls.TOL)
                energies = distances.sum(axis=1)
                while len(ndf) > 0:
                    next_idx = argmin(energies)
                    next_node = ndf[next_idx]
                    last_selected.append(next_node)
                    remaining -= 1
                    if remaining == 0:
                        break
                    ndf = delete(ndf, next_idx)
                    ndf_fitness = nodes_fitness[ndf]
                    ls_fitness = nodes_fitness[last_selected]
                    # distances = delete(distances, next_idx, axis=0)
                    energies = delete(energies, next_idx)
                    diff = ndf_fitness[:, newaxis, :] - ls_fitness[[-1]][newaxis, :, :]
                    if cls.SQUARE_DISTANCE:
                        new_norms_col = einsum('ijk,ijk->ij', diff, diff)
                    else:
                        new_norms_col = norm(diff, axis=2)
                    new_distances_col = full_like(new_norms_col, inf, dtype=float)
                    divide(1.0, new_norms_col, out=new_distances_col, where=new_norms_col > cls.TOL)
                    # distances = column_stack((distances, new_distances_col))
                    energies += new_distances_col[:, 0]
                selected.extend(last_selected)
            return [_nodes[i] for i in (selected if not reverse else selected[::-1])]
        else:
            return _nodes

class EnergyComparison(RicciardiComparison):
    """
    Multi-objective comparison based on Ricciardi's energy-based archiving. Only greedy selection is considered.
    Ricciardi, L.A., Vasile, M. (2019). Improved Archiving and Search Strategies for Multi Agent Collaborative Search. https://doi.org/10.1007/978-3-319-89988-6_26
    """
    SQUARE_DISTANCE = False