# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from treebo.algorithms.algorithm import Algorithm
from itertools import chain

class BnB(Algorithm):
    """Branch-and-bound search algorithm."""

    def __init__(self,
                 iter_key=None,       # key on which to sort the tree prior to popping the current node (or batch). None for fitness.
                 heuristic_key=None,  # ibidem, applying only while tree.archive.best is None. Default equals to iter_key.
                 br=None,             # when it applies, the branching factor
                 batchsize=1,         # can branch in batches for efficiency
                 nproc=1):
        """Configure branch-and-bound ordering and expansion.

        Args:
            iter_key: Node field used to select nodes for expansion.
            heuristic_key: Temporary ordering field while no archive best
                node exists.
            br: Branching factor passed to nodes.
            batchsize: Number of nodes expanded per iteration.
            nproc: Number of worker processes reserved by the base class.
        """
        super().__init__(nproc)
        self.br = br
        self.batchsize = batchsize
        self.__iter_key = iter_key
        self.__heuristic_key = heuristic_key
    
    def iter_key(self, tree):
        """Return the active node-ordering field.

        Args:
            tree: Tree whose archive state determines the ordering mode.

        Returns:
            The field used to select the next nodes.
        """
        if self.__heuristic_key is not None:
            if tree.archive.best is None:
                return self.__heuristic_key
        return self.__iter_key
    
    def grow(self,
             tree,
             max_iters=None):
        """Expand a tree until exhausted or a limit is reached.

        Args:
            tree: Tree to mutate.
            max_iters: Maximum number of iterations, or ``None`` for no
                explicit limit.

        Returns:
            The mutated tree.
        """
        
        iters = 0
        def growing():
            # todo: custom stopping criterion
            return bool(tree.nodes) and (max_iters is None or iters < max_iters)
        
        while growing():
            self._grow_one_iter(tree)
            iters += 1
            if self._callback:
                self._callback(tree, iters)
        return tree
            
    def _grow_one_iter(self, tree):
        """Expand one batch and add its non-sterile children.

        Args:
            tree: Tree to mutate.
        """
        batch = tree.pop_best(key=self.iter_key(tree),
                              n=self.batchsize)
        batch.reverse()
        children = []
        while batch:
            curr = batch.pop()
            children.extend(curr.branch_and_bound(tree, br=self.br))
        # we assume it is more efficient to archive first the branch
        tree.archive_nodes(children)
        # and then append the non-sterile nodes, but this might not be the case
        tree.add_nodes([child for child in children if not child.sterile])
