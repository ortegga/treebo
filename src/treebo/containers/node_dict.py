# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from typing import Iterable
from collections import defaultdict
from itertools import chain

from treebo.node import Node, FITNESS
from treebo.containers.base import NodeContainer
from treebo.containers.node_list import NodeList
from treebo.containers.archive import DisplacementArchive


DEFAULT_INDEX_KEY = "index"


def _rebuild_node_dict(cls, items, subclass, index_key):
    """Rebuild a NodeDict subclass with constructor metadata preserved."""
    obj = cls(subclass=subclass, index_key=index_key)
    obj.update(items)
    if isinstance(obj, SetKnowingNodeDict):
        obj._build_set()
    return obj


class NodeDict(defaultdict, NodeContainer):
    """Group nodes into child containers keyed by a node field."""
    def __init__(self,
                 nodes:Iterable[Node]=None,
                 subclass:"NodeContainer"=None,
                 index_key:str=DEFAULT_INDEX_KEY):
        """Create a keyed node container.

        Args:
            nodes: Optional initial nodes.
            subclass: Constructor or type for each bucket.
            index_key: Node field used as the bucket key.
        """
        super().__init__()
        if subclass is not None:
            self._subclass = subclass
        elif isinstance(nodes, NodeContainer):
            self._subclass = nodes.__class__
        else:
            self._subclass = NodeList
        self._index_key = index_key
        # self.__len = 0
        if nodes is not None:
            self.add_nodes(nodes)

    def __reduce_ex__(self, protocol):
        """Serialize NodeDict metadata needed to rebuild and prune buckets."""
        return (_rebuild_node_dict,
                (self.__class__, list(self.items()), self._subclass, self._index_key))

    ## NodeList imitation methods ##
    def pop(self, key=None, item=-1):
        """Remove one node or an entire keyed bucket.

        Args:
            key: Bucket key. If omitted, remove one node from the first
                bucket.
            item: Item passed to the child container for an unkeyed pop.

        Returns:
            A node for an unkeyed pop, selected by the first bucket's native
            ``pop`` contract, or the removed bucket for a keyed pop.
        """
        # TODO: could be more elegant maybe?
        if key is None:
            cont_key, container = next(iter(self.items()))
            # NB: NodeDict/NodeSet compatibility achieved like this, should be refactored
            retval = container.pop() if item == -1 else container.pop(item)  
            if not container:
                del self[cont_key]
            # self.__len -= 1
            return retval
        else:
            # TODO: len? item assignment?
            return super(defaultdict, self).pop(key)
        
    
    def append(self, node):
        """Append a node to the selected bucket.

        Args:
            node: Node whose index field selects the bucket.
        """
        self.default_factory = self._subclass
        self[node[self._index_key]].append(node)
        self.default_factory = None
    
    ## NodeContainer manipulation ##
    def add_nodes(self, node_list):
        """Append nodes to their respective buckets.

        Args:
            node_list: Iterable of nodes to add.
        """
        self.default_factory = self._subclass
        for node in node_list:
            self[node[self._index_key]].append(node)
        self.default_factory = None

    def add_n_nodes(self, node_list, n):
        """Add nodes until ``n`` successful bucket growths occur.

        Args:
            node_list: Candidate nodes.
            n: Number of successful bucket growths required.
        """
        # Careful this looks very inefficient for a NodeDict of NodeDict but currently that only exists with LRTS slots,
        # and the slotted tree should not be calling this method since each slot prunes independently.
        if n <= 0:
            return
        self.default_factory = self._subclass
        growth = 0
        for node in node_list:
            slot = self[node[self._index_key]]
            len0 = len(slot)
            slot.add_nodes([node])
            len1 = len(slot)
            if len1 > len0:
                growth += 1
            if growth >= n:
                break
        self.default_factory = None
    
    def prune(self,
              n: int,
              node_key: str = FITNESS):
        """Retain up to ``n`` globally best nodes while rebuilding buckets.

        Args:
            n: Maximum number of nodes to retain.
            node_key: Node field used for comparison.
        """
        # NB: purposefully not checking len(self) since computing len might be nearly linear with small hashed 
        #     container values and pruning condition is often true when calling prune..
        keep = self.comparison.selected(nodes=self,
                                        n=n,
                                        node_key=node_key)
        # NB: this is less efficient than selected but it is necessary for hashed trees as not all nodes in keep are added.
        self.clear()
        self.add_n_nodes(keep, n)

    def sort_nodes(self,
                   node_key:str=FITNESS,
                   reverse:bool=False):
        # careful, this method usually makes no sense
        """Order nodes before rebuilding the bucket structure.

        Args:
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering before rebuilding.

        Note:
            Iteration remains grouped by bucket and is not guaranteed to be
            globally sorted.
        """
        keep = self.comparison.sorted(nodes=self,
                                      node_key=node_key,
                                      reverse=reverse)
        self.clear()
        self.add_nodes(keep)
    
    def pop_best(self,
                 n: int = 1,
                 node_key:str=FITNESS):
        """Remove and return the globally best nodes.

        Args:
            n: Number of nodes to remove.
            node_key: Node field used for comparison.

        Returns:
            The removed nodes in comparison order.
        """
        keep = self.comparison.sorted(nodes=self,
                                      node_key=node_key)
        self.clear()
        retval = keep[:n]
        del keep[:n]
        self.add_nodes(keep)
        return retval
    
    ## Utility methods for lrts ##
    def sort_values(self,
                   node_key:str=FITNESS,
                   reverse:bool=False):
        """Sort every bucket independently.

        Args:
            node_key: Node field used for comparison.
            reverse: Whether to reverse the ordering.
        """
        for nc in self.values():
            nc.sort_nodes(node_key=node_key,
                          reverse=reverse)

    def _prune_values(self, 
                     n: int|dict[str,int], 
                     node_key: str = FITNESS):
        
        if isinstance(n, int):
            get_n_k = False
        else:
            get_n_k = True
        for k, nc in self.items():
            if get_n_k:
                n_k = n.get(k, n.get(None, 0))
            else:
                n_k = n
            n_k = int(n_k)
            if len(nc) > n_k:
                nc.prune(n=n_k, node_key=node_key)

    def prune_values(self,
                     n: int|dict[str,int],
                     node_key: str = FITNESS,
                     depth: int = 0):
        """Prune buckets using a common or per-key limit.

        Args:
            n: Common limit or mapping from bucket keys to limits.
            node_key: Node field used for comparison.
            depth: Nested bucket depth to prune.
        """
        if depth == 0:
            self._prune_values(n=n, node_key=node_key)
        else:
            for nc in self.values():
                nc.prune_values(n=n, node_key=node_key, depth=depth - 1)
    
    ## Magic methods to facilitate manipulation in a NodeList fashion ##
    def __iter__(self):
        """Iterate over nodes contained in the bucket values.

        Returns:
            An iterator over nodes in bucket iteration order.
        """
        return chain.from_iterable(self.values())

    def __len__(self):
        """Return the total number of nodes across all buckets."""
        # TODO: a more efficient version can be envisaged, but seems difficult to implement
        return sum(map(len, self.values()))
    
    def __bool__(self):
        """
        It is assumed that a NodeDict is empty if it has no keys which is much more efficient than computing its length,
        user should be careful to not keep indices associated to empty containers.
        """
        return bool(self.keys())

    
class SetKnowingNodeDict(NodeDict):
    """NodeDict variant maintaining a set of contained node identities."""
    # NB: highly experimental class intended to work specifically for multi-hash bucketing.
    def __init__(self,
                 nodes:Iterable[Node]=None,
                 subclass:"DisplacementArchive"=None,
                 index_key:str=DEFAULT_INDEX_KEY):
        """Create a keyed container with identity-membership tracking.

        Args:
            nodes: Optional initial nodes.
            subclass: Constructor for each bucket.
            index_key: Node field used as the bucket key.
        """
        
        self._set = set()
        super().__init__(nodes=nodes, subclass=subclass, index_key=index_key)

    def __contains__(self, item):
        return item.id in self._set
    
    def _build_set(self):
        self._set = {nd.id for nd in self}

    def clear(self):
        super().clear()
        self._set.clear()

    def pop(self, key=None, item=-1):
        """Pop nodes or a bucket and update cached membership.

        Args:
            key: Bucket key, or ``None`` to pop one node.
            item: Child-container item used for an unkeyed pop.

        Returns:
            The removed node or bucket.
        """
        retval = super().pop(key=key, item=item)
        if key is None:
            self._set.remove(retval.id)
        else:
            # TODO: this is for compatibility with NodeDict pop(key) returning the container, which should be refactored probably
            self._set.difference_update(node.id for node in retval)  
        return retval

    def append(self, node):
        """Append a node and return any displaced node.

        Args:
            node: Node to add.

        Returns:
            The displaced node, or ``None`` when none was displaced.
        """
        self.default_factory = self._subclass
        displaced = self[node[self._index_key]].append(node)
        self.default_factory = None
        n_displaced = len(displaced)
        if n_displaced == 0:
            # the node was added without displacement
            self._set.add(node.id)
            return None
        elif n_displaced == 1:
            # the node was added and displaced one node OR is itself the displaced node
            self._set.add(node.id)
            self._set.remove(displaced[0].id)
            return displaced[0]
        else:
            raise ValueError(f"NodeDict append displaced {n_displaced} nodes, expected 0 or 1.")

    def add_nodes(self, node_list):
        """Append nodes while maintaining identity membership.

        Args:
            node_list: Iterable of nodes to add.
        """
        # TODO: displaced?
        for node in node_list:
            self.append(node)

    def add_n_nodes(self, node_list, n):
        """Add nodes until ``n`` successful insertions occur.

        Args:
            node_list: Candidate nodes.
            n: Number of successful insertions required.
        """
        if n <= 0:
            return
        self.default_factory = self._subclass
        growth = 0
        for node in node_list:
            displaced = self.append(node)
            if not displaced:
                growth += 1
            if growth >= n:
                break
        self.default_factory = None

    def prune_values(self,
                     n: int|dict[str,int],
                     node_key: str = FITNESS,
                     depth: int = 0):
        """Prune buckets and rebuild the identity cache.

        Args:
            n: Common limit or mapping from bucket keys to limits.
            node_key: Node field used for comparison.
            depth: Nested bucket depth to prune.
        """
        super().prune_values(n=n, node_key=node_key, depth=depth)
        self._build_set()  
        # NB: could be more efficient but increased complexity and not needed in multi-hash bucketing.

    @property
    def set(self):
        """Return the mutable set of contained node identities."""
        return self._set

    @property
    def frozenset(self):
        """Return an immutable snapshot of contained node identities."""
        return frozenset(self._set)