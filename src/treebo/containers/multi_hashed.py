# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

from random import shuffle
from typing import Iterable
from dataclasses import dataclass
from itertools import chain
from treebo.containers.node_set import NodeSet
from treebo.node import Node, FITNESS
from treebo.containers.base import NodeContainer, ProxyContainer
from treebo.containers.node_dict import SetKnowingNodeDict
from treebo.containers.archive import DisplacementArchive
DEFAULT_HASH_SIZE = 1
DEFAULT_HASH_COMP_KEY = FITNESS

@dataclass
class _HashInfo:
    size: int = DEFAULT_HASH_SIZE
    comp_key: str = DEFAULT_HASH_COMP_KEY


@dataclass(frozen=True)
class _HashArchiveConstructor:
    """Pickle-safe constructor for one displacement archive bucket."""
    arch_size: int
    arch_key: str

    def __call__(self, new_nodes=None):
        return DisplacementArchive(nodes=NodeSet(new_nodes or []),
                                   arch_size=self.arch_size,
                                   arch_key=self.arch_key)


@dataclass(frozen=True)
class _HashContainerConstructor:
    """Pickle-safe constructor for one SetKnowingNodeDict hash dimension."""
    hash_idx: str
    archive: _HashArchiveConstructor

    def __call__(self, new_nodes=None):
        return SetKnowingNodeDict(nodes=new_nodes,
                                  subclass=self.archive,
                                  index_key=self.hash_idx)


class MultiHashed(ProxyContainer):
    """Maintain nodes across several field-indexed bounded containers.

    A node is retained only while it remains present in every configured
    index; capacity and displacement rules may reject or remove candidates.
    """

    def __init__(self,
                 nodes: NodeContainer | Iterable[Node],
                 hash_idx: Iterable[str],
                 hash_size: dict[str, int] | Iterable[int] | int = DEFAULT_HASH_SIZE,
                 hash_comp_key: dict[str, str] | Iterable[str] | str = DEFAULT_HASH_COMP_KEY,
                 restitution: bool = True,
                 displacement: bool = True,
                 add_shuffled: bool = False,
                 add_sorted: bool = False,
                 add_sort_key: str = None,  
                 ):
        """Create a multi-hash node container.

        Args:
            nodes: Initial nodes or a node container.
            hash_idx: Node fields used as hash indexes.
            hash_size: Capacity per hash index.
            hash_comp_key: Ranking field per hash index.
            restitution: Restore displaced nodes after rejected insertion.
            displacement: Remove displaced nodes from other indexes.
            add_shuffled: Shuffle nodes before rebuilding.
            add_sorted: Sort nodes before rebuilding.
            add_sort_key: Field used by sorted insertion.
        """
        
        # # NB: assumes that input nodes are not archives or NodeDict[Archive] or similar, i.e.
        # #     they don't change size unacknowledgedly, otherwise inefficiency should be added.
        # TODO: many efficiency tweaks possible
        
        # reformat hash input
        _hash_idx = tuple(hash_idx)
        self._n_hashes = len(_hash_idx)
        if isinstance(hash_size, int):
            _hash_size = {key: hash_size for key in _hash_idx}
        elif isinstance(hash_size, dict):
            _hash_size = {key: DEFAULT_HASH_SIZE for key in _hash_idx} | hash_size
        elif isinstance(hash_size, Iterable):
            _hash_size = {key: size for key, size in zip(_hash_idx, hash_size)}
        else:
            raise TypeError(f"hash_key_sizes must be int, Iterable[int], or dict[str,int], got {type(hash_size)}")
        
        if isinstance(hash_comp_key, str):
            _hash_comp_key = {key: hash_comp_key for key in _hash_idx}
        elif isinstance(hash_comp_key, dict):
            _hash_comp_key = {key: DEFAULT_HASH_COMP_KEY for key in _hash_idx} | hash_comp_key
        elif isinstance(hash_comp_key, Iterable):
            _hash_comp_key = {key: comp_key for key, comp_key in zip(_hash_idx, hash_comp_key)}
        else:
            raise TypeError(f"hash_comp_keys must be str, Iterable[str], or dict[str,str], got {type(hash_comp_key)}")

        # restitution and displacement
        self._restitution = restitution
        self._displacement = displacement
        # sorting and shuffling
        self._add_shuffled = add_shuffled
        self._add_sorted = add_sorted
        if add_sorted and add_sort_key is not None:
            self._add_sort_key = add_sort_key
        else:
            self._add_sort_key = list(_hash_comp_key.values())[0]  # TODO: multiple hash comp keys & sorting

        # store hash info
        self._hashes = {key: _HashInfo(size=_hash_size[key], comp_key=_hash_comp_key[key]) for key in _hash_idx}

        # container constructors for each hash index
        self._Containers = {}
        for hash_idx, hash_info in self._hashes.items():
            archive_ctor = _HashArchiveConstructor(
                arch_size=hash_info.size,
                arch_key=hash_info.comp_key,
            )
            self._Containers[hash_idx] = _HashContainerConstructor(
                hash_idx=hash_idx,
                archive=archive_ctor,
            )
        # container instances
        self._containers = {hash_idx: self._Containers[hash_idx]([]) for hash_idx in self._hashes}
        # store my nodes in a NodeList for easy iteration and length computation
        super().__init__(nodes=NodeSet([]))
        self.add_nodes(nodes)

    @property
    def n_hashes(self):
        """Return the number of hash indexes.

        Returns:
            Number of configured hash dimensions.
        """
        return self._n_hashes

    @property
    def hashes(self):
        """Return hash-index metadata.

        Returns:
            Mapping from hash field names to size and comparison metadata.
        """
        return self._hashes

    @property
    def hash_idx(self):
        """Return configured hash field names.

        Returns:
            Tuple of hash-index field names in insertion order.
        """
        return tuple(self._hashes.keys())

    @property
    def intersection_ids(self):
        """Return identities present in every hash container."""
        if not self._containers:
            return set()
        else:
            return set.intersection(*(c.set for c in self._containers.values()))
        
    def intersect_containers(self):
        """Discard nodes not present in every hash container."""
        id_to_keep = self.intersection_ids
        for hash_index, container in self._containers.items():
            self._containers[hash_index] = self._Containers[hash_index]([nd for nd in container if nd.id in id_to_keep])
        self.nodes.clear()
        first_hash_index = next(iter(self._containers))
        self.nodes.add_nodes(self._containers[first_hash_index])

    def add_nodes(self, nodes: Iterable[Node]):
        """Add nodes while maintaining all hash indexes.

        Args:
            nodes: Iterable of nodes to insert.
        """
        if self._add_sorted or self._add_shuffled:
            all_nodes = chain.from_iterable((self, nodes))
            if self._add_shuffled:
                all_nodes = list(all_nodes)
                shuffle(all_nodes)
            if self._add_sorted:
                all_nodes = self.comparison.sorted(nodes=all_nodes, node_key=self._add_sort_key, reverse=True)  # TODO: multiple hash comp keys & sorting
            self.clear()
            while all_nodes:
                node = all_nodes.pop()
                self.__append(node)
        else:
            for node in nodes:
                self.__append(node)

    def __append(self, node: Node):
        hash_indices_successful = {k: False for k in self._hashes}
        displaced_nodes = {k: None for k in self._hashes}
        for hash_idx, container in self._containers.items():
            displaced = container.append(node)
            if displaced is None:
                hash_indices_successful[hash_idx] = True
            else:
                id_displaced = displaced.id
                if id_displaced == node.id:
                    # node was not added to container, it was displaced by a better node
                    hash_indices_successful[hash_idx] = False
                    break
                else:
                    # node was added to container, but displaced another node
                    hash_indices_successful[hash_idx] = True
                    displaced_nodes[hash_idx] = displaced

        if all(hash_indices_successful.values()):
            # the node is in all the subcontainers, add it to the master list of nodes
            self.nodes.append(node)
            # remove nodes that were displaced by the node added
            if self._displacement:
                removed_nodes = set()
                for hash_idx in self._hashes:
                    displaced_node = displaced_nodes[hash_idx]
                    if displaced_node is not None and displaced_node.id not in removed_nodes:
                        # TODO: duplicity of nodes? -> and displaced_nodes[hash_idx] not in self._containers[hash_idx]
                        self.remove(displaced_node)
                        removed_nodes.add(displaced_node.id)
                        # it needs to be purged from all other containers where it was added for consistency
                        for other_hash_idx, other_container in self._containers.items():
                            if other_hash_idx != hash_idx and displaced_node in other_container:
                                other_container[displaced_node[other_hash_idx]].remove(displaced_node)
                                other_container.set.remove(displaced_node.id)
                                removed_nodes.add(displaced_node.id)

        else:
            # remove node from all containers where it was added
            for hash_idx, successful in hash_indices_successful.items():
                if successful:
                    self._containers[hash_idx][node[hash_idx]].remove(node)
                    self._containers[hash_idx].set.remove(node.id)
                    # restitute the node that it displaced
                    if self._restitution and displaced_nodes[hash_idx] is not None:
                        _new_displ = self._containers[hash_idx].append(displaced_nodes[hash_idx])
                        assert _new_displ is None, f"Displaced node {displaced_nodes[hash_idx]} was displaced again by {node} in hash index {hash_idx}, which should not happen."

    def append(self, node: Node):
        """Add one node to all hash indexes.

        Args:
            node: Node to insert.
        """
        self.add_nodes([node])
        
    def clear(self):
        """Clear all hash buckets and the master node set."""
        # clear containers but not their keys
        for container in self._containers.values():
            container.clear()
        self.nodes.clear()

    def prune(self,
              n: int,
              node_key: str = FITNESS):
        """Retain up to ``n`` nodes according to the comparison key.

        Args:
            n: Maximum number of nodes to retain.
            node_key: Node field used for ranking.
        """
        # NB: purposefully not checking len(self) since computing len might be nearly linear with small hashed 
        #     container values and pruning condition is often true when calling prune..
        if n <= 0:
            self.clear()
            return
        nodes = self.comparison.sorted(nodes=self,
                                       node_key=node_key,
                                       reverse=True)  # FIXME: could use selected?
        self.clear()
        while nodes:
            node = nodes.pop()
            # NB: These must not be shuffled or sorted
            self.__append(node)
            if len(self) >= n:
                break

    def __contains__(self, node: Node):
        # NB: assumes consistency of containers
        return node in self.nodes
    
if __name__ == "__main__":
    from treebo.tree import Tree
    h1 = ["A"] * 4 + ["B"] * 4
    h2 = ([1] * 2 + [2] * 2 ) * 2
    f = 0
    nodes = []
    for _h1, _h2 in zip(h1, h2):
        f += 1
        n = Node(h1=_h1, h2=_h2, fitness=f)
        nodes.append(n)
    nodes = list(reversed(nodes))
    print(nodes)
    m = MultiHashed(nodes=nodes, 
                    hash_idx=["h1", "h2"], 
                    hash_size={"h1": 2, "h2": 2}, 
                    restitution=True, 
                    displacement=True, 
                    add_shuffled=True,
                    add_sorted=True)
    print(sorted(m, key=lambda x: x.fitness))
    assert m._containers["h1"].set == m._containers["h2"].set
    m.prune(3)
    print(sorted(m, key=lambda x: x.fitness))
    assert m._containers["h1"].set == m._containers["h2"].set
    m.add_nodes([nd for nd in nodes if nd not in m])
    print(sorted(m, key=lambda x: x.fitness))
    assert m._containers["h1"].set == m._containers["h2"].set
    # print(m.nodes)