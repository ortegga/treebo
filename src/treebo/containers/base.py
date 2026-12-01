# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from abc import ABC, abstractmethod
from typing import Iterable, Union

from treebo.comparison.abstract import AbstractComparison
from treebo.comparison.comparison import Comparison
from treebo.node import Node, FITNESS

class NodeContainer(ABC):
    """
    Template for containers of nodes, subclasses should allow manipulation of a set of nodes during a search with basic
    list-inspired operations such as adding/popping nodes, iterating over content, sorting, etc. In particular the sort
    logic should rely on the Comparison class for modularity e.g. to mix single- and multi-objective comparisons in the
    same search. This class is the entry point to modify comparison rules globally in a search.
    """
    COMPARISON: AbstractComparison = Comparison.DEFAULT_COMPARISON
    
    @classmethod
    def set_comparison(cls, comparison:AbstractComparison):
        """Set the comparison implementation shared by containers.

        Args:
            comparison: Comparison object or class used for ordering.
        """
        cls.COMPARISON = comparison
        
    @property
    def comparison(self):
        """Return the active comparison implementation."""
        return self.COMPARISON
    
    @abstractmethod
    def add_nodes(self, nodes: Iterable[Node]):
        raise NotImplementedError
    
    @abstractmethod
    def sort_nodes(self,
                   node_key:str,
                   reverse:bool):
        raise NotImplementedError
    
    @abstractmethod
    def clear(self):
        raise NotImplementedError
    
    @abstractmethod
    def prune(self,
              n:int,
              node_key:str):
        raise NotImplementedError
    
    @property
    def first(self):
        """Return the first node in container, or ``None`` if empty.

        Returns:
            The first node according to container iteration order.
            In an archive that stays sorted, this is the best node too.
        """
        return next(iter(self), None)
    
    def map(self, func: Union[str, callable]):
        """Map a field name or callable over contained nodes.

        Args:
            func: Node field name or callable receiving one node.

        Returns:
            A lazy iterator over mapped values.
        """
        if isinstance(func, str):
            return (nd[func] for nd in self)
        else:
            return map(func, self)
    
    @property
    def nodes_fitness(self):
        """Return a lazy iterator over node fitness values."""
        return self.map(lambda nd: nd.fitness)
    
    @abstractmethod
    def pop(self,*args,**kwargs):
        raise NotImplementedError
    
    def pop_all(self):
        """Yield and remove nodes until the container is empty.

        Returns:
            A generator yielding removed nodes.
        """
        while self:
            yield self.pop()
    
    @abstractmethod
    def __iter__(self):
        raise NotImplementedError
    
    @abstractmethod
    def __len__(self):
        raise NotImplementedError
    
    def __getitem__(self, item):
        raise NotImplementedError

class ProxyContainer(NodeContainer):
    """Forward container operations to an underlying node container."""

    def __init__(self, nodes: NodeContainer):
        """Wrap ``nodes`` without copying it."""
        self.nodes = nodes

    @property
    def first(self):
        """Return the first archived node, or ``None`` if empty.

        Returns:
            The first node according to underlying-container iteration order.
            This is the best node only when that order reflects the archive's
            configured comparison.
        """
        return self.nodes.first

    def append(self, node):
        """Append one node to the wrapped container."""
        self.add_nodes([node])

    def add_nodes(self, nodes):
        """Append nodes to the wrapped container."""
        self.nodes.add_nodes(nodes)

    def map(self, func: Union[str, callable]):
        """Map a field name or callable over contained nodes.

        Args:
            func: Node field name or callable receiving one node.

        Returns:
            A lazy iterator over mapped values.
        """
        return self.nodes.map(func)

    def pop(self, *args, **kwargs):
        return self.nodes.pop(*args, **kwargs)

    def sort_nodes(self, *args, **kwargs):
        self.nodes.sort_nodes(*args, **kwargs)

    def prune(self, *args, **kwargs):
        self.nodes.prune(*args, **kwargs)

    def remove(self, node):
        """Remove a node from the wrapped container if supported."""
        self.nodes.remove(node)
        
    def __iter__(self):
        return self.nodes.__iter__()

    def __len__(self):
        return self.nodes.__len__()

    def __getitem__(self, item):
        return self.nodes.__getitem__(item)

    def clear(self):
        self.nodes.clear()

    def __repr__(self):
        return self.nodes.__repr__()
    
    def __bool__(self):
        return bool(self.nodes)